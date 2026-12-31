import { useEffect, useState } from 'react';
import {
  Activity,
  ArrowRight,
  BarChart3,
  HardDrive,
  Network,
  RefreshCw,
  Terminal
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { ScreenId, TrainingHistoryResponse, TrainingJob } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading, StatusPill } from '../components/UI';

export function TrainingScreen({
  activeJob: _activeJob,
  onJobUpdate: _onJobUpdate,
  onNavigate,
}: {
  activeJob: TrainingJob | null;
  onJobUpdate: (job: TrainingJob) => void;
  onNavigate: (screen: ScreenId) => void;
}) {
  const [historyData, setHistoryData] = useState<TrainingHistoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadHistory() {
    setLoading(true);
    setError('');
    try {
      const res = await api.trainingHistory();
      setHistoryData(res);
    } catch (e) {
      setError(explainError(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadHistory();
  }, []);

  const [selectedRunId, setSelectedRunId] = useState<string>('');
  const allRuns = historyData?.runs || [];
  const latest =
    (selectedRunId ? allRuns.find((r) => r.run_id === selectedRunId) : null) ||
    historyData?.latest_run ||
    allRuns[0] ||
    null;
  const epochHistory = latest?.history;
  const numEpochs = epochHistory?.train_loss?.length ?? 0;

  return (
    <>
      <PageHeading
        eyebrow="Research / Model Training Engine"
        title="Training Telemetry &amp; CLI History"
        description="Inspect verified historical training trajectories recorded from disk artifacts."
        action={
          <div style={{ display: 'flex', gap: '8px' }}>
            <button type="button" className="button button-secondary" onClick={() => void loadHistory()} disabled={loading}>
              <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh History
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => onNavigate('model-evaluation')}
            >
              <BarChart3 size={15} /> Inspect Evaluation <ArrowRight size={14} />
            </button>
          </div>
        }
      />

      <Notice tone="info">
        <b>Execution Mode:</b> Training is currently managed through the command-line training pipeline.
        In-API training execution is disabled to protect the V16 champion checkpoint and run-isolate experiments.
      </Notice>

      {error && <Notice tone="warning">{error}</Notice>}

      <div className="grid-2" style={{ marginBottom: '24px', marginTop: '16px' }}>
        <Card
          title="Command-Line Training Pipeline"
          subtitle="Run isolated experiments under artifacts/training_runs/"
          icon={<Terminal size={18} />}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              Every CLI run verifies all dataset integrity &amp; governance gates (including Gate 7) and writes isolated checkpoints
              without modifying <code>artifacts/checkpoints/best_model.pt</code>.
            </p>
            <div className="metric-box">
              <span>Smoke Test Command (1 Epoch, 5 Batches)</span>
              <code style={{ fontSize: '11px', display: 'block', marginTop: '4px', wordBreak: 'break-all' }}>
                .\.venv\Scripts\python.exe scripts/train_full.py --epochs 1 --max-batches 5 --experiment-id smoke_test
              </code>
            </div>
            <div className="metric-box">
              <span>Full Isolated Run Command</span>
              <code style={{ fontSize: '11px', display: 'block', marginTop: '4px', wordBreak: 'break-all' }}>
                {historyData?.cli_command || '.\\.venv\\Scripts\\python.exe scripts/train_full.py --epochs 30 --batch-size 32 --experiment-id exp_v17_run1'}
              </code>
            </div>
          </div>
        </Card>

        <Card
          title={latest ? `Verified Run: ${latest.run_id}` : 'Verified Training Summary'}
          subtitle={latest ? `Source: ${latest.source}` : 'No verified training history artifact found'}
          icon={<Activity size={18} />}
        >
          {allRuns.length > 1 && (
            <div className="field-group" style={{ marginBottom: '12px' }}>
              <label htmlFor="training-run-select">Select Recorded Run ({allRuns.length} available)</label>
              <select
                id="training-run-select"
                className="select-input"
                value={latest?.run_id || ''}
                onChange={(e) => setSelectedRunId(e.target.value)}
              >
                {allRuns.map((run) => (
                  <option key={run.run_id} value={run.run_id}>
                    {run.run_id} {run.is_champion_run ? '(V16 Champion)' : '(Isolated Run)'}
                  </option>
                ))}
              </select>
            </div>
          )}
          {loading ? (
            <Loading label="Reading training history artifacts..." />
          ) : latest ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <StatusPill
                  status={latest.is_champion_run ? 'HISTORICAL V16 CHAMPION' : 'ISOLATED RUN'}
                  tone="good"
                />
                <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  Regime: <code>{latest.training_regime || '—'}</code> &bull; Variant: <code>{latest.variant || '—'}</code>
                </span>
              </div>

              <div className="grid-3">
                <div className="metric-box">
                  <span>Best Epoch</span>
                  <b>{latest.best_epoch ?? '—'} / {latest.epochs_completed ?? '—'}</b>
                </div>
                <div className="metric-box">
                  <span>Best Val Macro-F1</span>
                  <b style={{ color: 'var(--teal)' }}>
                    {latest.best_val_macro_f1 != null ? latest.best_val_macro_f1.toFixed(4) : '—'}
                  </b>
                </div>
                <div className="metric-box">
                  <span>Duration</span>
                  <b>
                    {latest.total_time_seconds != null
                      ? `${(latest.total_time_seconds / 3600).toFixed(2)}h`
                      : '—'}
                  </b>
                </div>
              </div>

              <div className="metric-box">
                <span>Training / Validation Sample Counts</span>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px', fontSize: '12px' }}>
                  <HardDrive size={14} style={{ color: 'var(--primary-blue)' }} />
                  <span>
                    Train: <b>{latest.train_samples?.toLocaleString() ?? '—'}</b> &bull; Validation: <b>{latest.val_samples?.toLocaleString() ?? '—'}</b>
                  </span>
                </div>
              </div>
            </div>
          ) : (
            <EmptyState
              icon={<Network />}
              title="No Verified Training History"
              description="Not available — no verified training history artifact exists on disk."
            />
          )}
        </Card>
      </div>

      {latest && numEpochs > 0 && (
        <Card
          title="Recorded Epoch Trajectory"
          subtitle={`${numEpochs} completed epochs loaded directly from ${latest.source}`}
          icon={<BarChart3 size={18} />}
        >
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Epoch</th>
                  <th>Train Loss</th>
                  <th>Train Acc</th>
                  <th>Val Loss</th>
                  <th>Val Overall Acc</th>
                  <th>Val Balanced Acc</th>
                  <th>Val Macro-F1</th>
                </tr>
              </thead>
              <tbody>
                {Array.from({ length: numEpochs }, (_, i) => {
                  const epNum = i + 1;
                  const isBest = epNum === latest.best_epoch;
                  return (
                    <tr key={epNum} style={isBest ? { backgroundColor: 'var(--teal-soft)' } : undefined}>
                      <td className="mono">
                        <b>{epNum}</b> {isBest && <span style={{ color: 'var(--teal)', fontSize: '11px' }}>(Best)</span>}
                      </td>
                      <td className="mono">{epochHistory?.train_loss?.[i] != null ? epochHistory.train_loss[i].toFixed(4) : '—'}</td>
                      <td className="mono">{epochHistory?.train_acc?.[i] != null ? `${(epochHistory.train_acc[i] * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{epochHistory?.val_loss?.[i] != null ? epochHistory.val_loss[i].toFixed(4) : '—'}</td>
                      <td className="mono">{epochHistory?.val_overall_acc?.[i] != null ? `${(epochHistory.val_overall_acc[i] * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{epochHistory?.val_balanced_acc?.[i] != null ? `${(epochHistory.val_balanced_acc[i] * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono"><b>{epochHistory?.val_macro_f1?.[i] != null ? epochHistory.val_macro_f1[i].toFixed(4) : '—'}</b></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}
