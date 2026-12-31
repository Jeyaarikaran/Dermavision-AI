import { useEffect, useRef, useState } from 'react';
import {
  FileSearch,
  Upload,
  ArrowRight,
  ShieldCheck,
  Microscope,
  LoaderCircle,
  Sparkles
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type { ModelInfo, Prediction, ScreenId } from '../types';
import { classes } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading } from '../components/UI';

export function ImageAnalysisScreen({
  file,
  onFile,
  prediction,
  onPrediction,
  modelInfo,
  onNavigate,
}: {
  file: File | null;
  onFile: (f: File | null) => void;
  prediction: Prediction | null;
  onPrediction: (p: Prediction | null) => void;
  modelInfo?: ModelInfo | null;
  onNavigate: (screen: ScreenId) => void;
}) {
  const [preview, setPreview] = useState('');
  const [loading, setLoading] = useState(false);
  const [presetLoading, setPresetLoading] = useState(false);
  const [error, setError] = useState('');
  const [drag, setDrag] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (!file) {
      setPreview('');
      return;
    }
    const u = URL.createObjectURL(file);
    setPreview(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);

  async function loadPreset(type: 'melanoma' | 'nevus' | 'bcc' | 'vascular') {
    if (loading || presetLoading) return;
    const presetMap = {
      melanoma: 'ISIC_0024400',
      nevus: 'ISIC_0024311',
      bcc: 'ISIC_0024454',
      vascular: 'ISIC_0024375',
    };
    const imgId = presetMap[type];
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setPresetLoading(true);
    setError('');
    try {
      const res = await fetch(api.datasetImageUrl(imgId), { signal: controller.signal });
      if (!res.ok) throw new Error(`Could not fetch ${imgId} from dataset. Ensure the backend is running.`);
      const blob = await res.blob();
      if (controller.signal.aborted) return;
      const mime = blob.type || 'image/jpeg';
      const ext = mime === 'image/png' ? 'png' : mime === 'image/webp' ? 'webp' : mime === 'image/bmp' ? 'bmp' : 'jpg';
      const sampleFile = new File([blob], `${imgId}_${type}.${ext}`, { type: mime });
      onFile(sampleFile);
      onPrediction(null);
    } catch (e) {
      if (controller.signal.aborted) return;
      setError(
        e instanceof Error
          ? e.message
          : 'Failed to load preset image. Ensure the backend API is running at http://127.0.0.1:8000.'
      );
    } finally {
      if (!controller.signal.aborted) {
        setPresetLoading(false);
      }
    }
  }

  async function handleAnalyze() {
    if (!file) {
      setError('Please select or drop a dermoscopic image first.');
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    onPrediction(null); // Never display previous prediction while a new image is being processed
    setError('');
    try {
      const res = await api.predict(file, controller.signal);
      if (controller.signal.aborted) return;
      onPrediction(res);
    } catch (e) {
      if (controller.signal.aborted) return;
      setError(explainError(e));
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }

  // Find class details and preserve backend safety override risk_level
  const currentClassInfo = prediction
    ? classes.find((c) => c.code === prediction.predicted_code) || {
        code: prediction.predicted_code,
        label: prediction.display_label,
        risk: 'LOW',
      }
    : null;
  const resolvedRisk = prediction?.risk_level || currentClassInfo?.risk || 'LOW';
  const isAbstained = Boolean(prediction?.abstained);
  const reliabilityStatus = prediction?.reliability_status || 'PREDICTION_AVAILABLE';
  const imageDomain = prediction?.image_domain || 'UNKNOWN';
  const effectiveTemp = prediction?.calibration_temperature ?? modelInfo?.temperature ?? 1.0;
  const calStatus =
    prediction?.calibration_status ??
    modelInfo?.calibration_status ??
    (Math.abs(effectiveTemp - 1.0) > 1e-3 ? 'CALIBRATED' : 'UNCALIBRATED');

  return (
    <>
      <PageHeading
        eyebrow="Clinical Workbench / Inference"
        title="Dermoscopic Image Analysis"
        description="Perform multi-class dermoscopic lesion inference with temperature scaling, OOD abstention checks, and ABCD morphological profiling."
        action={
          prediction && (
            <button
              type="button"
              className="button button-primary"
              onClick={() => onNavigate('explainability')}
            >
              <Microscope size={15} /> Inspect Grad-CAM Saliency &rarr;
            </button>
          )
        }
      />

      {error && <Notice tone="error">{error}</Notice>}

      <div className="grid-2" style={{ marginBottom: '24px' }}>
        {/* Upload Zone & Samples */}
        <Card
          title="Dermoscopic Image Acquisition"
          subtitle="Drop image file or select a research sample"
          icon={<Upload size={18} />}
        >
          <div
            className={`dropzone ${drag ? 'dragging' : ''}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              if (loading || presetLoading) return;
              const f = e.dataTransfer.files[0];
              if (f) {
                onFile(f);
                onPrediction(null);
                setError('');
              }
            }}
          >
            {preview ? (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px' }}>
                <img
                  src={preview}
                  alt="Dermoscopy input"
                  style={{ width: '160px', height: '160px', objectFit: 'contain', backgroundColor: 'var(--surface-muted)', borderRadius: '8px', border: '2px solid var(--border)' }}
                />
                <span style={{ fontSize: '12px', fontWeight: 600 }}>{file?.name}</span>
                <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                  {file?.size ? `${Math.round(file.size / 1024)} KB` : ''}
                </span>
              </div>
            ) : (
              <>
                <div className="upload-icon">
                  <Upload size={24} />
                </div>
                <h3>Drag &amp; drop dermoscopic image</h3>
                <p>Supports JPEG, PNG, BMP, and WEBP (standard dermoscopic field of view)</p>
              </>
            )}

            <label
              className="button button-secondary"
              style={{ marginTop: '12px', opacity: (loading || presetLoading) ? 0.6 : 1, pointerEvents: (loading || presetLoading) ? 'none' : 'auto' }}
            >
              Choose Local Image
              <input
                type="file"
                accept="image/jpeg,image/png,image/bmp,image/webp"
                disabled={loading || presetLoading}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = '';
                  if (f) {
                    onFile(f);
                    onPrediction(null);
                    setError('');
                  }
                }}
                hidden
              />
            </label>
          </div>

          {/* Quick Real Dataset Presets */}
          <div style={{ marginTop: '16px' }}>
            <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
              Load Reference HAM10000 Dermoscopy Samples:
            </span>
            <div style={{ display: 'flex', gap: '8px', marginTop: '8px', flexWrap: 'wrap' }}>
              <button type="button" className="button button-secondary" disabled={loading || presetLoading} onClick={() => void loadPreset('melanoma')}>
                Melanoma Sample (ISIC_0024400)
              </button>
              <button type="button" className="button button-secondary" disabled={loading || presetLoading} onClick={() => void loadPreset('nevus')}>
                Nevus Sample (ISIC_0024311)
              </button>
              <button type="button" className="button button-secondary" disabled={loading || presetLoading} onClick={() => void loadPreset('bcc')}>
                BCC Sample (ISIC_0024454)
              </button>
              <button type="button" className="button button-secondary" disabled={loading || presetLoading} onClick={() => void loadPreset('vascular')}>
                Vascular Sample (ISIC_0024375)
              </button>
            </div>
          </div>

          <div style={{ marginTop: '16px' }}>
            <button
              type="button"
              className="button button-primary"
              onClick={() => void handleAnalyze()}
              disabled={!file || loading || presetLoading}
              style={{ width: '100%', justifyContent: 'center' }}
            >
              {loading ? (
                <>
                  <LoaderCircle className="spin" size={16} /> Computing Neural Prediction...
                </>
              ) : (
                <>
                  <FileSearch size={16} /> Run PyTorch Inference <ArrowRight size={15} />
                </>
              )}
            </button>
          </div>
        </Card>

        {/* Prediction Results & Differential Diagnosis */}
        <Card
          title="Diagnostic Assessment"
          subtitle={prediction ? `Inference Latency: ${prediction.inference_ms}ms` : 'Awaiting image analysis'}
          icon={<ShieldCheck size={18} />}
        >
          {loading ? (
            <Loading label="Running EfficientNet-B0 PyTorch forward pass..." />
          ) : prediction && currentClassInfo ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* Reliability & OOD Abstention Banner */}
              {isAbstained ? (
                <Notice tone={reliabilityStatus === 'LOW_CONFIDENCE' ? 'warning' : 'error'}>
                  <b>Prediction Abstained ({reliabilityStatus.replace(/_/g, ' ')})</b>
                  <p style={{ marginTop: '4px', marginBottom: '6px' }}>
                    This model is trained solely on contact dermoscopy images and abstains rather than issuing an unreliable classification on non-dermoscopic, web/clinical, or low-reliability inputs.
                  </p>
                  {prediction.abstention_reasons && prediction.abstention_reasons.length > 0 && (
                    <ul style={{ margin: '4px 0 6px 18px', padding: 0 }}>
                      {prediction.abstention_reasons.map((reason, idx) => (
                        <li key={idx}>{reason}</li>
                      ))}
                    </ul>
                  )}
                  <div className="mono" style={{ fontSize: '11px', opacity: 0.9 }}>
                    Domain (heuristic): {imageDomain}
                    {prediction.ood_energy_score != null
                      ? ` | Energy: ${prediction.ood_energy_score.toFixed(3)}`
                      : ''}
                    {` | Calibration: T=${effectiveTemp.toFixed(2)}`}
                  </div>
                </Notice>
              ) : (
                <Notice tone="info">
                  <b>Reliability Status: PREDICTION AVAILABLE</b>
                  <div className="mono" style={{ fontSize: '11px', marginTop: '2px' }}>
                    Domain (heuristic, unvalidated): {imageDomain} | Calibration: T={effectiveTemp.toFixed(2)} ({calStatus})
                  </div>
                </Notice>
              )}

              {/* Primary Diagnosis Header */}
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  paddingBottom: '12px',
                  borderBottom: '1px solid var(--border)',
                  opacity: isAbstained ? 0.6 : 1,
                }}
              >
                <div>
                  <div style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
                    {isAbstained
                      ? 'Abstained — Unreliable Raw Top Score (Do Not Rely On)'
                      : 'Top Neural Prediction'}
                  </div>
                  <h2 style={{ fontSize: '20px', color: 'var(--text-primary)', marginTop: '2px' }}>
                    {prediction.display_label}
                  </h2>
                  <code style={{ fontSize: '13px', color: 'var(--primary-blue)' }}>
                    {prediction.predicted_code.toUpperCase()}
                  </code>
                </div>
                <div style={{ textAlign: 'right' }}>
                  {isAbstained ? (
                    <span className="risk-badge risk-MODERATE">ABSTAINED</span>
                  ) : (
                    <span className={`risk-badge risk-${resolvedRisk}`}>
                      {resolvedRisk.replace('_', ' ')}
                    </span>
                  )}
                  <div style={{ fontSize: '18px', fontWeight: 800, marginTop: '4px', color: isAbstained ? 'var(--text-secondary)' : 'var(--teal)' }}>
                    {prediction.confidence != null
                      ? `${(prediction.confidence * 100).toFixed(1)}%`
                      : `${((prediction.probabilities[prediction.predicted_code] ?? 0) * 100).toFixed(1)}%`}
                  </div>
                </div>
              </div>

              {/* Quality & Uncertainty Safety Warnings */}
              {!isAbstained && prediction.uncertainty?.flagged && (
                <Notice tone="warning">
                  <b>Elevated Predictive Uncertainty ({prediction.uncertainty.method}):</b>{' '}
                  {prediction.uncertainty.message || 'Close top-class probabilities or high softmax entropy detected.'}
                  {prediction.uncertainty.entropy_score != null && (
                    <span className="mono" style={{ marginLeft: '6px' }}>
                      (entropy: {prediction.uncertainty.entropy_score.toFixed(3)}
                      {prediction.uncertainty.margin_score != null
                        ? `, margin: ${(prediction.uncertainty.margin_score * 100).toFixed(1)}%`
                        : ''}
                      )
                    </span>
                  )}
                </Notice>
              )}

              {prediction.quality &&
                (prediction.quality.quality_status
                  ? prediction.quality.quality_status !== 'GOOD'
                  : !prediction.quality.quality_verdict.toLowerCase().includes('excellent') &&
                    prediction.quality.quality_verdict !== 'GOOD') && (
                <Notice tone="warning">
                  <b>Image Quality Notice ({prediction.quality.quality_verdict}):</b>{' '}
                  Sharpness {prediction.quality.sharpness_score.toFixed(1)}, contrast {prediction.quality.contrast_score.toFixed(1)} ({prediction.quality.width}&times;{prediction.quality.height}px). Low quality may affect attribution stability.
                </Notice>
              )}

              {/* Top Differential Diagnoses */}
              {prediction.top_differential && prediction.top_differential.length > 0 && (
                <div>
                  <div style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    DIFFERENTIAL DIAGNOSIS (TOP 3)
                  </div>
                  <div className="diff-diag-list">
                    {prediction.top_differential.map((d, idx) => (
                      <div key={d.class_code} className="diff-diag-row">
                        <span>
                          <b>#{idx + 1}</b> {d.display_label} (<code>{d.class_code}</code>)
                        </span>
                        <b>{(d.probability * 100).toFixed(1)}%</b>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* 7-Class Softmax / Calibrated Probabilities */}
              <div>
                <div style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                  {Math.abs(effectiveTemp - 1.0) > 1e-3
                    ? `CALIBRATED PROBABILITY PROFILE (7 CLASSES, T=${effectiveTemp.toFixed(2)}, ${calStatus})`
                    : 'SOFTMAX PROBABILITY PROFILE (7 CLASSES, UNCALIBRATED T=1.0)'}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {classes.map((c) => {
                    const prob = prediction.probabilities[c.code] ?? 0;
                    const isTop = c.code === prediction.predicted_code;
                    return (
                      <div key={c.code} style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px' }}>
                          <span style={{ fontWeight: isTop ? 700 : 500, color: isTop ? 'var(--primary-blue)' : 'var(--text-primary)' }}>
                            <code>{c.code}</code> {c.label}
                          </span>
                          <span className="mono">{(prob * 100).toFixed(1)}%</span>
                        </div>
                        <div className="progress-rail" style={{ height: '5px' }}>
                          <span
                            className="reached"
                            style={{
                              flex: prob,
                              backgroundColor: isTop ? 'var(--primary-blue)' : 'var(--border-light)',
                            }}
                          />
                          <span style={{ flex: 1 - prob, backgroundColor: 'transparent' }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Inference Provenance & Cryptographic Trace */}
              <div style={{ marginTop: '8px', paddingTop: '12px', borderTop: '1px solid var(--border)', fontSize: '11px', color: 'var(--text-secondary)' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                  <div>
                    <b>Request ID:</b> <code className="mono">{prediction.request_id || 'live-eval'}</code>
                  </div>
                  <div>
                    <b>Inference Time:</b> <span className="mono">{prediction.inference_ms}ms</span>
                  </div>
                  <div>
                    <b>Image SHA-256:</b> <code className="mono">{prediction.image_sha256 ? `${prediction.image_sha256.substring(0, 12)}...` : 'computed-live'}</code>
                  </div>
                  <div>
                    <b>Model Checkpoint:</b> <code className="mono">{prediction.checkpoint_sha256 ? `ckpt:${prediction.checkpoint_sha256}` : 'active-weights'}</code>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <EmptyState
              icon={<FileSearch />}
              title="No Prediction Generated"
              description="Upload or choose a lesion image and click Run PyTorch Inference to compute diagnostic class probabilities."
            />
          )}
        </Card>
      </div>

      {/* ABCD Biomarker Analysis */}
      {prediction?.features && (
        <Card
          title="Morphological ABCD Biomarker Telemetry"
          subtitle="Computed geometric and colorimetric dermoscopy features"
          icon={<Sparkles size={18} />}
          style={{ marginBottom: '24px' }}
        >
          <div className="abcd-grid">
            <div className="abcd-card">
              <span>(A) Asymmetry Index</span>
              <b>{prediction.features.asymmetry_index} / 10</b>
              <small>Quadrant area variance</small>
            </div>
            <div className="abcd-card">
              <span>(B) Border Irregularity</span>
              <b>{prediction.features.border_irregularity} / 10</b>
              <small>Perimeter gradient complexity</small>
            </div>
            <div className="abcd-card">
              <span>(C) Color Entropy</span>
              <b>{prediction.features.color_entropy} / 10</b>
              <small>RGB channel dispersion</small>
            </div>
            <div className="abcd-card">
              <span>(D) Blue-White Veil</span>
              <b>{prediction.features.blue_veil_score} / 10</b>
              <small>Melanoma visual biomarker</small>
            </div>
          </div>
        </Card>
      )}

      <Notice>
        MANDATORY CLINICAL DISCLAIMER: DermaVision AI is a research decision-support prototype. Output probabilities are not clinical diagnoses and must be reviewed alongside biopsy pathology and full dermoscopic inspection by a qualified clinician.
      </Notice>
    </>
  );
}
