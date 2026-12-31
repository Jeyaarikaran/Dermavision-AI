import { useEffect, useRef, useState } from 'react';
import {
  Save,
  Server,
  Sliders,
  Shield,
  Folder,
  Palette,
  LoaderCircle,
  RefreshCw
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { ScreenId } from '../types';
import { Card, PageHeading, Notice } from '../components/UI';

export function SettingsScreen({
  theme,
  onToggleTheme,
  onNavigate: _onNavigate,
}: {
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
  onNavigate: (screen: ScreenId) => void;
}) {
  const [activeTab, setActiveTab] = useState<'general' | 'paths' | 'training' | 'safety' | 'api'>('general');
  const [apiUrl, setApiUrl] = useState(() => {
    return (typeof window !== 'undefined' && localStorage.getItem('dv_setting_api_url')) || import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
  });
  const [melanomaThreshold, setMelanomaThreshold] = useState(() => {
    return (typeof window !== 'undefined' && localStorage.getItem('dv_setting_mel_thresh')) || '0.25';
  });
  const [minSharpness, setMinSharpness] = useState(() => {
    return (typeof window !== 'undefined' && localStorage.getItem('dv_setting_sharpness')) || '2.5';
  });
  const [defaultBatch, setDefaultBatch] = useState(() => {
    return (typeof window !== 'undefined' && localStorage.getItem('dv_setting_batch')) || '32';
  });
  const [defaultEpochs, setDefaultEpochs] = useState(() => {
    return (typeof window !== 'undefined' && localStorage.getItem('dv_setting_epochs')) || '30';
  });
  const [ampFp16, setAmpFp16] = useState(() => {
    if (typeof window === 'undefined') return true;
    const saved = localStorage.getItem('dv_setting_amp_fp16');
    return saved !== null ? saved === 'true' : true;
  });
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState('');
  const [savedNoticeTone, setSavedNoticeTone] = useState<'info' | 'error'>('info');
  const [apiTesting, setApiTesting] = useState(false);
  const [apiStatus, setApiStatus] = useState<string>('');
  const saveTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (saveTimerRef.current !== null) {
        window.clearTimeout(saveTimerRef.current);
      }
    };
  }, []);

  async function handleSave() {
    setSavedNotice('');
    const parsedEpochs = Number(defaultEpochs);
    const parsedMel = Number(melanomaThreshold);
    const parsedSharp = Number(minSharpness);
    const trimmedUrl = apiUrl.trim();

    if (!Number.isInteger(parsedEpochs) || parsedEpochs < 1 || parsedEpochs > 500) {
      setSavedNotice('Default epochs must be a whole number between 1 and 500.');
      setSavedNoticeTone('error');
      return;
    }
    if (!Number.isFinite(parsedMel) || parsedMel < 0.05 || parsedMel > 0.5) {
      setSavedNotice('Melanoma safety trigger must be between 0.05 and 0.50.');
      setSavedNoticeTone('error');
      return;
    }
    if (!Number.isFinite(parsedSharp) || parsedSharp < 0 || parsedSharp > 10) {
      setSavedNotice('Minimum image sharpness score must be between 0 and 10.');
      setSavedNoticeTone('error');
      return;
    }
    if (trimmedUrl && !/^https?:\/\/[^\s]+$/i.test(trimmedUrl)) {
      setSavedNotice('Backend Base URL must start with http:// or https:// (or leave blank for the Vite proxy).');
      setSavedNoticeTone('error');
      return;
    }

    setSaving(true);
    if (saveTimerRef.current !== null) {
      window.clearTimeout(saveTimerRef.current);
    }
    saveTimerRef.current = window.setTimeout(() => {
      try {
        localStorage.setItem('dv_setting_mel_thresh', String(parsedMel));
        localStorage.setItem('dv_setting_sharpness', String(parsedSharp));
        localStorage.setItem('dv_setting_batch', defaultBatch);
        localStorage.setItem('dv_setting_epochs', String(parsedEpochs));
        localStorage.setItem('dv_setting_amp_fp16', String(ampFp16));
        if (trimmedUrl) {
          localStorage.setItem('dv_setting_api_url', trimmedUrl);
        } else {
          localStorage.removeItem('dv_setting_api_url');
        }
        setSavedNotice('Local browser UI preferences saved. Custom API Base URL takes effect immediately; backend training/inference thresholds remain controlled via YAML/CLI configuration.');
        setSavedNoticeTone('info');
      } catch (e) {
        setSavedNotice(`Could not persist browser preferences: ${explainError(e)}`);
        setSavedNoticeTone('error');
      } finally {
        setSaving(false);
        saveTimerRef.current = null;
      }
    }, 250);
  }

  async function testApi() {
    setApiTesting(true);
    setApiStatus('');
    const targetBase = apiUrl.trim().replace(/\/$/, '');
    try {
      if (!targetBase || targetBase === api.baseUrl) {
        await api.health();
      } else {
        const controller = new AbortController();
        const tid = window.setTimeout(() => controller.abort(), 8000);
        try {
          const resp = await fetch(`${targetBase}/api/v1/health`, { signal: controller.signal });
          if (!resp.ok) {
            throw new Error(`HTTP ${resp.status}`);
          }
        } finally {
          window.clearTimeout(tid);
        }
      }
      setApiStatus('API connection verified (200 OK)');
    } catch (e) {
      setApiStatus(`Connection failed: ${explainError(e)}`);
    } finally {
      setApiTesting(false);
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="Configuration / System Preferences"
        title="Workbench Settings"
        description="Manage environment paths, clinical risk thresholds, model training defaults, and backend connections."
        action={
          <button type="button" className="button button-primary" onClick={() => void handleSave()} disabled={saving}>
            {saving ? <LoaderCircle className="spin" size={14} /> : <Save size={14} />}
            {saving ? 'Saving...' : 'Save Settings'}
          </button>
        }
      />

      {savedNotice && <Notice tone={savedNoticeTone}>{savedNotice}</Notice>}

      {/* Settings Navigation Tabs */}
      <div className="segmented-control" style={{ marginBottom: '20px', display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
        <button
          type="button"
          className={`button button-secondary ${activeTab === 'general' ? 'active' : ''}`}
          onClick={() => setActiveTab('general')}
        >
          <Palette size={14} /> General &amp; Appearance
        </button>
        <button
          type="button"
          className={`button button-secondary ${activeTab === 'paths' ? 'active' : ''}`}
          onClick={() => setActiveTab('paths')}
        >
          <Folder size={14} /> Storage Paths
        </button>
        <button
          type="button"
          className={`button button-secondary ${activeTab === 'training' ? 'active' : ''}`}
          onClick={() => setActiveTab('training')}
        >
          <Sliders size={14} /> Training Defaults
        </button>
        <button
          type="button"
          className={`button button-secondary ${activeTab === 'safety' ? 'active' : ''}`}
          onClick={() => setActiveTab('safety')}
        >
          <Shield size={14} /> Clinical Thresholds
        </button>
        <button
          type="button"
          className={`button button-secondary ${activeTab === 'api' ? 'active' : ''}`}
          onClick={() => setActiveTab('api')}
        >
          <Server size={14} /> Backend &amp; API
        </button>
      </div>

      {/* Tab: General */}
      {activeTab === 'general' && (
        <Card title="Appearance &amp; User Interface" icon={<Palette size={18} />}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <b>Interface Theme</b>
                <p className="muted" style={{ fontSize: '12px' }}>
                  Choose between the Dark Research Dashboard or High-Contrast Clean Light theme.
                </p>
              </div>
              <button type="button" className="button button-secondary" onClick={onToggleTheme}>
                Current: {theme === 'dark' ? 'Dark Research' : 'Clean Light Mode'}
              </button>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <b>Display Language</b>
                <p className="muted" style={{ fontSize: '12px' }}>Standard scientific English (US / UK).</p>
              </div>
              <select className="select-input" defaultValue="en">
                <option value="en">English (Medical/Scientific)</option>
              </select>
            </div>
          </div>
        </Card>
      )}

      {/* Tab: Storage Paths */}
      {activeTab === 'paths' && (
        <Card title="Repository Directory Configuration" icon={<Folder size={18} />}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div className="field-group">
              <label>Raw Dermoscopic Image Archives</label>
              <input type="text" defaultValue="data/raw/ham10000/ & data/raw/isic2019/" readOnly />
              <small style={{ color: 'var(--text-secondary)' }}>Configured in configs/data.yaml (24,895 unified active images)</small>
            </div>
            <div className="field-group">
              <label>Canonical Unified Split Manifests</label>
              <input type="text" defaultValue="data/manifests/unified_train.csv | unified_val.csv | unified_test.csv" readOnly />
            </div>
            <div className="field-group">
              <label>Model Checkpoints Storage</label>
              <input type="text" defaultValue="artifacts/checkpoints/" readOnly />
            </div>
          </div>
        </Card>
      )}

      {/* Tab: Training Defaults */}
      {activeTab === 'training' && (
        <Card title="Default Training Hyperparameters" icon={<Sliders size={18} />}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div className="field-group">
              <label>Default Epochs</label>
              <input
                type="number"
                min="1"
                max="500"
                step="1"
                value={defaultEpochs}
                onChange={(e) => setDefaultEpochs(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label>Default Batch Size</label>
              <select
                value={defaultBatch}
                onChange={(e) => setDefaultBatch(e.target.value)}
                className="select-input"
              >
                <option value="16">16 (Low Memory)</option>
                <option value="32">32 (Default Recommended)</option>
                <option value="64">64 (High Throughput)</option>
              </select>
            </div>
            <div className="field-group">
              <label>Input Image Size</label>
              <input type="text" defaultValue="224 x 224 RGB" readOnly />
            </div>
            <div className="field-group">
              <label>Mixed Precision (AMP FP16)</label>
              <div style={{ display: 'flex', alignItems: 'center', height: '38px' }}>
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={ampFp16}
                    onChange={(e) => setAmpFp16(e.target.checked)}
                  />
                  <span>Enable torch.cuda.amp / torch.amp</span>
                </label>
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Tab: Clinical Thresholds */}
      {activeTab === 'safety' && (
        <Card title="Clinical Safety &amp; Risk Triage Thresholds" icon={<Shield size={18} />}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="field-group">
              <label>Melanoma High-Suspicion Safety Trigger (Posterior Probability)</label>
              <input
                type="number"
                step="0.05"
                min="0.05"
                max="0.50"
                value={melanomaThreshold}
                onChange={(e) => setMelanomaThreshold(e.target.value)}
              />
              <small style={{ color: 'var(--text-secondary)' }}>
                Lowering this threshold (e.g. 0.20) flags suspicious lesions for priority specialist review even when Melanoma is not the single highest argmax class.
              </small>
            </div>
            <div className="field-group">
              <label>Minimum Image Sharpness Score (0–10 Scale; Backend Warning &lt; 2.5)</label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="10"
                value={minSharpness}
                onChange={(e) => setMinSharpness(e.target.value)}
              />
              <small style={{ color: 'var(--text-secondary)' }}>
                Matches backend finite-difference gradient sharpness score (0.0–10.0). Uploads below 2.5 trigger a sub-optimal focus notice.
              </small>
            </div>
          </div>
        </Card>
      )}

      {/* Tab: API Connectivity */}
      {activeTab === 'api' && (
        <Card title="Backend API Configuration" icon={<Server size={18} />}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="field-group">
              <label>FastAPI Backend Base URL</label>
              <input
                type="text"
                value={apiUrl}
                onChange={(e) => setApiUrl(e.target.value)}
              />
            </div>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              <button
                type="button"
                className="button button-secondary"
                onClick={() => void testApi()}
                disabled={apiTesting}
              >
                {apiTesting ? <LoaderCircle className="spin" size={14} /> : <RefreshCw size={14} />}
                {apiTesting ? 'Testing Health...' : 'Test Connection'}
              </button>
              {apiStatus && (
                <span
                  style={{
                    fontSize: '12px',
                    fontWeight: 600,
                    color: apiStatus.includes('verified') ? 'var(--success)' : 'var(--danger)',
                  }}
                >
                  {apiStatus}
                </span>
              )}
            </div>
          </div>
        </Card>
      )}
    </>
  );
}
