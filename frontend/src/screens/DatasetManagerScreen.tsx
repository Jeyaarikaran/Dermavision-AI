import { useEffect, useRef, useState } from 'react';
import {
  Database,
  ShieldCheck,
  Layers3,
  Search,
  LoaderCircle,
  ChevronLeft,
  ChevronRight,
  X,
  FileCheck2
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { DatasetStatus, DatasetRecord, DatasetExplorerResponse, ScreenId, UserProfile } from '../types';
import { classes } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading, StatusPill } from '../components/UI';

export function DatasetManagerScreen({
  onNavigate,
  initialSearchQuery = '',
  user,
}: {
  onNavigate: (screen: ScreenId) => void;
  initialSearchQuery?: string;
  user?: UserProfile | null;
}) {
  const [status, setStatus] = useState<DatasetStatus | null>(null);
  const [validating, setValidating] = useState(false);
  const [error, setError] = useState('');

  // Explorer states
  const [explorerData, setExplorerData] = useState<DatasetExplorerResponse | null>(null);
  const [explorerLoading, setExplorerLoading] = useState(false);
  const [explorerError, setExplorerError] = useState('');
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});
  const [page, setPage] = useState(1);
  const [selectedSplit, setSelectedSplit] = useState<string>('');
  const [selectedDx, setSelectedDx] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>(initialSearchQuery);
  const [submittedSearch, setSubmittedSearch] = useState<string>(initialSearchQuery.trim());
  const [selectedRecord, setSelectedRecord] = useState<DatasetRecord | null>(null);
  const [modalImgBroken, setModalImgBroken] = useState(false);
  const explorerAbortRef = useRef<AbortController | null>(null);

  async function loadStatus() {
    try {
      const res = await api.datasetStatus();
      setStatus(res);
    } catch (e) {
      try {
        const pub = await api.datasetIntegrity();
        setStatus(pub);
      } catch {
        setError(explainError(e));
      }
    }
  }

  useEffect(() => {
    void loadStatus();
    return () => {
      explorerAbortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    const trimmed = initialSearchQuery.trim();
    setSearchQuery(initialSearchQuery);
    setSubmittedSearch(trimmed);
    setPage(1);
  }, [initialSearchQuery]);

  useEffect(() => {
    explorerAbortRef.current?.abort();
    const controller = new AbortController();
    explorerAbortRef.current = controller;

    async function fetchPage() {
      setExplorerLoading(true);
      setExplorerError('');
      setBrokenImages({});
      try {
        const res = await api.datasetExplorer(
          {
            page,
            page_size: 24,
            split: selectedSplit || undefined,
            dx: selectedDx || undefined,
            search: submittedSearch || undefined,
          },
          controller.signal
        );
        if (controller.signal.aborted) return;
        setExplorerData(res);
      } catch (e) {
        if (controller.signal.aborted) return;
        setExplorerData(null);
        setExplorerError(explainError(e));
      } finally {
        if (!controller.signal.aborted) {
          setExplorerLoading(false);
        }
      }
    }

    void fetchPage();
    return () => {
      controller.abort();
    };
  }, [page, selectedSplit, selectedDx, submittedSearch]);

  useEffect(() => {
    setModalImgBroken(false);
    if (!selectedRecord) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setSelectedRecord(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [selectedRecord]);

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    setPage(1);
    setSubmittedSearch(searchQuery.trim());
  }

  async function handleValidate() {
    setValidating(true);
    setError('');
    try {
      const res = await api.validateDataset();
      setStatus(res);
    } catch (e) {
      setError(explainError(e));
    } finally {
      setValidating(false);
    }
  }

  const totalCount = status?.configured && status.total_images ? status.total_images : null;
  const canonicalOrder = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc'];
  const classMeta: Record<string, { label: string; risk: string }> = {
    nv: { label: 'Melanocytic nevi', risk: 'LOW' },
    mel: { label: 'Melanoma (Malignant)', risk: 'HIGH_SUSPICION' },
    bkl: { label: 'Benign keratosis-like lesions', risk: 'LOW' },
    bcc: { label: 'Basal cell carcinoma', risk: 'HIGH_SUSPICION' },
    akiec: { label: 'Actinic keratoses', risk: 'MODERATE' },
    vasc: { label: 'Vascular lesions', risk: 'LOW' },
    df: { label: 'Dermatofibroma', risk: 'LOW' },
  };

  const classBreakdown = totalCount
    ? canonicalOrder.map((code) => {
        const count = status?.class_counts?.[code] ?? 0;
        const pct = totalCount > 0 ? (count / totalCount) * 100 : 0;
        return {
          code,
          label: classMeta[code]?.label || code,
          count,
          pct: Math.round(pct * 10) / 10,
          risk: classMeta[code]?.risk || 'LOW',
        };
      })
    : [];

  const trainCount = status?.split_counts?.train ?? null;
  const valCount = status?.split_counts?.validation ?? null;
  const testCount = status?.split_counts?.test ?? null;

  return (
    <>
      <PageHeading
        eyebrow="Research / Dataset Management"
        title="Dataset Manager &amp; Explorer"
        description="Audit Unified Dermoscopy multi-dataset (HAM10000 + ISIC 2019), verify patient-level zero-leakage partitions, and explore individual dermoscopic cases."
        action={
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              type="button"
              className="button button-secondary"
              onClick={() => void handleValidate()}
              disabled={validating || !user || user.role !== 'admin'}
              title={!user || user.role !== 'admin' ? 'Sign in as admin to trigger dataset re-validation' : 'Run SHA-256 & governance check'}
            >
              {validating ? (
                <>
                  <LoaderCircle className="spin" size={14} /> Validating SHA-256...
                </>
              ) : (
                <>
                  <ShieldCheck size={14} /> Re-Validate Integrity
                </>
              )}
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => onNavigate('model-training')}
            >
              Configure Training &rarr;
            </button>
          </div>
        }
      />

      {error && <Notice tone="error">{error}</Notice>}

      {/* Dataset Audit Summary KPI */}
      {totalCount != null ? (
        <div className="grid-3" style={{ marginBottom: '24px' }}>
          <Card title="Dataset Integrity Audit" icon={<FileCheck2 size={18} />}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginTop: '6px' }}>
              <StatusPill
                status={status?.validation_status || 'Unverified'}
                tone={
                  status?.validation_status === 'VALID' ||
                  (status?.validation_status?.includes('PASSED') && !status?.validation_status?.includes('BLOCKED'))
                    ? 'good'
                    : status?.validation_status?.includes('MALFORMED')
                    ? 'danger'
                    : 'warning'
                }
              />
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                {status?.lesion_leakage_checked ? 'Zero-Leakage Audited' : 'Integrity Pending'}
              </span>
            </div>
            <p className="muted" style={{ marginTop: '10px', fontSize: '13px' }}>
              {totalCount.toLocaleString()} canonical 7-class images across unified manifests. Missing: {status?.missing_files ?? '—'}, synthetic singletons: {status?.synthetic_singleton_count?.toLocaleString() ?? '—'}.
            </p>
            {status?.governance && (
              status.governance.audit_available ? (
                <div style={{ marginTop: '8px', fontSize: '11px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                  Audit: <b className="mono">{status.governance.audit_status || 'VERIFIED'}</b> | Within-split exact dup groups: <b className="mono">{status.governance.exact_within_split_duplicate_groups ?? '—'}</b> | Cross-split exact: <b className="mono">{status.governance.exact_cross_split_duplicate_groups ?? '—'}</b> | Unprocessed pHash pairs: <b className="mono">{status.governance.perceptual_unprocessed_candidate_pairs ?? '—'}</b>
                </div>
              ) : (
                <div style={{ marginTop: '8px', fontSize: '11px', color: 'var(--warning)', lineHeight: 1.5 }}>
                  Governance Audit: <b className="mono">{status.governance.audit_status || 'UNAVAILABLE'}</b>
                  {status.governance.error ? ` — ${status.governance.error}` : ''}
                </div>
              )
            )}
            {status?.clean_candidate && (
              <div style={{ marginTop: '6px', fontSize: '11px', color: (status.clean_candidate.error || status.clean_candidate.audit_error) ? 'var(--danger)' : 'var(--teal)' }}>
                {status.clean_candidate.error || status.clean_candidate.audit_error ? (
                  <>Clean Candidate Error: {status.clean_candidate.error || status.clean_candidate.audit_error}</>
                ) : (
                  <>
                    Candidate <code>{status.clean_candidate.version || 'v17_clean_candidate'}</code> ({status.clean_candidate.total_records != null ? `${status.clean_candidate.total_records.toLocaleString()} rows` : '—'}):{' '}
                    <b>{status.clean_candidate.approved_for_training ? 'APPROVED' : (status.clean_candidate.status || 'PENDING_EXPLICIT_APPROVAL')}</b>
                  </>
                )}
              </div>
            )}
          </Card>

          <Card title="Lesion-Grouped Splits" icon={<Layers3 size={18} />}>
            <div className="split-list" style={{ marginTop: '6px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', borderBottom: '1px solid var(--border)' }}>
                <span><b>Train Split</b></span>
                <span className="mono">{trainCount != null ? `${trainCount.toLocaleString()} images` : '—'}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', borderBottom: '1px solid var(--border)' }}>
                <span><b>Validation Split</b></span>
                <span className="mono">{valCount != null ? `${valCount.toLocaleString()} images` : '—'}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
                <span><b>Test Held-Out</b></span>
                <span className="mono">{testCount != null ? `${testCount.toLocaleString()} images` : '—'}</span>
              </div>
            </div>
          </Card>

          <Card title="Dataset Specifications" icon={<Database size={18} />}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '13px', marginTop: '6px' }}>
              <div><b>Source:</b> {status?.dataset_version || 'Unified Multi-Dataset'}</div>
              <div><b>Canonical Manifests:</b> unified_train / val / test.csv</div>
              <div><b>Quarantine:</b> {status?.quarantined_records_count != null ? `${status.quarantined_records_count.toLocaleString()} non-7-class records isolated` : 'Unavailable'}</div>
              <div><b>Taxonomy:</b> Canonical 7-class (akiec, bcc, bkl, df, mel, nv, vasc)</div>
            </div>
          </Card>
        </div>
      ) : (
        <Notice tone="warning">
          {status?.error || 'Canonical dataset manifests or audit telemetry unavailable from backend.'}
        </Notice>
      )}

      {/* 7-Class Distribution Table */}
      {classBreakdown.length > 0 && totalCount != null && (
        <Card
          title="Canonical 7-Class Diagnosis Distribution"
          subtitle="Unified Multi-Dataset Representation (HAM10000 + ISIC 2019)"
          icon={<Database size={18} />}
          style={{ marginBottom: '24px' }}
        >
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Diagnostic Entity</th>
                  <th>Count</th>
                  <th>Frequency</th>
                  <th>Clinical Risk Level</th>
                  <th>Target Imbalance Weight</th>
                </tr>
              </thead>
              <tbody>
                {classBreakdown.map((c) => (
                  <tr key={c.code}>
                    <td>
                      <code>{c.code}</code>
                    </td>
                    <td><b>{c.label}</b></td>
                    <td className="mono">{c.count.toLocaleString()}</td>
                    <td>{c.pct}%</td>
                    <td>
                      <span className={`risk-badge risk-${c.risk}`}>
                        {c.risk.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="mono">
                      {c.count > 0 ? `${(totalCount / (7 * c.count)).toFixed(2)}x` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Interactive Image Explorer */}
      <Card
        title="Interactive Dataset Explorer"
        subtitle="Browse and inspect canonical unified dermoscopic records"
        icon={<Search size={18} />}
      >
        {/* Explorer Filters and Search Bar */}
        <div className="explorer-toolbar" style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginBottom: '16px' }}>
          <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '8px', flex: '1', minWidth: '240px' }}>
            <div className="input-with-icon" style={{ flex: 1 }}>
              <Search size={16} className="input-icon" />
              <input
                type="text"
                placeholder="Search by Image ID (e.g. ISIC_0024306) or Lesion ID..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            <button type="submit" className="button button-secondary">
              Search
            </button>
          </form>

          {/* Split Filter */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Split:</span>
            <select
              value={selectedSplit}
              onChange={(e) => {
                setSelectedSplit(e.target.value);
                setPage(1);
              }}
              className="select-input"
              aria-label="Filter by dataset split"
            >
              <option value="">All Splits</option>
              <option value="train">{trainCount != null ? `Train (${trainCount.toLocaleString()})` : 'Train Split'}</option>
              <option value="val">{valCount != null ? `Validation (${valCount.toLocaleString()})` : 'Validation Split'}</option>
              <option value="test">{testCount != null ? `Test (${testCount.toLocaleString()})` : 'Test Split'}</option>
            </select>
          </div>

          {/* Diagnosis Filter */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Class:</span>
            <select
              value={selectedDx}
              onChange={(e) => {
                setSelectedDx(e.target.value);
                setPage(1);
              }}
              className="select-input"
              aria-label="Filter by diagnostic class"
            >
              <option value="">All Classes</option>
              {classes.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.code} - {c.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {explorerError && <Notice tone="error">{explorerError}</Notice>}

        {/* Explorer Gallery Grid */}
        {explorerLoading ? (
          <Loading label="Querying dataset manifests..." />
        ) : explorerData && explorerData.records.length > 0 ? (
          <>
            <div className="dataset-grid">
              {explorerData.records.map((item) => (
                <div
                  key={item.image_id}
                  role="button"
                  tabIndex={0}
                  aria-label={`Inspect lesion ${item.image_id} (${item.dx.toUpperCase()})`}
                  className={`dataset-card ${selectedRecord?.image_id === item.image_id ? 'active' : ''}`}
                  onClick={() => setSelectedRecord(item)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      setSelectedRecord(item);
                    }
                  }}
                >
                  <div className="dataset-thumb-wrapper">
                    {!item.has_image_file || brokenImages[item.image_id] ? (
                      <div className="thumb-placeholder">
                        <span>{item.dx.toUpperCase()}</span>
                      </div>
                    ) : (
                      <img
                        src={api.datasetImageUrl(item.image_id)}
                        alt={item.image_id}
                        className="dataset-thumb"
                        loading="lazy"
                        onError={() => {
                          setBrokenImages((prev) => ({ ...prev, [item.image_id]: true }));
                        }}
                      />
                    )}
                    <span className={`thumb-badge dx-${item.dx}`}>
                      {item.dx}
                    </span>
                  </div>
                  <div className="dataset-meta">
                    <b>{item.image_id}</b>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-secondary)' }}>
                      <span>{item.localization || 'unknown'}</span>
                      <span className="split-tag">{item.split}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Pagination Controls */}
            <div className="pagination-bar" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '20px' }}>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                Showing {(page - 1) * explorerData.page_size + 1} &ndash; {Math.min(page * explorerData.page_size, explorerData.total)} of {explorerData.total.toLocaleString()} records
              </span>

              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  type="button"
                  className="button button-secondary"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft size={16} /> Prev
                </button>
                <span className="page-indicator" style={{ display: 'flex', alignItems: 'center', padding: '0 8px', fontSize: '13px' }}>
                  Page {page} of {explorerData.total_pages}
                </span>
                <button
                  type="button"
                  className="button button-secondary"
                  disabled={page >= explorerData.total_pages}
                  onClick={() => setPage((p) => Math.min(explorerData.total_pages, p + 1))}
                >
                  Next <ChevronRight size={16} />
                </button>
              </div>
            </div>
          </>
        ) : (
          <EmptyState
            icon={<Database />}
            title="No Records Found"
            description="No images match your search or filter criteria. Try clearing filters."
          />
        )}
      </Card>

      {/* Record Inspection Modal */}
      {selectedRecord && (
        <div className="modal-backdrop" onClick={() => setSelectedRecord(null)}>
          <div
            className="modal-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="dataset-detail-modal-title"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h3 id="dataset-detail-modal-title">Image Detail: {selectedRecord.image_id}</h3>
              <button
                type="button"
                className="icon-button"
                aria-label="Close detail dialog"
                onClick={() => setSelectedRecord(null)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="modal-body" style={{ display: 'flex', gap: '20px', flexWrap: 'wrap' }}>
              <div style={{ width: '224px', height: '224px', borderRadius: '8px', overflow: 'hidden', background: 'var(--surface-muted)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                {!selectedRecord.has_image_file || modalImgBroken ? (
                  <div className="thumb-placeholder">
                    <span>{selectedRecord.dx.toUpperCase()} (Unavailable)</span>
                  </div>
                ) : (
                  <img
                    src={api.datasetImageUrl(selectedRecord.image_id)}
                    alt={selectedRecord.image_id}
                    style={{ width: '100%', height: '100%', objectFit: 'contain' }}
                    onError={() => setModalImgBroken(true)}
                  />
                )}
              </div>
              <div style={{ flex: 1, minWidth: '200px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div><b>Lesion ID:</b> <code className="mono">{selectedRecord.lesion_id}</code></div>
                <div><b>Ground Truth:</b> <span className={`risk-badge risk-${classes.find(c => c.code === selectedRecord.dx)?.risk || 'LOW'}`}>{selectedRecord.dx.toUpperCase()}</span></div>
                <div><b>Diagnosis Type:</b> {selectedRecord.dx_type || 'Unknown'}</div>
                <div><b>Patient Age:</b> {selectedRecord.age != null ? `${selectedRecord.age} years` : 'Unknown'}</div>
                <div><b>Patient Sex:</b> {selectedRecord.sex || 'Unknown'}</div>
                <div><b>Anatomical Site:</b> {selectedRecord.localization || 'Unknown'}</div>
                <div><b>Assigned Split:</b> <span className="split-tag">{selectedRecord.split.toUpperCase()}</span></div>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
