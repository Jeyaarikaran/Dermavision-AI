import { useEffect, useState } from 'react';
import {
  FlaskConical,
  RefreshCw,
  Search,
  BarChart3
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { Experiment, ScreenId } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading, StatusPill } from '../components/UI';

export function ExperimentsScreen({
  onNavigate,
  onEvaluateRun,
}: {
  onNavigate: (screen: ScreenId) => void;
  onEvaluateRun?: (runId: string) => void;
}) {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [apiMessage, setApiMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedVariant, setSelectedVariant] = useState<string>('');
  const [search, setSearch] = useState<string>('');

  async function loadExperiments() {
    setLoading(true);
    setError('');
    try {
      const res = await api.experiments();
      setExperiments(res.experiments || []);
      setApiMessage(res.message || '');
    } catch (e) {
      setExperiments([]);
      setError(explainError(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadExperiments();
  }, []);

  const filteredRuns = experiments.filter((run) => {
    const variant = run.model_variant || 'unknown';
    if (selectedVariant && variant !== selectedVariant) return false;
    if (
      search &&
      !(run.run_id || '').toLowerCase().includes(search.toLowerCase()) &&
      !variant.toLowerCase().includes(search.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  return (
    <>
      <PageHeading
        eyebrow="Research / Experiment Tracking"
        title="Experiment Management &amp; Benchmarks"
        description="Compare verified training and evaluation runs backed directly by disk artifacts."
        action={
          <div style={{ display: 'flex', gap: '8px' }}>
            <button type="button" className="button button-secondary" onClick={() => void loadExperiments()} disabled={loading}>
              <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Runs
            </button>
            <button type="button" className="button button-primary" onClick={() => onNavigate('model-training')}>
              Training CLI Info &rarr;
            </button>
          </div>
        }
      />

      {error && <Notice tone="warning">{error}</Notice>}

      <Card style={{ marginBottom: '20px' }}>
        <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
          <div className="input-with-icon" style={{ flex: 1, minWidth: '240px' }}>
            <Search size={16} className="input-icon" />
            <input
              type="text"
              placeholder="Search by Run ID or Variant..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Variant:</span>
            <select
              value={selectedVariant}
              onChange={(e) => setSelectedVariant(e.target.value)}
              className="select-input"
              aria-label="Filter by model variant"
            >
              <option value="">All Variants</option>
              <option value="baseline">Baseline EfficientNet-B0</option>
              <option value="cbam">CBAM Attention</option>
              <option value="transformer">Vision Transformer</option>
              <option value="hybrid">Hybrid (EffNet + CBAM + ViT)</option>
            </select>
          </div>
        </div>
      </Card>

      <Card
        title="Verified Experiment Runs"
        subtitle={`${filteredRuns.length} verified run(s) loaded from backend evaluation artifacts`}
        icon={<FlaskConical size={18} />}
      >
        {loading ? (
          <Loading label="Loading verified experiment records..." />
        ) : filteredRuns.length > 0 ? (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Run Identifier</th>
                  <th>Model Variant</th>
                  <th>Dataset &amp; Split</th>
                  <th>Overall Acc</th>
                  <th>Balanced Acc</th>
                  <th>Macro-F1</th>
                  <th>BCC Recall</th>
                  <th>Melanoma Recall</th>
                  <th>ROC-AUC</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {filteredRuns.map((r) => {
                  const m = r.metrics || {};
                  const acc = m.overall_accuracy ?? m.accuracy;
                  const balAcc = m.balanced_accuracy;
                  const rocAuc = m.macro_roc_auc ?? m.roc_auc;
                  return (
                    <tr key={r.run_id} style={r.is_champion ? { backgroundColor: 'var(--teal-soft)' } : undefined}>
                      <td>
                        <code>{r.run_id}</code>
                        {r.is_champion && (
                          <span
                            className="badge"
                            style={{ marginLeft: '6px', backgroundColor: 'var(--primary-blue)', color: '#fff', fontSize: '10px' }}
                          >
                            V16 Champion
                          </span>
                        )}
                      </td>
                      <td><b>{(r.model_variant || 'unknown').toUpperCase()}</b></td>
                      <td>{r.dataset} ({r.split_id})</td>
                      <td className="mono">{acc != null ? `${(acc * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{balAcc != null ? `${(balAcc * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono"><b>{m.macro_f1 != null ? m.macro_f1.toFixed(4) : '—'}</b></td>
                      <td className="mono">{m.bcc_recall != null ? `${(m.bcc_recall * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{m.melanoma_sensitivity != null ? `${(m.melanoma_sensitivity * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{rocAuc != null ? rocAuc.toFixed(4) : '—'}</td>
                      <td>
                        <StatusPill
                          status={(r.status || 'completed').toUpperCase()}
                          tone={r.status === 'completed' ? 'good' : 'neutral'}
                        />
                      </td>
                      <td>
                        <button
                          type="button"
                          className="button button-secondary"
                          style={{ padding: '4px 8px', fontSize: '11px' }}
                          onClick={() => {
                            if (onEvaluateRun) {
                              onEvaluateRun(r.run_id);
                            } else {
                              onNavigate('model-evaluation');
                            }
                          }}
                        >
                          <BarChart3 size={13} /> Evaluate
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            icon={<FlaskConical />}
            title="No Verified Experiment Results Available"
            description={apiMessage || 'No verified experiment results available. Execute evaluation via CLI to record metrics.'}
          />
        )}
      </Card>
    </>
  );
}
