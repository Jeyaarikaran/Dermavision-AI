import { useEffect, useState } from 'react';
import {
  Layers,
  RefreshCw,
  CheckCircle2,
  HardDrive,
  LoaderCircle,
  X
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { RegisteredModel, ScreenId } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading, StatusPill } from '../components/UI';

export function RegistryScreen({
  onNavigate,
}: {
  onNavigate: (screen: ScreenId) => void;
}) {
  const [models, setModels] = useState<RegisteredModel[]>([]);
  const [directActivationEnabled, setDirectActivationEnabled] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activatingModel, setActivatingModel] = useState<RegisteredModel | null>(null);
  const [activating, setActivating] = useState(false);
  const [actionSuccess, setActionSuccess] = useState('');

  async function loadModels() {
    setLoading(true);
    setError('');
    try {
      const res = await api.registeredModels();
      setModels(res.models || []);
      setDirectActivationEnabled(Boolean(res.direct_activation_enabled));
    } catch (e) {
      setError(explainError(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadModels();
  }, []);

  useEffect(() => {
    if (!activatingModel || activating) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setActivatingModel(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activatingModel, activating]);

  async function handleConfirmActivate() {
    if (!activatingModel) return;
    setActivating(true);
    setError('');
    setActionSuccess('');
    try {
      await api.activateModel(activatingModel.filename);
      setActionSuccess(`Successfully activated ${activatingModel.filename} as the live production inference model.`);
      setActivatingModel(null);
      void loadModels();
    } catch (e) {
      setActivatingModel(null);
      setError(explainError(e));
    } finally {
      setActivating(false);
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="Operations / Model Lifecycle"
        title="Model Checkpoint Registry"
        description="Manage serialized PyTorch weights, inspect validation telemetry, and promote vetted checkpoints to production inference."
        action={
          <button type="button" className="button button-secondary" onClick={() => void loadModels()} disabled={loading}>
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Registry
          </button>
        }
      />

      {actionSuccess && <Notice tone="info">{actionSuccess}</Notice>}
      {error && <Notice tone="error">{error}</Notice>}
      {!loading && !directActivationEnabled && (
        <Notice tone="warning">
          Direct checkpoint overwrite activation is disabled in V17 to protect the verified V16 champion checkpoint (<code>artifacts/checkpoints/best_model.pt</code>).
        </Notice>
      )}

      <Card
        title="Registered Neural Checkpoints"
        subtitle="Saved in artifacts/checkpoints/ with SHA-256 and taxonomy integrity checks"
        icon={<HardDrive size={18} />}
      >
        {loading ? (
          <Loading label="Querying checkpoint registry..." />
        ) : models.length > 0 ? (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Status</th>
                  <th>Filename</th>
                  <th>Architecture</th>
                  <th>Variant</th>
                  <th>Best Epoch</th>
                  <th>Val Macro-F1</th>
                  <th>Checkpoint Size</th>
                  <th>Classes</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.path || m.model_id} style={m.is_active ? { backgroundColor: 'var(--teal-soft)' } : {}}>
                    <td>
                      {m.valid === false ? (
                        <StatusPill status="CORRUPTED" tone="danger" />
                      ) : m.is_active ? (
                        <StatusPill status="ACTIVE (LIVE)" tone="good" />
                      ) : (
                        <StatusPill status="Staged" tone="neutral" />
                      )}
                    </td>
                    <td>
                      <code>{m.filename}</code>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                        {m.path}
                        {m.sha256_prefix ? ` • sha256:${m.sha256_prefix}` : ''}
                      </div>
                    </td>
                    <td><b>{m.architecture}</b></td>
                    <td>{m.variant}</td>
                    <td className="mono">{m.epoch ?? '—'}</td>
                    <td className="mono">
                      <b>{m.val_macro_f1 != null ? m.val_macro_f1.toFixed(3) : '—'}</b>
                    </td>
                    <td className="mono">{m.size_mb} MB</td>
                    <td className="mono">{m.num_classes}</td>
                    <td>
                      {m.is_active ? (
                        <span style={{ fontSize: '11px', color: 'var(--teal)', fontWeight: 600 }}>
                          Currently Serving
                        </span>
                      ) : (
                        <button
                          type="button"
                          className="button button-secondary"
                          style={{ padding: '4px 8px', fontSize: '11px' }}
                          onClick={() => setActivatingModel(m)}
                          disabled={!directActivationEnabled || m.valid === false}
                          title={
                            m.valid === false
                              ? (m.error || 'Checkpoint failed integrity verification')
                              : !directActivationEnabled
                                ? 'Disabled in V17.0 Foundation to protect champion checkpoint'
                                : 'Promote checkpoint'
                          }
                        >
                          {m.valid === false ? 'Invalid' : directActivationEnabled ? 'Promote to Live' : 'Protected'}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            icon={<Layers />}
            title="No Registered Models"
            description="Run training to generate and register atomic best_model.pt checkpoints in the artifacts directory."
            action={
              <button type="button" className="button button-primary" onClick={() => onNavigate('model-training')}>
                Train Model &rarr;
              </button>
            }
          />
        )}
      </Card>

      {/* Activation Confirmation Modal */}
      {activatingModel && (
        <div className="modal-backdrop" onClick={() => { if (!activating) setActivatingModel(null); }}>
          <div
            className="modal-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="registry-activate-modal-title"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h3 id="registry-activate-modal-title">Promote Model to Production</h3>
              <button
                type="button"
                className="icon-button"
                aria-label="Close activation dialog"
                disabled={activating}
                onClick={() => setActivatingModel(null)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="modal-body" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div className="notice notice-warning">
                Are you sure you want to promote <b>{activatingModel.filename}</b> to live production?
                All new dermoscopic image predictions and Grad-CAM explanations will immediately use these weights.
              </div>
              <div style={{ fontSize: '13px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <div><b>Architecture:</b> {activatingModel.architecture}</div>
                <div><b>Variant:</b> {activatingModel.variant}</div>
                <div><b>Validation Macro-F1:</b> {activatingModel.val_macro_f1 ?? 'N/A'}</div>
                <div><b>Checkpoint File Size:</b> {activatingModel.size_mb} MB</div>
              </div>
            </div>
            <div className="modal-footer" style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '16px' }}>
              <button
                type="button"
                className="button button-secondary"
                onClick={() => setActivatingModel(null)}
                disabled={activating}
              >
                Cancel
              </button>
              <button
                type="button"
                className="button button-primary"
                onClick={() => void handleConfirmActivate()}
                disabled={activating}
              >
                {activating ? (
                  <>
                    <LoaderCircle className="spin" size={15} /> Activating...
                  </>
                ) : (
                  <>
                    <CheckCircle2 size={15} /> Confirm &amp; Activate
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
