import { useEffect, useState } from 'react';
import {
  Activity,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Cpu,
  Database,
  FileSearch,
  FlaskConical,
  Layers,
  Network,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Zap
} from 'lucide-react';
import { api } from '../api/client';
import type {
  DatasetStatus,
  EvaluationData,
  Experiment,
  ModelInfo,
  ReadinessResponse,
  ScreenId,
  SystemTelemetry,
  TrainingJob
} from '../types';
import { Card, EmptyState, Loading, MetricValue, Notice, PageHeading, StatusPill } from '../components/UI';

const CANONICAL_CODES = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc'];

const CLASS_COLOR_MAP: Record<string, string> = {
  nv: '#0D9488',
  mel: '#DC2626',
  bkl: '#4F6D8F',
  bcc: '#D97706',
  akiec: '#7C6BC9',
  vasc: '#BE185D',
  df: '#5B8DB8',
};

const CLASS_LABEL_MAP: Record<string, string> = {
  nv: 'Melanocytic nevi',
  mel: 'Melanoma',
  bkl: 'Benign keratosis',
  bcc: 'Basal cell carcinoma',
  akiec: 'Actinic keratoses',
  vasc: 'Vascular lesions',
  df: 'Dermatofibroma',
};

export function DashboardScreen({
  apiOnline,
  modelInfo,
  readiness,
  onNavigate,
  onRefreshStatus,
}: {
  apiOnline: boolean | null;
  modelInfo: ModelInfo | null;
  readiness?: ReadinessResponse | null;
  onNavigate: (screen: ScreenId) => void;
  onRefreshStatus?: () => void;
  activeJob?: TrainingJob | null;
}) {
  const [telemetry, setTelemetry] = useState<SystemTelemetry | null>(null);
  const [datasetStatus, setDatasetStatus] = useState<DatasetStatus | null>(null);
  const [evalData, setEvalData] = useState<EvaluationData | null>(null);
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [telemetryError, setTelemetryError] = useState('');

  async function loadData() {
    setTelemetryError('');
    try {
      const [telemRes, dsRes, expRes, evalRes] = await Promise.allSettled([
        api.systemMonitoring(),
        api.datasetStatus().catch(() => api.datasetIntegrity()),
        api.experiments(),
        api.evaluation(),
      ]);

      let failedCount = 0;
      if (telemRes.status === 'fulfilled') setTelemetry(telemRes.value);
      else failedCount += 1;
      if (dsRes.status === 'fulfilled') setDatasetStatus(dsRes.value);
      else failedCount += 1;
      if (expRes.status === 'fulfilled') setExperiments(expRes.value.experiments || []);
      else failedCount += 1;
      if (evalRes.status === 'fulfilled') setEvalData(evalRes.value);
      else failedCount += 1;

      if (failedCount === 4) {
        setTelemetryError('Unable to reach backend telemetry endpoints at http://127.0.0.1:8000.');
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, []);

  function handleRefresh() {
    setRefreshing(true);
    onRefreshStatus?.();
    void loadData();
  }

  const totalImages = datasetStatus?.configured && datasetStatus.total_images ? datasetStatus.total_images : null;
  const classDist = totalImages
    ? CANONICAL_CODES.map((code) => {
        const count = datasetStatus?.class_counts?.[code] ?? 0;
        const pct = totalImages > 0 ? (count / totalImages) * 100 : 0;
        return {
          code,
          label: CLASS_LABEL_MAP[code] || code,
          count,
          pct: Math.round(pct * 10) / 10,
          color: CLASS_COLOR_MAP[code] || '#667085',
        };
      })
    : [];

  const evalAvailable = Boolean(evalData && evalData.available !== false && evalData.metrics);
  const metrics = evalAvailable ? evalData?.metrics : null;
  const perClass = evalAvailable ? evalData?.per_class_metrics : null;

  const macroF1 = metrics?.macro_f1 != null ? Number(metrics.macro_f1).toFixed(4) : null;
  const accRaw = metrics?.overall_accuracy ?? metrics?.accuracy;
  const overallAcc = accRaw != null ? `${(Number(accRaw) * 100).toFixed(2)}%` : null;
  const balancedAcc = metrics?.balanced_accuracy != null ? `${(Number(metrics.balanced_accuracy) * 100).toFixed(2)}%` : null;
  const bccRecall = perClass?.bcc?.recall != null ? `${(perClass.bcc.recall * 100).toFixed(2)}%` : null;
  const bccPrecision = perClass?.bcc?.precision != null ? `${(perClass.bcc.precision * 100).toFixed(2)}%` : null;
  const melRecall = perClass?.mel?.recall != null ? `${(perClass.mel.recall * 100).toFixed(2)}%` : null;

  return (
    <>
      <PageHeading
        eyebrow="Research Platform / Overview"
        title="DermaVision AI — Research Dashboard"
        description={`Artifact-backed operational status and benchmark telemetry. API: ${
          apiOnline ? 'Online (127.0.0.1:8000)' : apiOnline === false ? 'Backend connection unavailable' : 'Checking...'
        } | Readiness: ${readiness?.ready ? 'Ready' : readiness === null ? 'Unavailable' : 'Not Ready'}`}
        action={
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              type="button"
              className="button button-secondary"
              onClick={handleRefresh}
              disabled={refreshing}
            >
              <RefreshCw size={14} className={refreshing ? 'spin' : ''} />
              {refreshing ? 'Refreshing...' : 'Refresh Telemetry'}
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => onNavigate('image-analysis')}
            >
              <FileSearch size={15} /> Analyze Image <ArrowRight size={14} />
            </button>
          </div>
        }
      />

      {telemetryError && apiOnline !== false && (
        <Notice tone="warning">{telemetryError}</Notice>
      )}

      {apiOnline === false && (
        <Notice tone="warning">
          Backend connection unavailable. Start FastAPI on <code>127.0.0.1:8000</code> to load verified dataset, checkpoint, and evaluation telemetry.
        </Notice>
      )}

      <div className="hero-card">
        <div>
          <span className="hero-kicker">
            <Sparkles size={14} /> DERMAVISION AI V17.0 FOUNDATION &bull; VERIFIED BASELINE
          </span>
          <h2>
            {modelInfo?.available ? modelInfo.name : 'Model status awaiting backend verification'}<br />
            <em>Unified Dermoscopic Research Platform (7 Canonical Classes)</em>
          </h2>
          <p>
            Trained end-to-end on unified HAM10000 and ISIC 2019 manifests using weighted CrossEntropyLoss
            ({modelInfo?.training_regime || 'full_finetune'}). All dashboard KPIs bind strictly to verified
            disk artifacts without hardcoded metric placeholders.
          </p>
          <div style={{ display: 'flex', gap: '10px', marginTop: '14px', flexWrap: 'wrap' }}>
            <button type="button" className="button button-light" onClick={() => onNavigate('image-analysis')}>
              <FileSearch size={15} /> Launch Image Analysis
            </button>
            <button type="button" className="button button-secondary" onClick={() => onNavigate('model-training')}>
              <Network size={15} /> Training History &amp; CLI
            </button>
            <button type="button" className="button button-secondary" onClick={() => onNavigate('model-evaluation')}>
              <BarChart3 size={15} /> View Evaluation Matrix
            </button>
          </div>
        </div>
      </div>

      {/* 6 KPI Cards — zero fabricated defaults */}
      <div className="metric-grid-six" style={{ marginBottom: '24px' }}>
        <div className="metric-card">
          <div className="metric-card-header">
            <span>Unified Dataset</span>
            <Database size={16} className="metric-icon-blue" />
          </div>
          <MetricValue value={totalImages != null ? totalImages.toLocaleString() : null} />
          <small className="metric-sub">
            {datasetStatus?.split_counts?.train != null
              ? `${datasetStatus.split_counts.train.toLocaleString()} train · ${datasetStatus.split_counts.validation?.toLocaleString() ?? '—'} val · ${datasetStatus.split_counts.test?.toLocaleString() ?? '—'} test`
              : 'Not available'}
          </small>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <span>Model Readiness</span>
            <Layers size={16} className="metric-icon-teal" />
          </div>
          <div style={{ fontSize: '15px', fontWeight: 700, color: readiness?.ready ? 'var(--teal)' : 'var(--warning)', marginTop: '4px' }}>
            {readiness?.ready ? 'READY' : readiness === null ? 'UNAVAILABLE' : 'NOT READY'}
          </div>
          <small className="metric-sub">Temp T={modelInfo?.temperature ?? '—'}</small>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <span>Verified Runs</span>
            <FlaskConical size={16} className="metric-icon-purple" />
          </div>
          <MetricValue value={experiments.length > 0 ? experiments.length : null} />
          <small className="metric-sub">From /api/v1/experiments</small>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <span>Active Champion</span>
            <Zap size={16} className="metric-icon-gold" />
          </div>
          <div style={{ fontSize: '15px', fontWeight: 700, color: 'var(--primary-blue)', marginTop: '4px' }}>
            {modelInfo?.available ? modelInfo.name : 'Model unavailable'}
          </div>
          <small className="metric-sub">
            {modelInfo?.available ? `Variant: ${modelInfo.variant} · Ep ${modelInfo.epoch ?? '—'}` : 'Valid checkpoint required'}
          </small>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <span>Held-Out Macro-F1</span>
            <Activity size={16} className="metric-icon-green" />
          </div>
          <MetricValue value={macroF1} />
          <small className="metric-sub">
            {overallAcc ? `Acc: ${overallAcc} (Bal: ${balancedAcc ?? '—'})` : 'No verified evaluation'}
          </small>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <span>BCC / MEL Recall</span>
            <CheckCircle2 size={16} className="metric-icon-teal" />
          </div>
          <MetricValue value={bccRecall} />
          <small className="metric-sub">
            {bccRecall ? `BCC Prec: ${bccPrecision ?? '—'} · MEL Rec: ${melRecall ?? '—'}` : 'No verified evaluation'}
          </small>
        </div>
      </div>

      {/* Research Status Highlights */}
      {evalAvailable && (
        <Card style={{ marginBottom: '24px', borderLeft: '4px solid var(--teal)' }}>
          <div style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
            <ShieldCheck size={28} style={{ color: 'var(--teal)', flexShrink: 0, marginTop: '2px' }} />
            <div>
              <h3 style={{ margin: '0 0 6px 0', fontSize: '16px', fontWeight: 600 }}>
                Verified V16 Baseline Summary &amp; V17 Research Priority
              </h3>
              <p style={{ margin: '0 0 10px 0', fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                V16 end-to-end fine-tuning achieved <b>{bccRecall}</b> BCC recall ({bccPrecision} precision). However,
                held-out Melanoma recall remains <b>{melRecall}</b> — making Melanoma sensitivity optimization the primary objective for V17.1.
              </p>
            </div>
          </div>
        </Card>
      )}

      {/* Grid: 7-Class Distribution + Real-time Hardware Telemetry */}
      <div className="grid-2" style={{ marginBottom: '24px' }}>
        <Card
          title="Diagnostic Class Distribution"
          subtitle={totalImages ? `${totalImages.toLocaleString()} Unified Records` : 'Dataset status unavailable'}
          icon={<Database size={18} />}
          action={
            <button type="button" className="button button-secondary" onClick={() => onNavigate('dataset-manager')}>
              Explore Dataset &rarr;
            </button>
          }
        >
          {classDist.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '8px' }}>
              {classDist.map((c) => (
                <div key={c.code} style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                    <span style={{ fontWeight: 600 }}>
                      <code style={{ color: c.color, marginRight: '6px' }}>{c.code}</code>
                      {c.label}
                    </span>
                    <span style={{ color: 'var(--text-secondary)' }}>
                      {c.count.toLocaleString()} ({c.pct}%)
                    </span>
                  </div>
                  <div className="progress-rail" style={{ height: '6px' }}>
                    <span className="reached" style={{ flex: c.pct / 100, backgroundColor: c.color }} />
                    <span style={{ flex: 1 - c.pct / 100, backgroundColor: 'transparent' }} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={<Database />}
              title="Dataset Metrics Unavailable"
              description="Connect to the backend API to inspect canonical unified manifest class counts."
            />
          )}
        </Card>

        <Card
          title="Hardware & Runtime Telemetry"
          subtitle="Live Host Computing Infrastructure"
          icon={<Cpu size={18} />}
          action={
            <button type="button" className="button button-secondary" onClick={() => onNavigate('system-monitoring')}>
              Full Telemetry &rarr;
            </button>
          }
        >
          {loading ? (
            <Loading label="Probing system hardware..." />
          ) : telemetry ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Cpu size={16} style={{ color: 'var(--primary-blue)' }} />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '13px' }}>
                      {telemetry.gpu.cuda_available
                        ? telemetry.gpu.device_name
                        : `${telemetry.host.cpu_count} CPU Cores Active`}
                    </div>
                    <small style={{ color: 'var(--text-secondary)' }}>
                      CUDA: {telemetry.gpu.cuda_available ? 'Enabled (PyTorch)' : 'Not Available (CPU Mode)'}
                    </small>
                  </div>
                </div>
                <StatusPill
                  status={telemetry.gpu.cuda_available ? 'CUDA Accelerated' : 'CPU Runtime'}
                  tone={telemetry.gpu.cuda_available ? 'good' : 'warning'}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                <div className="metric-box">
                  <span>Host OS</span>
                  <b style={{ fontSize: '13px' }}>{telemetry.host.os}</b>
                </div>
                <div className="metric-box">
                  <span>Python Version</span>
                  <b style={{ fontSize: '13px' }}>{telemetry.host.python_version.split(' ')[0]}</b>
                </div>
                <div className="metric-box">
                  <span>PyTorch Engine</span>
                  <b style={{ fontSize: '13px' }}>{telemetry.gpu.pytorch_version}</b>
                </div>
                <div className="metric-box">
                  <span>Storage Free</span>
                  <b style={{ fontSize: '13px' }}>{telemetry.host.disk_free_gb} GB</b>
                </div>
              </div>
            </div>
          ) : (
            <EmptyState
              icon={<Cpu />}
              title="Hardware Telemetry Unavailable"
              description="Backend connection unavailable."
            />
          )}
        </Card>
      </div>

      {/* Verified Experiment Comparison Table */}
      <Card
        title="Verified Model Benchmark Summary"
        subtitle="Populated exclusively from real backend evaluation records"
        icon={<Activity size={18} />}
        action={
          <button type="button" className="button button-secondary" onClick={() => onNavigate('experiments')}>
            View All Experiments &rarr;
          </button>
        }
      >
        {experiments.length > 0 ? (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Run ID</th>
                  <th>Variant</th>
                  <th>Macro-F1</th>
                  <th>Overall Acc</th>
                  <th>Balanced Acc</th>
                  <th>BCC Recall</th>
                  <th>Melanoma Recall</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((exp) => {
                  const m = exp.metrics || {};
                  const a = m.overall_accuracy ?? m.accuracy;
                  return (
                    <tr key={exp.run_id} style={exp.is_champion ? { backgroundColor: 'var(--teal-soft)' } : undefined}>
                      <td><code>{exp.run_id}</code></td>
                      <td><b>{exp.model_variant}</b></td>
                      <td className="mono"><b>{m.macro_f1 != null ? m.macro_f1.toFixed(4) : '—'}</b></td>
                      <td className="mono">{a != null ? `${(a * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{m.balanced_accuracy != null ? `${(m.balanced_accuracy * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{m.bcc_recall != null ? `${(m.bcc_recall * 100).toFixed(2)}%` : '—'}</td>
                      <td className="mono">{m.melanoma_sensitivity != null ? `${(m.melanoma_sensitivity * 100).toFixed(2)}%` : '—'}</td>
                      <td>
                        <StatusPill status={exp.is_champion ? 'V16 Champion' : exp.status.toUpperCase()} tone="good" />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            icon={<Activity />}
            title="No Verified Experiment Results Available"
            description="Run model evaluation via CLI to populate verified benchmark rows."
          />
        )}
      </Card>

      <div style={{ marginTop: '20px' }}>
        <Notice>
          Educational and research use only. Not a medical device. Outputs are model estimates, not a clinical diagnosis.
        </Notice>
      </div>
    </>
  );
}
