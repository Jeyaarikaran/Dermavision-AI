import { useEffect, useState } from 'react';
import {
  Download,
  FileText,
  Printer,
  RefreshCw
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { DatasetStatus, EvaluationData, ModelInfo, ScreenId } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading } from '../components/UI';

const CLASS_NAME_MAP: Record<string, string> = {
  akiec: 'Actinic keratoses',
  bcc: 'Basal cell carcinoma',
  bkl: 'Benign keratosis',
  df: 'Dermatofibroma',
  mel: 'Melanoma',
  nv: 'Melanocytic nevi',
  vasc: 'Vascular lesions',
};

const CANONICAL_CLASSES = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc'];

function escapeCsvCell(value: string): string {
  const safe = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return `"${safe.replace(/"/g, '""')}"`;
}

export function ReportsScreen({
  onNavigate: _onNavigate,
  selectedRunId,
}: {
  onNavigate: (screen: ScreenId) => void;
  selectedRunId?: string;
}) {
  const [evalData, setEvalData] = useState<EvaluationData | null>(null);
  const [datasetStatus, setDatasetStatus] = useState<DatasetStatus | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadAll(runId: string | undefined = selectedRunId) {
    setLoading(true);
    setError('');
    try {
      const [ev, ds, mi] = await Promise.allSettled([
        api.evaluation(runId),
        api.datasetStatus().catch(() => api.datasetIntegrity()),
        api.modelInfo(),
      ]);
      if (ev.status === 'fulfilled') {
        setEvalData(ev.value);
      } else {
        setEvalData(null);
        setError(explainError(ev.reason));
      }
      if (ds.status === 'fulfilled') setDatasetStatus(ds.value);
      if (mi.status === 'fulfilled') setModelInfo(mi.value);
    } catch (e) {
      setError(explainError(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadAll(selectedRunId);
  }, [selectedRunId]);

  const isAvailable = Boolean(evalData && evalData.available !== false && evalData.metrics);
  const metrics = evalData?.metrics || {};
  const perClass = evalData?.per_class_metrics || {};

  function handleExport(type: 'pdf' | 'csv' | 'json') {
    if (!isAvailable || !evalData) return;

    if (type === 'json') {
      const payload = {
        title: 'DermaVision AI Verified Evaluation Report',
        exported_at_utc: new Date().toISOString(),
        run_id: evalData.run_id,
        model: {
          name: modelInfo?.name ?? null,
          variant: evalData.model_variant ?? null,
          training_regime: evalData.training_regime ?? null,
          best_epoch: evalData.best_epoch ?? null,
          calibration_temperature: evalData.calibration_temperature ?? null,
        },
        dataset: {
          total_images: datasetStatus?.total_images ?? null,
          split_counts: datasetStatus?.split_counts ?? null,
          test_samples: evalData.test_samples ?? null,
          manifest_sha256: datasetStatus?.manifest_sha256 ?? null,
        },
        metrics: evalData.metrics,
        per_class_metrics: evalData.per_class_metrics,
        confusion_matrix: evalData.confusion_matrix,
        disclaimer: 'Educational and research use only. Not a medical device.',
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dermavision_eval_${evalData.run_id || 'report'}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } else if (type === 'csv') {
      const lines = ['class_code,diagnostic_entity,precision,recall,f1_score,support'];
      for (const code of CANONICAL_CLASSES) {
        const row = perClass[code];
        lines.push(
          [
            escapeCsvCell(code),
            escapeCsvCell(CLASS_NAME_MAP[code] || code),
            escapeCsvCell(row?.precision != null ? String(row.precision) : ''),
            escapeCsvCell(row?.recall != null ? String(row.recall) : ''),
            escapeCsvCell(row?.f1 != null ? String(row.f1) : ''),
            escapeCsvCell(row?.support != null ? String(row.support) : ''),
          ].join(',')
        );
      }
      const blob = new Blob([lines.join('\n') + '\n'], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dermavision_metrics_${evalData.run_id || 'report'}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } else {
      window.print();
    }
  }

  const acc = metrics.overall_accuracy ?? metrics.accuracy;

  return (
    <>
      <PageHeading
        eyebrow="Research / Dissemination"
        title="Research Reports &amp; Artifact Exports"
        description="Generate traceable evaluation reports and JSON/CSV exports directly from backend artifacts."
        action={
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button type="button" className="button button-secondary" onClick={() => void loadAll(selectedRunId)} disabled={loading}>
              <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh
            </button>
            <button
              type="button"
              className="button button-secondary"
              onClick={() => handleExport('csv')}
              disabled={!isAvailable}
            >
              <Download size={14} /> Export CSV
            </button>
            <button
              type="button"
              className="button button-secondary"
              onClick={() => handleExport('json')}
              disabled={!isAvailable}
            >
              <Download size={14} /> Export JSON
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => handleExport('pdf')}
              disabled={!isAvailable}
            >
              <Printer size={14} /> Print / PDF
            </button>
          </div>
        }
      />

      {error && <Notice tone="warning">{error}</Notice>}

      {loading ? (
        <Loading label="Loading verified evaluation and dataset artifacts..." />
      ) : !isAvailable ? (
        <Card title="Evaluation Report Unavailable" icon={<FileText size={18} />}>
          <EmptyState
            icon={<FileText />}
            title="No Verified Evaluation Available"
            description="No verified evaluation available. Run scripts/evaluate.py before exporting research reports."
          />
        </Card>
      ) : (
        <div className="report-paper">
          <div className="report-header">
            <div>
              <h1>DermaVision AI — Evaluation Artifact Report</h1>
              <p className="report-meta">
                Run ID: <code>{evalData?.run_id || '—'}</code> &bull; Model: <code>{modelInfo?.name || evalData?.model_variant || '—'}</code> &bull; Artifact Time: {evalData?.computed_at || '—'}
              </p>
            </div>
            <div className="report-stamp">
              <span>RESEARCH ONLY</span>
              <small>ARTIFACT-BACKED</small>
            </div>
          </div>

          <div className="report-section">
            <h2>1. Overall Evaluation Summary</h2>
            <p>
              Metrics computed from <code>artifacts/evaluation_results.json</code> on split{' '}
              <code>{evalData?.split_id || 'unified_test.csv'}</code> ({evalData?.test_samples?.toLocaleString() ?? '—'} samples).
            </p>
            <div className="report-kpi-row">
              <div className="report-kpi">
                <span>Overall Accuracy</span>
                <b>{acc != null ? `${(Number(acc) * 100).toFixed(2)}%` : '—'}</b>
                <small>{evalData?.test_samples?.toLocaleString() ?? '—'} test images</small>
              </div>
              <div className="report-kpi">
                <span>Balanced Accuracy</span>
                <b>{metrics.balanced_accuracy != null ? `${(Number(metrics.balanced_accuracy) * 100).toFixed(2)}%` : '—'}</b>
                <small>Unweighted 7-class mean</small>
              </div>
              <div className="report-kpi">
                <span>Macro-F1 Score</span>
                <b>{metrics.macro_f1 != null ? Number(metrics.macro_f1).toFixed(4) : '—'}</b>
                <small>Best Epoch: {evalData?.best_epoch ?? '—'}</small>
              </div>
              <div className="report-kpi">
                <span>Melanoma Recall</span>
                <b>{perClass.mel?.recall != null ? `${(perClass.mel.recall * 100).toFixed(2)}%` : '—'}</b>
                <small>BCC Recall: {perClass.bcc?.recall != null ? `${(perClass.bcc.recall * 100).toFixed(2)}%` : '—'}</small>
              </div>
            </div>
          </div>

          <div className="report-section">
            <h2>2. Partitioning &amp; Manifest Provenance</h2>
            <ul>
              <li><b>Total Active Images:</b> {datasetStatus?.total_images?.toLocaleString() ?? '—'}</li>
              <li><b>Train / Val / Test:</b> {datasetStatus?.split_counts?.train?.toLocaleString() ?? '—'} / {datasetStatus?.split_counts?.validation?.toLocaleString() ?? '—'} / {datasetStatus?.split_counts?.test?.toLocaleString() ?? '—'}</li>
              <li><b>Quarantined Records:</b> {datasetStatus?.quarantined_records_count?.toLocaleString() ?? '—'}</li>
              <li><b>Validation Status:</b> {datasetStatus?.validation_status || '—'}</li>
              <li><b>Synthetic Singletons Disclosed:</b> {datasetStatus?.synthetic_singleton_count ?? '—'}</li>
            </ul>
          </div>

          <div className="report-section">
            <h2>3. Per-Class Held-Out Performance</h2>
            <table className="report-table">
              <thead>
                <tr>
                  <th>Class Code</th>
                  <th>Diagnostic Entity</th>
                  <th>Support</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1-Score</th>
                </tr>
              </thead>
              <tbody>
                {CANONICAL_CLASSES.map((code) => {
                  const row = perClass[code];
                  return (
                    <tr key={code}>
                      <td><code>{code}</code></td>
                      <td>{CLASS_NAME_MAP[code] || code}</td>
                      <td>{row?.support ?? '—'}</td>
                      <td>{row?.precision != null ? `${(row.precision * 100).toFixed(2)}%` : '—'}</td>
                      <td>{row?.recall != null ? `${(row.recall * 100).toFixed(2)}%` : '—'}</td>
                      <td>{row?.f1 != null ? row.f1.toFixed(4) : '—'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="report-section">
            <h2>4. Disclaimers &amp; Uncomputed Metrics</h2>
            <p>
              Uncomputed metrics in the active evaluation artifact remain null (ROC-AUC:{' '}
              {metrics.macro_roc_auc ?? 'Not computed'}, ECE:{' '}
              {metrics.expected_calibration_error ?? 'Not computed'}).
            </p>
            <p>
              <b>Disclaimer:</b> Educational and research use only. Not a medical device. Outputs are model estimates, not a clinical diagnosis.
            </p>
          </div>
        </div>
      )}
    </>
  );
}
