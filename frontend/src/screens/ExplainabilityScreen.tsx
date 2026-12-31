import { useEffect, useRef, useState } from 'react';
import {
  Microscope,
  Sliders,
  Image as ImageIcon,
  LoaderCircle,
  Crosshair,
  Download
} from 'lucide-react';
import { api, explainError } from '../api/client';
import type {
  ModelInfo,
  Prediction,
  PreprocessingProvenance,
  SaliencyMetrics,
  ScreenId,
} from '../types';
import { classes } from '../types';
import { Card, EmptyState, Loading, Notice, PageHeading } from '../components/UI';

export function ExplainabilityScreen({
  file,
  prediction,
  modelInfo,
  onNavigate,
}: {
  file: File | null;
  prediction: Prediction | null;
  modelInfo?: ModelInfo | null;
  onNavigate: (screen: ScreenId) => void;
}) {
  const [preview, setPreview] = useState('');
  const [originalImageUri, setOriginalImageUri] = useState<string | null>(null);
  const [targetClass, setTargetClass] = useState<string>(prediction?.predicted_code || '');
  const [resolvedTargetClass, setResolvedTargetClass] = useState<string>('');
  const [xaiMethod, setXaiMethod] = useState<'gradcam' | 'gradcam++'>('gradcam++');
  const [opacity, setOpacity] = useState<number>(75);
  const [showContour, setShowContour] = useState<boolean>(true);
  const [showMarkers, setShowMarkers] = useState<boolean>(true);
  const [heatmap, setHeatmap] = useState<string>('');
  const [alphaHeatmap, setAlphaHeatmap] = useState<string>('');
  const [rawHeatmap, setRawHeatmap] = useState<string>('');
  const [contour, setContour] = useState<string>('');
  const [centroid, setCentroid] = useState<{ x: number; y: number } | null>(null);
  const [centroidNorm, setCentroidNorm] = useState<{ x: number; y: number } | null>(null);
  const [weightedCentroid, setWeightedCentroid] = useState<{ x: number; y: number } | null>(null);
  const [weightedCentroidNorm, setWeightedCentroidNorm] = useState<{ x: number; y: number } | null>(null);
  const [imgDimensions, setImgDimensions] = useState<[number, number] | null>(null);
  const [nativeMapResolution, setNativeMapResolution] = useState<[number, number] | null>(null);
  const [preprocessingMeta, setPreprocessingMeta] = useState<PreprocessingProvenance | null>(null);
  const [explainMethod, setExplainMethod] = useState<string>('');
  const [attributionStatus, setAttributionStatus] = useState<string>('OK');
  const [statusMessage, setStatusMessage] = useState<string>('');
  const [saliencyMetrics, setSaliencyMetrics] = useState<SaliencyMetrics | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState<'overlay' | 'heatmap' | 'contour' | 'compare' | 'original'>('overlay');
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    setOriginalImageUri(null);
    setNativeMapResolution(null);
    setPreprocessingMeta(null);
    setResolvedTargetClass('');
    if (!file) {
      setPreview('');
      setHeatmap('');
      setAlphaHeatmap('');
      setRawHeatmap('');
      setContour('');
      setCentroid(null);
      setCentroidNorm(null);
      setWeightedCentroid(null);
      setWeightedCentroidNorm(null);
      setImgDimensions(null);
      setSaliencyMetrics(null);
      return;
    }
    const u = URL.createObjectURL(file);
    setPreview(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);

  useEffect(() => {
    if (prediction?.predicted_code) {
      setTargetClass(prediction.predicted_code);
    }
  }, [prediction?.predicted_code]);

  async function handleGenerate(
    classOverride?: string,
    methodOverride?: 'gradcam' | 'gradcam++'
  ) {
    if (!file) {
      setError('Please select or upload a dermoscopic image first.');
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const signal = controller.signal;

    setLoading(true);
    setError('');
    setStatusMessage('');
    setAttributionStatus('OK');
    setExplainMethod('');
    try {
      const requestedClass = (classOverride !== undefined ? classOverride : targetClass).trim() || undefined;
      const res = await api.explain(file, requestedClass, methodOverride || xaiMethod, signal);
      if (signal.aborted) return;
      setOriginalImageUri(res.original_image_base64 || null);
      setHeatmap(res.heatmap_url || res.heatmap_base64 || '');
      setAlphaHeatmap(res.alpha_heatmap_base64 || '');
      setRawHeatmap(res.raw_heatmap_base64 || '');
      setContour(res.contour_base64 || '');
      setExplainMethod(res.method || '');
      setAttributionStatus(res.attribution_status || 'OK');
      setStatusMessage(res.message || '');
      setImgDimensions(res.image_dimensions || null);
      setNativeMapResolution(res.native_map_resolution || null);
      setPreprocessingMeta(res.preprocessing || null);
      setSaliencyMetrics(res.saliency_metrics || null);
      setResolvedTargetClass(res.target_class || '');

      setCentroid(res.lesion_center || null);
      if (res.lesion_center_norm) {
        setCentroidNorm(res.lesion_center_norm);
      } else if (res.lesion_center && res.image_dimensions) {
        setCentroidNorm({
          x: res.lesion_center.x / Math.max(1, res.image_dimensions[0] - 1),
          y: res.lesion_center.y / Math.max(1, res.image_dimensions[1] - 1),
        });
      } else {
        setCentroidNorm(null);
      }

      setWeightedCentroid(res.weighted_centroid || null);
      setWeightedCentroidNorm(res.weighted_centroid_norm || null);
    } catch (e) {
      if (signal.aborted) return;
      setError(explainError(e));
    } finally {
      if (!signal.aborted) {
        setLoading(false);
      }
    }
  }

  useEffect(() => {
    if (!file) return;
    setHeatmap('');
    setAlphaHeatmap('');
    setRawHeatmap('');
    setContour('');
    setCentroid(null);
    setCentroidNorm(null);
    setWeightedCentroid(null);
    setWeightedCentroidNorm(null);
    setSaliencyMetrics(null);
    void handleGenerate(targetClass, xaiMethod);
    return () => {
      abortRef.current?.abort();
    };
  }, [file, targetClass, xaiMethod]);

  function handleExportJson() {
    if (!saliencyMetrics && !explainMethod) return;
    const resolvedTarget = saliencyMetrics?.target_class || targetClass || 'top_predicted';
    const payload = {
      title: 'DermaVision AI Per-Image Visual Explainability Report',
      exported_at_utc: new Date().toISOString(),
      target_class: resolvedTarget,
      method: explainMethod || xaiMethod,
      attribution_status: attributionStatus,
      model_variant: modelInfo?.variant ?? prediction?.model_variant ?? null,
      checkpoint_sha256: prediction?.checkpoint_sha256 ?? null,
      image_sha256: prediction?.image_sha256 ?? null,
      image_dimensions: imgDimensions,
      native_map_resolution: nativeMapResolution,
      preprocessing: preprocessingMeta,
      peak_coords: centroid,
      peak_coords_norm: centroidNorm,
      weighted_centroid: weightedCentroid,
      weighted_centroid_norm: weightedCentroidNorm,
      saliency_metrics: saliencyMetrics,
      disclaimer: 'Educational and research use only. Not a medical device. Saliency maps highlight correlated pixel regions and do not verify biological causation.',
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `dermavision_xai_${resolvedTarget}_${xaiMethod.replace('+', 'p')}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function clampNorm01(value: number): number {
    return Math.max(0, Math.min(1, value));
  }

  function resolveNormPoint(
    normPt: { x: number; y: number } | null,
    pixelPt: { x: number; y: number } | null,
    dims: [number, number] | null
  ): { x: number; y: number } | null {
    if (normPt && Number.isFinite(normPt.x) && Number.isFinite(normPt.y)) {
      return { x: clampNorm01(normPt.x), y: clampNorm01(normPt.y) };
    }
    if (pixelPt && dims && dims[0] > 0 && dims[1] > 0) {
      return {
        x: clampNorm01(pixelPt.x / Math.max(1, dims[0] - 1)),
        y: clampNorm01(pixelPt.y / Math.max(1, dims[1] - 1)),
      };
    }
    return null;
  }

  const aspectRatioStyle = imgDimensions ? `${imgDimensions[0]} / ${imgDimensions[1]}` : '4 / 3';
  const baseImageSrc = originalImageUri || preview;
  const overlaySrc = alphaHeatmap || heatmap || rawHeatmap;
  const displayedTarget = saliencyMetrics?.target_class || targetClass || resolvedTargetClass || prediction?.predicted_code || '';
  const peakMarkerNorm = resolveNormPoint(centroidNorm, centroid, imgDimensions);
  const weightedMarkerNorm = resolveNormPoint(weightedCentroidNorm, weightedCentroid, imgDimensions);

  function renderViewerBox(mode: 'overlay' | 'heatmap' | 'contour' | 'original', maxW = '420px') {
    return (
      <div
        style={{
          position: 'relative',
          width: '100%',
          maxWidth: maxW,
          aspectRatio: aspectRatioStyle,
          borderRadius: '10px',
          overflow: 'hidden',
          border: '2px solid var(--border)',
          backgroundColor: 'var(--surface-muted)',
        }}
      >
        <img
          src={baseImageSrc}
          alt="Original dermoscopic lesion"
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'contain',
          }}
        />

        {mode === 'overlay' && overlaySrc && (
          <img
            src={overlaySrc}
            alt="Transparent Grad-CAM Overlay"
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'contain',
              opacity: opacity / 100,
              mixBlendMode: 'normal',
            }}
          />
        )}

        {mode === 'heatmap' && (rawHeatmap || heatmap) && (
          <img
            src={rawHeatmap || heatmap}
            alt="Raw JET Attribution Map"
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'contain',
              opacity: 1.0,
            }}
          />
        )}

        {contour && (mode === 'contour' || (mode === 'overlay' && showContour)) && (
          <img
            src={contour}
            alt="Multi-level Iso-Contours (50% amber, 75% cyan)"
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'contain',
              opacity: mode === 'contour' ? 0.95 : 0.85,
            }}
          />
        )}

        {showMarkers && mode !== 'original' && peakMarkerNorm && (
          <div
            title={`Peak activation (${centroid?.x ?? 0}, ${centroid?.y ?? 0})`}
            style={{
              position: 'absolute',
              left: `${peakMarkerNorm.x * 100}%`,
              top: `${peakMarkerNorm.y * 100}%`,
              transform: 'translate(-50%, -50%)',
              pointerEvents: 'none',
            }}
          >
            <Crosshair size={24} style={{ color: '#ffffff', filter: 'drop-shadow(0 0 4px #000000)' }} />
          </div>
        )}

        {showMarkers && mode !== 'original' && weightedMarkerNorm && (
          <div
            title={`Top-20% weighted centroid (${weightedCentroid?.x ?? 0}, ${weightedCentroid?.y ?? 0})`}
            style={{
              position: 'absolute',
              left: `${weightedMarkerNorm.x * 100}%`,
              top: `${weightedMarkerNorm.y * 100}%`,
              width: '10px',
              height: '10px',
              borderRadius: '999px',
              border: '2px solid #facc15',
              backgroundColor: 'rgba(250, 204, 21, 0.35)',
              transform: 'translate(-50%, -50%)',
              pointerEvents: 'none',
            }}
          />
        )}
      </div>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="Model Interpretability / XAI"
        title="Grad-CAM Visual Explainability"
        description="Inspect pixel-aligned feature attributions, transparent overlays, and multi-level iso-contours from PyTorch gradient hooks."
        action={
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="button button-secondary"
              onClick={() => onNavigate('image-analysis')}
            >
              &larr; Back to Analysis
            </button>
            <button
              type="button"
              className="button button-secondary"
              onClick={handleExportJson}
              disabled={!saliencyMetrics}
            >
              <Download size={14} /> Export XAI JSON
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => void handleGenerate(targetClass, xaiMethod)}
              disabled={!file || loading}
            >
              {loading ? (
                <>
                  <LoaderCircle className="spin" size={15} /> Computing Gradients...
                </>
              ) : (
                <>
                  <Microscope size={15} /> Re-Compute Saliency
                </>
              )}
            </button>
          </div>
        }
      />

      {error && <Notice tone="error">{error}</Notice>}
      {attributionStatus !== 'OK' && !loading && (
        <Notice tone="warning">
          <b>Attribution Warning ({attributionStatus}):</b>{' '}
          {statusMessage || `Gradients for class ${displayedTarget.toUpperCase()} were flat or non-finite. Overlay markers are omitted rather than fabricated.`}
        </Notice>
      )}
      {saliencyMetrics?.is_counterfactual && !loading && (
        <Notice tone="info">
          <b>Counterfactual Class Probe:</b> Probing <code>{displayedTarget.toUpperCase()}</code> while the model&apos;s top prediction is <code>{saliencyMetrics.predicted_class?.toUpperCase()}</code>.
        </Notice>
      )}
      {saliencyMetrics?.artifact_focus_warning && !loading && (
        <Notice tone="warning">
          <b>Border / Artifact Attention Warning:</b>{' '}
          {Math.round((saliencyMetrics.border_attention_ratio || 0) * 100)}% of saliency mass lies in the outer 10% border ring (possible dermoscope vignette, ruler, or edge shortcut).
        </Notice>
      )}

      <div className="grid-2" style={{ marginBottom: '24px' }}>
        {/* Visual Inspection Viewer */}
        <Card
          title="Grad-CAM Saliency Map Viewer"
          subtitle={`Target: ${displayedTarget ? `${displayedTarget.toUpperCase()} (${classes.find(c => c.code === displayedTarget)?.label || displayedTarget})` : 'Auto (Top Predicted)'} • ${xaiMethod.toUpperCase()}`}
          icon={<ImageIcon size={18} />}
        >
          {loading ? (
            <Loading label={`Computing ${xaiMethod.toUpperCase()} gradients for ${(displayedTarget || 'top class').toUpperCase()}...`} />
          ) : preview ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
              {activeTab === 'compare' ? (
                <div className="grid-3" style={{ width: '100%', gap: '10px' }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)' }}>Original</span>
                    {renderViewerBox('original', '220px')}
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)' }}>Alpha Overlay</span>
                    {renderViewerBox('overlay', '220px')}
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-secondary)' }}>Iso-Contours</span>
                    {renderViewerBox('contour', '220px')}
                  </div>
                </div>
              ) : (
                renderViewerBox(activeTab)
              )}

              {/* Colorbar Legend */}
              <div style={{ width: '100%', maxWidth: '420px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <div
                  style={{
                    height: '8px',
                    borderRadius: '999px',
                    background: 'linear-gradient(90deg, #000080 0%, #0000ff 15%, #00ffff 38%, #ffff00 62%, #ff0000 88%, #800000 100%)',
                    border: '1px solid var(--border)',
                  }}
                />
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-secondary)' }}>
                  <span>0.0 Low (Transparent &lt; 0.15)</span>
                  <span>0.5 Moderate (Amber Contour)</span>
                  <span>1.0 Peak (Cyan &ge; 0.75)</span>
                </div>
              </div>

              {/* View Tabs */}
              <div className="segmented-control" style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', justifyContent: 'center' }}>
                {([
                  ['overlay', 'Overlay'],
                  ['heatmap', 'Raw Heatmap'],
                  ['contour', 'Iso-Contours'],
                  ['compare', '3-Panel Sync'],
                  ['original', 'Original'],
                ] as const).map(([tabKey, tabLabel]) => (
                  <button
                    key={tabKey}
                    type="button"
                    className={`button button-secondary ${activeTab === tabKey ? 'active' : ''}`}
                    onClick={() => setActiveTab(tabKey)}
                  >
                    {tabLabel}
                  </button>
                ))}
              </div>

              {/* Opacity Slider & Layer Toggles */}
              <div style={{ width: '100%', maxWidth: '420px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {(activeTab === 'overlay' || activeTab === 'compare') && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                      <span>Overlay Opacity</span>
                      <span className="mono">{opacity}%</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={opacity}
                      aria-label="Heatmap overlay opacity"
                      onChange={(e) => setOpacity(Number(e.target.value))}
                      style={{ width: '100%' }}
                    />
                  </div>
                )}
                <div style={{ display: 'flex', gap: '16px', justifyContent: 'center', fontSize: '12px' }}>
                  <label className="checkbox-label">
                    <input type="checkbox" checked={showContour} onChange={(e) => setShowContour(e.target.checked)} />
                    <span>Show Iso-Contours</span>
                  </label>
                  <label className="checkbox-label">
                    <input type="checkbox" checked={showMarkers} onChange={(e) => setShowMarkers(e.target.checked)} />
                    <span>Peak &amp; Centroid Markers</span>
                  </label>
                </div>
              </div>
            </div>
          ) : (
            <EmptyState
              icon={<Microscope />}
              title="No Image Selected"
              description="Upload an image in the Image Analysis screen to inspect Grad-CAM saliency."
              action={
                <button type="button" className="button button-primary" onClick={() => onNavigate('image-analysis')}>
                  Upload Lesion Image &rarr;
                </button>
              }
            />
          )}
        </Card>

        {/* Explainability Controls & Quantitative Saliency Report */}
        <Card
          title="XAI Attributions &amp; Saliency Telemetry"
          subtitle="Query gradients for diagnostic hypotheses and inspect quantitative focus metrics"
          icon={<Sliders size={18} />}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {/* Method Switcher */}
            <div className="field-group">
              <label>Attribution Algorithm</label>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  type="button"
                  className={`button button-secondary ${xaiMethod === 'gradcam++' ? 'active' : ''}`}
                  onClick={() => setXaiMethod('gradcam++')}
                  disabled={loading}
                >
                  Grad-CAM++ (Sharper Multi-Focal)
                </button>
                <button
                  type="button"
                  className={`button button-secondary ${xaiMethod === 'gradcam' ? 'active' : ''}`}
                  onClick={() => setXaiMethod('gradcam')}
                  disabled={loading}
                >
                  Standard Grad-CAM
                </button>
              </div>
            </div>

            {/* Target Diagnostic Class Selector */}
            <div className="field-group">
              <label htmlFor="xai-target-class">Target Diagnostic Class for Saliency Probe</label>
              <select
                id="xai-target-class"
                value={targetClass}
                disabled={loading}
                onChange={(e) => setTargetClass(e.target.value)}
                className="select-input"
              >
                <option value="">Auto — Top Predicted Class</option>
                {classes.map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.code.toUpperCase()} — {c.label} ({c.risk.replace('_', ' ')})
                  </option>
                ))}
              </select>
              {prediction?.top_differential && prediction.top_differential.length > 0 && (
                <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '6px' }}>
                  {prediction.top_differential.map((d) => (
                    <button
                      key={d.class_code}
                      type="button"
                      disabled={loading}
                      className={`button button-secondary ${displayedTarget === d.class_code ? 'active' : ''}`}
                      style={{ padding: '4px 8px', fontSize: '11px' }}
                      onClick={() => setTargetClass(d.class_code)}
                    >
                      {d.class_code.toUpperCase()} ({(d.probability * 100).toFixed(1)}%)
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Quantitative Saliency Metrics */}
            {saliencyMetrics && (
              <div className="grid-2">
                <div className="metric-box">
                  <span>Probed vs Predicted Prob</span>
                  <b className="mono">
                    {saliencyMetrics.target_class_probability != null
                      ? `${(saliencyMetrics.target_class_probability * 100).toFixed(1)}%`
                      : '—'}{' '}
                    / {saliencyMetrics.predicted_class?.toUpperCase() || '—'} (
                    {saliencyMetrics.predicted_probability != null
                      ? `${(saliencyMetrics.predicted_probability * 100).toFixed(1)}%`
                      : '—'}
                    )
                  </b>
                </div>
                <div className="metric-box">
                  <span>High-Saliency Area (&ge;50% / &ge;75%)</span>
                  <b className="mono">
                    {saliencyMetrics.high_activation_area_pct ?? '—'}% / {saliencyMetrics.peak_core_area_pct ?? '—'}%
                  </b>
                </div>
                <div className="metric-box">
                  <span>Outer-10% Border Attention</span>
                  <b className="mono" style={{ color: saliencyMetrics.artifact_focus_warning ? 'var(--warning)' : 'var(--teal)' }}>
                    {saliencyMetrics.border_attention_ratio != null
                      ? `${(saliencyMetrics.border_attention_ratio * 100).toFixed(1)}%`
                      : '—'}
                  </b>
                </div>
                <div className="metric-box">
                  <span>Spatial Concentration</span>
                  <b className="mono">
                    {saliencyMetrics.spatial_concentration_score != null
                      ? saliencyMetrics.spatial_concentration_score.toFixed(3)
                      : '—'}
                  </b>
                </div>
              </div>
            )}

            {/* Peak & Weighted Centroid Telemetry */}
            {centroid && (
              <div className="grid-2">
                <div className="metric-box">
                  <span>Peak Activation (Crosshair)</span>
                  <b className="mono">
                    ({centroid.x}, {centroid.y}) px of {imgDimensions ? `${imgDimensions[0]}×${imgDimensions[1]}` : '224×224'}
                  </b>
                </div>
                <div className="metric-box">
                  <span>Top-20% Centroid (Amber Dot)</span>
                  <b className="mono">
                    {weightedCentroid ? `(${weightedCentroid.x}, ${weightedCentroid.y}) px` : '—'}
                  </b>
                </div>
              </div>
            )}

            {/* Technical Grad-CAM Architecture Details */}
            <div style={{ padding: '12px', borderRadius: '8px', backgroundColor: 'var(--surface-muted)', border: '1px solid var(--border)' }}>
              <div style={{ fontSize: '12px', fontWeight: 700, color: 'var(--teal)', marginBottom: '4px' }}>
                Backbone Gradient Hook Details
              </div>
              <ul style={{ fontSize: '12px', color: 'var(--text-secondary)', paddingLeft: '16px', lineHeight: 1.6 }}>
                <li><b>Method:</b> <code className="mono">{explainMethod || 'PyTorch Grad-CAM (scoped hooks)'}</code></li>
                <li><b>Target Layer:</b> <code className="mono">{saliencyMetrics?.target_layer_name || 'model.features[-1]'}</code></li>
                <li><b>Active Model:</b> <span>{modelInfo?.variant || 'Verified checkpoint backbone'}</span></li>
                <li><b>Native Feature Map:</b> <code className="mono">{nativeMapResolution ? `${nativeMapResolution[0]}×${nativeMapResolution[1]} (float32 restored)` : 'Runtime detected'}</code></li>
                {preprocessingMeta && (
                  <li>
                    <b>Geometry Provenance:</b>{' '}
                    <code className="mono">
                      raw={preprocessingMeta.original_width}×{preprocessingMeta.original_height} ({preprocessingMeta.color_mode}, EXIF={preprocessingMeta.exif_orientation}) &rarr; oriented={preprocessingMeta.oriented_size[0]}×{preprocessingMeta.oriented_size[1]}, scale=({preprocessingMeta.resize_scale_x.toFixed(3)}, {preprocessingMeta.resize_scale_y.toFixed(3)}), crop={String(preprocessingMeta.crop)}
                    </code>
                  </li>
                )}
                <li><b>Alignment:</b> Exact post-EXIF aspect ratio ({imgDimensions ? `${imgDimensions[0]}×${imgDimensions[1]}` : 'original'} px, zero cover cropping)</li>
              </ul>
            </div>
          </div>
        </Card>
      </div>

      <Notice>
        GRAD-CAM LIMITATIONS: Saliency maps highlight correlated pixel regions but do not verify biological causation or clinical lesion margins. Use them to audit model focus for artifacts such as dermoscope vignettes, gel bubbles, or surgical markers.
      </Notice>
    </>
  );
}
