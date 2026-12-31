import { useState } from 'react';
import {
  Download,
  FileCheck2,
  FileImage,
  Images,
  LoaderCircle,
  Upload,
  X
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { Prediction, ScreenId } from '../types';
import { Card, EmptyState, Notice, PageHeading, StatusPill } from '../components/UI';

const MAX_BATCH_FILES = 16;
const MAX_BATCH_FILE_MB = 15;
const MAX_BATCH_TOTAL_MB = 64;

function escapeCsvCell(value: string): string {
  const safe = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return `"${safe.replace(/"/g, '""')}"`;
}

export function BatchAnalysisScreen({
  onNavigate: _onNavigate,
}: {
  onNavigate?: (screen: ScreenId) => void;
}) {
  const [files, setFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState(false);
  const [message, setMessage] = useState('');
  const [messageTone, setMessageTone] = useState<'info' | 'warning' | 'error'>('info');
  const [results, setResults] = useState<Array<{ filename: string; prediction?: Prediction; error?: string }>>([]);

  function appendFiles(incoming: FileList | File[]) {
    if (busy) return;
    const arr = Array.from(incoming);
    const maxFileBytes = MAX_BATCH_FILE_MB * 1024 * 1024;
    const maxTotalBytes = MAX_BATCH_TOTAL_MB * 1024 * 1024;
    const warnings: string[] = [];

    const oversized = arr.filter((f) => f.size > maxFileBytes);
    const validSized = arr.filter((f) => f.size <= maxFileBytes);
    if (oversized.length > 0) {
      warnings.push(`Skipped ${oversized.length} file(s) exceeding ${MAX_BATCH_FILE_MB} MB per-image limit.`);
    }

    const nextQueue = [...files];
    let totalBytes = nextQueue.reduce((sum, f) => sum + f.size, 0);
    let skippedCountCap = 0;
    let skippedTotalCap = 0;

    for (const f of validSized) {
      if (nextQueue.length >= MAX_BATCH_FILES) {
        skippedCountCap += 1;
        continue;
      }
      if (totalBytes + f.size > maxTotalBytes) {
        skippedTotalCap += 1;
        continue;
      }
      nextQueue.push(f);
      totalBytes += f.size;
    }

    if (skippedCountCap > 0) {
      warnings.push(`Batch queue capped at ${MAX_BATCH_FILES} images per request (${skippedCountCap} omitted).`);
    }
    if (skippedTotalCap > 0) {
      warnings.push(`Skipped ${skippedTotalCap} file(s) to stay within ${MAX_BATCH_TOTAL_MB} MB cumulative payload limit.`);
    }

    if (warnings.length > 0) {
      setMessage(warnings.join(' '));
      setMessageTone('warning');
    } else {
      setMessage('');
    }
    setFiles(nextQueue);
    setResults([]);
  }

  async function run() {
    if (!files.length || busy) return;
    setBusy(true);
    setMessage('');
    try {
      const r = await api.predictBatch(files);
      setResults(r.results);
      const done = r.results.filter((x) => x.prediction).length;
      if (done === 0) {
        setMessage(`Processed 0 of ${r.results.length} images successfully. Review per-row errors above.`);
        setMessageTone('error');
      } else if (done < r.results.length) {
        setMessage(`Processed ${done} of ${r.results.length} images successfully (${r.results.length - done} failed).`);
        setMessageTone('warning');
      } else {
        setMessage(`Successfully processed ${done} of ${r.results.length} images.`);
        setMessageTone('info');
      }
    } catch (e) {
      setMessage(explainError(e));
      setMessageTone('error');
    } finally {
      setBusy(false);
    }
  }

  function exportCSV() {
    if (!results.length) return;
    const headers = ['Filename', 'Predicted Code', 'Display Label', 'Confidence', 'Risk Level', 'Inference MS', 'Error'];
    const rows = results.map((r) => [
      escapeCsvCell(r.filename),
      escapeCsvCell(r.prediction?.predicted_code || 'ERROR'),
      escapeCsvCell(r.prediction?.display_label || 'ERROR'),
      escapeCsvCell(r.prediction?.confidence != null ? (r.prediction.confidence * 100).toFixed(1) + '%' : '-'),
      escapeCsvCell(r.prediction?.risk_level || '-'),
      escapeCsvCell(r.prediction?.inference_ms != null ? String(r.prediction.inference_ms) : '-'),
      escapeCsvCell(r.error || ''),
    ]);
    const csvContent = [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'dermavision_batch_predictions.csv');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <>
      <PageHeading
        eyebrow="Workspace / Multi-File Processing"
        title="Batch Lesion Analysis"
        description={`Upload up to ${MAX_BATCH_FILES} dermoscopic images (${MAX_BATCH_FILE_MB} MB max per file) for simultaneous queue evaluation and downloadable CSV reporting.`}
        action={
          results.length > 0 && (
            <button type="button" className="button button-secondary" onClick={exportCSV}>
              <Download size={15} /> Export Results (CSV)
            </button>
          )
        }
      />

      <Card title="Add Lesion Batch" subtitle="Select or drag & drop JPEG, PNG, BMP, or WEBP images" icon={<Images size={18} />}>
        <div
          className={`dropzone ${drag ? 'dragging' : ''}`}
          onDragOver={(e) => {
            e.preventDefault();
            if (!busy) setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
            if (!busy && e.dataTransfer.files?.length) {
              appendFiles(e.dataTransfer.files);
            }
          }}
        >
          <Upload size={24} />
          <h3>Select dermoscopic image batch</h3>
          <p>Maximum {MAX_BATCH_FILES} images per batch ({MAX_BATCH_FILE_MB} MB each, {MAX_BATCH_TOTAL_MB} MB total)</p>
          <label
            className="button button-secondary"
            style={{ marginTop: '10px', opacity: busy ? 0.6 : 1, pointerEvents: busy ? 'none' : 'auto' }}
          >
            Browse Files
            <input
              type="file"
              accept="image/jpeg,image/png,image/bmp,image/webp"
              multiple
              disabled={busy}
              onChange={(e) => {
                if (e.target.files?.length) {
                  appendFiles(e.target.files);
                }
                e.target.value = '';
              }}
              hidden
            />
          </label>
        </div>
      </Card>

      <Card
        title="Batch Processing Queue"
        subtitle={`${files.length} file(s) selected`}
        icon={<FileCheck2 size={18} />}
        action={
          <button
            type="button"
            className="button button-secondary"
            onClick={() => { setFiles([]); setResults([]); setMessage(''); }}
            disabled={!files.length || busy}
          >
            Clear Queue
          </button>
        }
      >
        <div className="table-responsive">
          <table className="data-table">
            <thead>
              <tr>
                <th>Filename</th>
                <th>Size</th>
                <th>Status</th>
                <th>Predicted Class</th>
                <th>Confidence</th>
                <th>Risk Level</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {files.map((f, i) => {
                const res = results[i];
                return (
                  <tr key={`${f.name}-${i}`}>
                    <td><FileImage size={15} /> {f.name}</td>
                    <td className="mono">{(f.size / 1024 / 1024).toFixed(2)} MB</td>
                    <td>
                      {res ? (
                        res.prediction ? (
                          <StatusPill status="Completed" tone="good" />
                        ) : (
                          <StatusPill status={res.error ? `Failed: ${res.error}` : 'Failed'} tone="danger" />
                        )
                      ) : (
                        <StatusPill status="Queued" />
                      )}
                    </td>
                    <td>{res?.prediction?.display_label || '—'}</td>
                    <td className="mono">{res?.prediction?.confidence != null ? `${(res.prediction.confidence * 100).toFixed(1)}%` : '—'}</td>
                    <td>
                      {res?.prediction?.risk_level ? (
                        <span className={`risk-badge risk-${res.prediction.risk_level}`}>
                          {res.prediction.risk_level.replace('_', ' ')}
                        </span>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="icon-button"
                        disabled={busy}
                        onClick={() => {
                          setFiles((old) => old.filter((_, idx) => idx !== i));
                          setResults([]);
                        }}
                        aria-label={`Remove ${f.name}`}
                      >
                        <X size={15} />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {!files.length && (
            <EmptyState
              icon={<Images />}
              title="Queue is empty"
              description="Upload files above to process batch predictions."
            />
          )}
        </div>

        {message && <Notice tone={messageTone}>{message}</Notice>}

        <div style={{ marginTop: '16px' }}>
          <button type="button" className="button button-primary" onClick={() => void run()} disabled={!files.length || busy}>
            {busy ? (
              <>
                <LoaderCircle className="spin" size={16} /> Processing Queue...
              </>
            ) : (
              'Run Batch Prediction'
            )}
          </button>
        </div>
      </Card>
    </>
  );
}

// Backward compatibility alias
export const BatchAnalysis = BatchAnalysisScreen;

