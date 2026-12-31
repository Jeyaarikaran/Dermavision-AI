import { useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Download,
  FileCheck2,
  RefreshCw
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { EvaluationData, ScreenId } from '../types';
import { Card, EmptyState, Loading, MetricValue, Notice, PageHeading } from '../components/UI';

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

export function EvaluationScreen({
  onNavigate,
  selectedRunId,
  onClearSelectedRun,
}: {
  onNavigate: (screen: ScreenId) => void;
  selectedRunId?: string;
  onClearSelectedRun?: () => void;
}) {
  const [data, setData] = useState<EvaluationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [hoveredCell, setHoveredCell] = useState<{ row: number; col: number; val: number } | null>(null);

  async function loadData(runId: string | undefined = selectedRunId) {
    setLoading(true);
    setError('');
    try {
      const res = await api.evaluation(runId);
      setData(res);
    } catch (e) {
      setData(null);
      setError(explainError(e));
    } finally {
      setLoading(false);
    }
  }

  function handleRefresh() {
    void loadData(selectedRunId);
  }

  useEffect(() => {
    setHoveredCell(null);
    void loadData(selectedRunId);
  }, [selectedRunId]);

  const isAvailable = Boolean(data && data.available !== false && data.metrics);
  const metrics = data?.metrics || {};
  const cm = data?.confusion_matrix?.matrix || [];
  const cmClasses = data?.confusion_matrix?.classes || CANONICAL_CLASSES;
  const rowTotals = cm.map((row) => row.reduce((a, b) => a + b, 0));
  const totalTestSamples = data?.test_samples ?? (rowTotals.reduce((a, b) => a + b, 0) || null);
  const diagonalHits = cm.length > 0 ? cm.reduce((sum, row, idx) => sum + (row[idx] || 0), 0) : null;

  const classRows = cmClasses.map((code) => {
    const apiClass = data?.per_class_metrics?.[code];
    return {
      code,
      name: CLASS_NAME_MAP[code] || code,
      precision: apiClass?.precision ?? null,
      recall: apiClass?.recall ?? null,
      f1: apiClass?.f1 ?? null,
      support: apiClass?.support ?? null,
    };
  });

  const acc = metrics.overall_accuracy ?? metrics.accuracy;
  const balAcc = metrics.balanced_accuracy;
  const macroF1 = metrics.macro_f1;
  const macroRecall = metrics.macro_recall;
  const macroPrec = metrics.macro_precision;
  const bccMetric = data?.per_class_metrics?.bcc;
  const melMetric = data?.per_class_metrics?.mel;

  // Derive BCC confusion row directly from verified confusion matrix if available
  const bccIdx = cmClasses.indexOf('bcc');
  const bklIdx = cmClasses.indexOf('bkl');
  const akiecIdx = cmClasses.indexOf('akiec');
  const bccRow = bccIdx >= 0 && cm[bccIdx] ? cm[bccIdx] : null;
  const bccTotal = bccRow ? bccRow.reduce((a, b) => a + b, 0) : null;
  const bccHits = bccRow && bccIdx >= 0 ? bccRow[bccIdx] : null;
  const bccToBkl = bccRow && bklIdx >= 0 ? bccRow[bklIdx] : null;
  const bccToAkiec = bccRow && akiecIdx >= 0 ? bccRow[akiecIdx] : null;

  return (
    <>
      <PageHeading
        eyebrow="Research / Evaluation Protocol"
        title="Model Evaluation &amp; Confusion Matrix"
        description={
          isAvailable && totalTestSamples != null
            ? `Evaluation across ${totalTestSamples.toLocaleString()} held-out images (${data?.split_id || 'unified_test.csv'}).`
            : 'Verified evaluation metrics loaded directly from artifacts/evaluation_results.json.'
        }
        action={
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            {selectedRunId && onClearSelectedRun && (
              <button
                type="button"
                className="button button-secondary"
                onClick={onClearSelectedRun}
                disabled={loading}
              >
                Reset to V16 Champion
              </button>
            )}
            <button type="button" className="button button-secondary" onClick={handleRefresh} disabled={loading}>
              <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Metrics
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => onNavigate('reports')}
              disabled={!isAvailable}
            >
              <Download size={14} /> Export Report
            </button>
          </div>
        }
      />

      {selectedRunId && (
        <Notice tone="info">
          Inspecting selected experiment run <code>{selectedRunId}</code>.
        </Notice>
      )}

      {error && <Notice tone="warning">{error}</Notice>}

      {loading ? (
        <Loading label="Loading verified evaluation artifacts..." />
      ) : !isAvailable ? (
        <Card title="Evaluation Status" icon={<BarChart3 size={18} />}>
          <EmptyState
            icon={<BarChart3 />}
            title="No Verified Evaluation Available"
            description={data?.message || 'No verified evaluation available. Run scripts/evaluate.py to generate evaluation_results.json.'}
          />
        </Card>
      ) : (
        <>
          <div className="metric-grid-four" style={{ marginBottom: '24px' }}>
            <div className="metric-card">
              <div className="metric-card-header">
                <span>Overall Accuracy</span>
                <Activity size={16} className="metric-icon-blue" />
              </div>
              <MetricValue value={acc != null ? `${(Number(acc) * 100).toFixed(2)}%` : null} />
              <small className="metric-sub">
                {diagonalHits != null && totalTestSamples != null
                  ? `${diagonalHits.toLocaleString()} / ${totalTestSamples.toLocaleString()} correct`
                  : 'Uncomputed'}
              </small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>Balanced Accuracy</span>
                <Activity size={16} className="metric-icon-teal" />
              </div>
              <MetricValue value={balAcc != null ? `${(Number(balAcc) * 100).toFixed(2)}%` : null} />
              <small className="metric-sub">Mean recall across 7 classes</small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>Macro-F1 Score</span>
                <Activity size={16} className="metric-icon-purple" />
              </div>
              <MetricValue value={macroF1 != null ? Number(macroF1).toFixed(4) : null} />
              <small className="metric-sub">Unweighted harmonic mean</small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>Macro Recall</span>
                <Activity size={16} className="metric-icon-green" />
              </div>
              <MetricValue value={macroRecall != null ? Number(macroRecall).toFixed(4) : null} />
              <small className="metric-sub">Average class sensitivity</small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>BCC Sensitivity (Recall)</span>
                <CheckCircle2 size={16} className="metric-icon-teal" />
              </div>
              <MetricValue value={bccMetric?.recall != null ? `${(bccMetric.recall * 100).toFixed(2)}%` : null} />
              <small className="metric-sub">
                Prec: {bccMetric?.precision != null ? `${(bccMetric.precision * 100).toFixed(2)}%` : '—'} (Support: {bccMetric?.support ?? '—'})
              </small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>Macro Precision</span>
                <Activity size={16} className="metric-icon-blue" />
              </div>
              <MetricValue value={macroPrec != null ? Number(macroPrec).toFixed(4) : null} />
              <small className="metric-sub">Average positive predictive value</small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>Melanoma Recall / Prec.</span>
                <Activity size={16} className="metric-icon-red" />
              </div>
              <MetricValue value={melMetric?.recall != null ? `${(melMetric.recall * 100).toFixed(2)}%` : null} />
              <small className="metric-sub">
                Prec: {melMetric?.precision != null ? `${(melMetric.precision * 100).toFixed(2)}%` : '—'} (Support: {melMetric?.support ?? '—'})
              </small>
            </div>

            <div className="metric-card">
              <div className="metric-card-header">
                <span>Calibration Temp / ECE</span>
                <Activity size={16} className="metric-icon-gold" />
              </div>
              <MetricValue value={data?.calibration_temperature != null ? `T = ${data.calibration_temperature}` : null} />
              <small className="metric-sub">
                ECE: {metrics.expected_calibration_error != null ? Number(metrics.expected_calibration_error).toFixed(4) : 'Not calibrated'}
              </small>
            </div>
          </div>

          {cm.length > 0 && (
            <Card
              title="Interactive 7x7 Confusion Matrix"
              subtitle={`True Labels (Rows) vs Predicted Labels (Columns) on ${totalTestSamples?.toLocaleString() ?? '—'} Held-Out Samples`}
              icon={<BarChart3 size={18} />}
              style={{ marginBottom: '24px' }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div className="table-responsive">
                  <table className="confusion-matrix">
                    <thead>
                      <tr>
                        <th className="cm-header-corner">True \ Pred</th>
                        {cmClasses.map((cls) => (
                          <th key={cls} className="cm-header-cell">
                            <code>{cls}</code>
                            <div className="cm-header-sub">{CLASS_NAME_MAP[cls]?.split(' ')[0]}</div>
                          </th>
                        ))}
                        <th className="cm-header-total">Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {cm.map((row, rIdx) => {
                        const rowTotal = rowTotals[rIdx] || 1;
                        const trueClass = cmClasses[rIdx];
                        return (
                          <tr key={trueClass}>
                            <td className="cm-row-label">
                              <code>{trueClass}</code>
                              <div className="cm-row-sub">{CLASS_NAME_MAP[trueClass]?.split(' ')[0]}</div>
                            </td>
                            {row.map((val, cIdx) => {
                              const isDiag = rIdx === cIdx;
                              const pctOfRow = Math.round((val / rowTotal) * 100);
                              let bg = 'transparent';
                              if (isDiag) {
                                bg = `rgba(13, 148, 136, ${0.15 + (val / rowTotal) * 0.45})`;
                              } else if (val > 0) {
                                bg = `rgba(220, 38, 38, ${0.08 + Math.min(val / 100, 0.4)})`;
                              }
                              return (
                                <td
                                  key={cIdx}
                                  tabIndex={0}
                                  role="button"
                                  aria-label={`True ${cmClasses[rIdx]}, Predicted ${cmClasses[cIdx]}: ${val} samples (${pctOfRow}%)`}
                                  className={`cm-cell ${isDiag ? 'cm-diag' : val > 0 ? 'cm-error' : ''}`}
                                  style={{ backgroundColor: bg }}
                                  onMouseEnter={() => setHoveredCell({ row: rIdx, col: cIdx, val })}
                                  onMouseLeave={() => setHoveredCell(null)}
                                  onFocus={() => setHoveredCell({ row: rIdx, col: cIdx, val })}
                                  onClick={() => setHoveredCell({ row: rIdx, col: cIdx, val })}
                                  onKeyDown={(e) => {
                                    if (e.key === 'Enter' || e.key === ' ') {
                                      e.preventDefault();
                                      setHoveredCell({ row: rIdx, col: cIdx, val });
                                    }
                                  }}
                                >
                                  <div className="cm-val">{val}</div>
                                  <div className="cm-pct">{pctOfRow}%</div>
                                </td>
                              );
                            })}
                            <td className="cm-total-cell mono">{rowTotal}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {hoveredCell && (
                  <div className="cm-tooltip-bar">
                    <b>True:</b> <code>{cmClasses[hoveredCell.row]}</code> ({CLASS_NAME_MAP[cmClasses[hoveredCell.row]]}) &rarr;{' '}
                    <b>Predicted:</b> <code>{cmClasses[hoveredCell.col]}</code> ({CLASS_NAME_MAP[cmClasses[hoveredCell.col]]}) |{' '}
                    <b>Count:</b> {hoveredCell.val} samples (
                    {Math.round((hoveredCell.val / (rowTotals[hoveredCell.row] || 1)) * 100)}% of true class)
                  </div>
                )}
              </div>
            </Card>
          )}

          <Card
            title="Per-Class Performance Breakdown"
            subtitle="Verified precision, recall, F1-score, and support across canonical 7 classes"
            icon={<FileCheck2 size={18} />}
            style={{ marginBottom: '24px' }}
          >
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Diagnostic Category</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1-Score</th>
                    <th>Test Support</th>
                  </tr>
                </thead>
                <tbody>
                  {classRows.map((r) => (
                    <tr key={r.code}>
                      <td><code>{r.code}</code></td>
                      <td><b>{r.name}</b></td>
                      <td className="mono">{r.precision != null ? `${(r.precision * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{r.recall != null ? `${(r.recall * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono"><b>{r.f1 != null ? r.f1.toFixed(4) : '—'}</b></td>
                      <td className="mono">{r.support ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {bccRow && bccTotal != null && bccTotal > 0 && bccHits != null && bccToBkl != null && bccToAkiec != null && (
            <Card
              title="Basal Cell Carcinoma (BCC) Error Slice Summary"
              subtitle="Derived directly from the active confusion matrix (note: prior 69.8% was single-image BKL confidence on frozen backbone)"
              icon={<AlertCircle size={18} />}
            >
              <div className="table-responsive">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Transition</th>
                      <th>Observed Test Count</th>
                      <th>Share of BCC Test Cohort</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><b>BCC &rarr; BCC (True Positive)</b></td>
                      <td className="mono"><b>{bccHits} / {bccTotal}</b></td>
                      <td className="mono">{((bccHits / bccTotal) * 100).toFixed(2)}%</td>
                    </tr>
                    <tr>
                      <td><b>BCC &rarr; BKL</b></td>
                      <td className="mono">{bccToBkl} / {bccTotal}</td>
                      <td className="mono">{((bccToBkl / bccTotal) * 100).toFixed(2)}%</td>
                    </tr>
                    <tr>
                      <td><b>BCC &rarr; AKIEC</b></td>
                      <td className="mono">{bccToAkiec} / {bccTotal}</td>
                      <td className="mono">{((bccToAkiec / bccTotal) * 100).toFixed(2)}%</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      )}

      <div style={{ marginTop: '20px' }}>
        <Notice>
          Educational and research use only. Not a medical device. Outputs are model estimates, not a clinical diagnosis.
        </Notice>
      </div>
    </>
  );
}
