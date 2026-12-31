import { useEffect, useRef, useState } from 'react';
import {
  Cpu,
  HardDrive,
  RefreshCw,
  Server,
  Zap,
  FileCheck
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { SystemTelemetry, ScreenId } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading, StatusPill } from '../components/UI';

export function SystemMonitoringScreen({
  onNavigate: _onNavigate,
}: {
  onNavigate: (screen: ScreenId) => void;
}) {
  const [telemetry, setTelemetry] = useState<SystemTelemetry | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [error, setError] = useState('');
  const inFlightRef = useRef(false);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  async function loadTelemetry() {
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    try {
      const res = await api.systemMonitoring();
      if (!mountedRef.current) return;
      setTelemetry(res);
      setError('');
    } catch (e) {
      if (!mountedRef.current) return;
      setError(explainError(e));
    } finally {
      inFlightRef.current = false;
      if (mountedRef.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }

  useEffect(() => {
    void loadTelemetry();
  }, []);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(() => {
      void loadTelemetry();
    }, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh]);

  function handleManualRefresh() {
    setRefreshing(true);
    void loadTelemetry();
  }

  return (
    <>
      <PageHeading
        eyebrow="Operations / Real-Time Telemetry"
        title="Hardware &amp; System Infrastructure"
        description="Monitor GPU acceleration, VRAM allocation, host computing resources, and active model storage."
        action={
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            <label className="checkbox-label" style={{ fontSize: '12px' }}>
              <input
                type="checkbox"
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
              />
              <span>Live Auto-Poll (5s)</span>
            </label>
            <button
              type="button"
              className="button button-secondary"
              onClick={handleManualRefresh}
              disabled={refreshing}
            >
              <RefreshCw size={14} className={refreshing ? 'spin' : ''} />
              {refreshing ? 'Polling...' : 'Refresh'}
            </button>
          </div>
        }
      />

      {error && <Notice tone="error">{error}</Notice>}

      {loading ? (
        <Loading label="Polling hardware and storage telemetry..." />
      ) : telemetry ? (
        <>
          {/* Top Status Strip */}
          <div className="grid-3" style={{ marginBottom: '24px' }}>
            <Card title="Compute Accelerator" icon={<Zap size={18} />}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '6px' }}>
                <StatusPill
                  status={telemetry.gpu.cuda_available ? 'CUDA Accelerated' : 'CPU Runtime'}
                  tone={telemetry.gpu.cuda_available ? 'good' : 'warning'}
                />
              </div>
              <p className="muted" style={{ marginTop: '10px', fontSize: '13px' }}>
                <b>Device:</b> {telemetry.gpu.device_name || 'Standard Host Processor'}<br />
                <b>PyTorch:</b> {telemetry.gpu.pytorch_version}
              </p>
            </Card>

            <Card title="Host Environment" icon={<Server size={18} />}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '6px' }}>
                <StatusPill status={telemetry.host.os.toUpperCase()} tone="neutral" />
                <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  {telemetry.host.cpu_count} CPU Cores
                </span>
              </div>
              <p className="muted" style={{ marginTop: '10px', fontSize: '13px' }}>
                <b>Python:</b> {telemetry.host.python_version.split(' ')[0]}<br />
                <b>Kernel:</b> {telemetry.host.os_release}
              </p>
            </Card>

            <Card title="Active Model Status" icon={<FileCheck size={18} />}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '6px' }}>
                <StatusPill
                  status={telemetry.active_checkpoint.exists ? 'Best Checkpoint Ready' : 'Awaiting Training'}
                  tone={telemetry.active_checkpoint.exists ? 'good' : 'warning'}
                />
              </div>
              <p className="muted" style={{ marginTop: '10px', fontSize: '13px' }}>
                <b>Size:</b> {telemetry.active_checkpoint.size_mb} MB<br />
                <b>Path:</b> <code>artifacts/checkpoints/best_model.pt</code>
              </p>
            </Card>
          </div>

          {/* VRAM & Disk Storage Detail */}
          <div className="grid-2" style={{ marginBottom: '24px' }}>
            {/* VRAM Telemetry */}
            <Card
              title="GPU Memory (VRAM) Telemetry"
              subtitle={telemetry.gpu.cuda_available ? 'Dedicated CUDA Device Memory' : 'CPU Unified Memory Mode'}
              icon={<Cpu size={18} />}
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                  <span>VRAM Utilization</span>
                  <span className="mono">
                    {telemetry.gpu.vram_used_mb} MB / {telemetry.gpu.vram_total_mb} MB (
                    {telemetry.gpu.vram_total_mb > 0
                      ? Math.round((telemetry.gpu.vram_used_mb / telemetry.gpu.vram_total_mb) * 100)
                      : 0}
                    %)
                  </span>
                </div>

                <div className="progress-rail" style={{ height: '8px' }}>
                  {(() => {
                    const vramRatio = telemetry.gpu.vram_total_mb > 0
                      ? Math.max(0, Math.min(1, telemetry.gpu.vram_used_mb / telemetry.gpu.vram_total_mb))
                      : 0;
                    return (
                      <>
                        <span
                          className="reached"
                          style={{
                            flex: vramRatio,
                            backgroundColor: 'var(--teal)',
                          }}
                        />
                        <span style={{ flex: 1 - vramRatio, backgroundColor: 'transparent' }} />
                      </>
                    );
                  })()}
                </div>

                <div className="grid-3" style={{ marginTop: '8px' }}>
                  <div className="metric-box">
                    <span>Allocated VRAM</span>
                    <b className="mono">{telemetry.gpu.vram_used_mb} MB</b>
                  </div>
                  <div className="metric-box">
                    <span>Free VRAM</span>
                    <b className="mono">{telemetry.gpu.vram_free_mb} MB</b>
                  </div>
                  <div className="metric-box">
                    <span>Total Dedicated</span>
                    <b className="mono">{telemetry.gpu.vram_total_mb} MB</b>
                  </div>
                </div>
              </div>
            </Card>

            {/* Disk & Repository Storage */}
            <Card
              title="Storage Allocation &amp; Datasets"
              subtitle="Filesystem and repository footprint"
              icon={<HardDrive size={18} />}
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                  <span>Host Disk Utilization</span>
                  <span className="mono">
                    {telemetry.host.disk_free_gb} GB Free / {telemetry.host.disk_total_gb} GB Total
                  </span>
                </div>

                <div className="progress-rail" style={{ height: '8px' }}>
                  {(() => {
                    const diskUsedRatio = telemetry.host.disk_total_gb > 0
                      ? Math.max(0, Math.min(1, (telemetry.host.disk_total_gb - telemetry.host.disk_free_gb) / telemetry.host.disk_total_gb))
                      : 0;
                    return (
                      <>
                        <span
                          className="reached"
                          style={{
                            flex: diskUsedRatio,
                            backgroundColor: 'var(--primary-blue)',
                          }}
                        />
                        <span style={{ flex: 1 - diskUsedRatio, backgroundColor: 'transparent' }} />
                      </>
                    );
                  })()}
                </div>

                <div className="grid-2" style={{ marginTop: '8px' }}>
                  <div className="metric-box" style={{ display: 'flex', justifyContent: 'space-between', gap: '8px' }}>
                    <span>Datasets Storage (data/)</span>
                    <b className="mono">
                      {telemetry.host.dataset_storage_mb != null
                        ? `${telemetry.host.dataset_storage_mb} MB`
                        : 'Pending scan'}
                    </b>
                  </div>
                  <div className="metric-box" style={{ display: 'flex', justifyContent: 'space-between', gap: '8px' }}>
                    <span>Artifacts &amp; Checkpoints</span>
                    <b className="mono">
                      {telemetry.host.artifacts_storage_mb != null
                        ? `${telemetry.host.artifacts_storage_mb} MB`
                        : 'Pending scan'}
                    </b>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </>
      ) : (
        <EmptyState
          icon={<Server />}
          title="Telemetry Unavailable"
          description="Ensure backend FastAPI service is running on port 8000."
        />
      )}
    </>
  );
}
