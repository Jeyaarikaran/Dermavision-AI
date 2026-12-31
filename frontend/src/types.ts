export type ScreenId =
  | 'dashboard'
  | 'dataset-manager'
  | 'model-training'
  | 'model-evaluation'
  | 'image-analysis'
  | 'explainability'
  | 'experiments'
  | 'model-registry'
  | 'reports'
  | 'system-monitoring'
  | 'settings'
  | 'notifications'
  | 'profile'
  | 'login'
  // Backward compatibility aliases
  | 'overview'
  | 'single-image'
  | 'prediction-output'
  | 'batch-analysis'
  | 'dataset-training'
  | 'dataset-validation'
  | 'training-monitor'
  | 'evaluation-report'
  | 'model-information';

export type DermoscopicFeatures = {
  asymmetry_index: number;
  border_irregularity: number;
  color_entropy: number;
  vascular_signal: number;
  blue_veil_score: number;
  darkness: number;
  lesion_area_ratio: number;
};

export type ImageQualityMetrics = {
  width: number;
  height: number;
  aspect_ratio: number;
  sharpness_score: number;
  contrast_score: number;
  quality_status?: string;
  quality_verdict: string;
};

export type PreprocessingProvenance = {
  original_width: number;
  original_height: number;
  color_mode: string;
  exif_orientation: number;
  exif_orientation_raw?: number | null;
  exif_transposed?: boolean;
  oriented_size: [number, number];
  oriented_width?: number;
  oriented_height?: number;
  resize_scale_x: number;
  resize_scale_y: number;
  crop: string | number[];
  model_input_size?: [number, number];
  native_map_resolution?: [number, number] | null;
};

export type ReliabilityStatus =
  | 'ANALYSIS_FAILED'
  | 'INSUFFICIENT_IMAGE_QUALITY'
  | 'UNSUPPORTED_IMAGE'
  | 'OUT_OF_DISTRIBUTION'
  | 'LOW_CONFIDENCE'
  | 'PREDICTION_AVAILABLE';

export type ImageDomain = 'DERMOSCOPIC' | 'CLINICAL' | 'UNSUPPORTED' | 'UNKNOWN';

export type DifferentialDiagnosis = {
  class_code: string;
  display_label: string;
  probability: number;
};

export type Prediction = {
  request_id?: string;
  predicted_code: string;
  display_label: string;
  probabilities: Record<string, number>;
  model_version: string;
  inference_ms: number;
  risk_level?: 'LOW' | 'MODERATE' | 'HIGH_SUSPICION';
  top_differential?: DifferentialDiagnosis[];
  features?: DermoscopicFeatures;
  quality?: ImageQualityMetrics;
  uncertainty?: {
    flagged: boolean;
    method: string;
    entropy_score?: number;
    margin_score?: number;
    message?: string;
  };
  image_sha256?: string;
  image_dimensions?: [number, number];
  checkpoint_sha256?: string;
  raw_logits?: Record<string, number>;
  preprocessing_version?: string;
  preprocessing?: PreprocessingProvenance;
  predicted_class?: string;
  confidence?: number;
  model_variant?: string;
  domain_suitability_status?: string;
  reliability_status?: ReliabilityStatus;
  abstained?: boolean;
  abstention_reasons?: string[];
  image_domain?: ImageDomain;
  calibration_status?: string;
  calibration_temperature?: number;
  ood_energy_score?: number | null;
  ood_thresholds_source?: string | null;
  disclaimer?: string;
};

export type SaliencyMetrics = {
  attribution_status?: string;
  target_layer_name?: string;
  method_code?: string;
  predicted_class?: string;
  predicted_probability?: number;
  target_class?: string;
  target_class_probability?: number;
  is_counterfactual?: boolean;
  high_activation_area_pct?: number;
  peak_core_area_pct?: number;
  border_attention_ratio?: number | null;
  artifact_focus_warning?: boolean;
  spatial_concentration_score?: number | null;
};

export type ExplanationResponse = {
  target_class: string;
  target_label?: string;
  predicted_class?: string;
  predicted_probability?: number;
  target_class_probability?: number;
  original_image_base64?: string;
  heatmap_url?: string;
  heatmap_base64?: string;
  alpha_heatmap_base64?: string;
  raw_heatmap_base64?: string;
  contour_base64?: string;
  method?: string;
  attribution_status?: string;
  lesion_center?: { x: number; y: number } | null;
  lesion_center_norm?: { x: number; y: number } | null;
  weighted_centroid?: { x: number; y: number } | null;
  weighted_centroid_norm?: { x: number; y: number } | null;
  image_dimensions?: [number, number];
  native_map_resolution?: [number, number] | null;
  preprocessing?: PreprocessingProvenance;
  saliency_metrics?: SaliencyMetrics;
  message?: string;
};

export type ModelInfo = {
  available: boolean;
  name?: string;
  variant?: string;
  training_regime?: string;
  epoch?: number;
  temperature?: number;
  checkpoint_temperature?: number;
  calibration_status?: string;
  calibration_source?: string | null;
  version?: string;
  checkpoint_sha256_prefix?: string | null;
  class_codes?: string[];
  preprocessing?: Record<string, unknown>;
  metrics_summary?: Record<string, number | string>;
  message?: string;
  disclaimer?: string;
};

export type Experiment = {
  run_id: string;
  model_variant: string;
  training_regime?: string;
  dataset: string;
  split_id: string;
  status: string;
  is_champion?: boolean;
  created_at: string;
  metrics?: Record<string, number | null>;
};

export type DatasetStatus = {
  configured: boolean;
  available?: boolean;
  dataset_version?: string;
  validation_status?: string;
  total_images?: number;
  missing_files?: number;
  corrupt_files?: number;
  duplicates?: number;
  class_counts?: Record<string, number>;
  manifest_id?: string;
  split_counts?: { train?: number; validation?: number; test?: number };
  lesion_leakage_checked?: boolean;
  lesion_overlap_count?: number | null;
  synthetic_singleton_count?: number | null;
  quarantined_records_count?: number;
  quarantine_overlap_checked?: boolean;
  clean_candidate_available?: boolean;
  clean_candidate?: {
    exists?: boolean;
    version?: string | null;
    dataset_version?: string | null;
    status?: string | null;
    approval_status?: string | null;
    approved_for_training?: boolean;
    total_records?: number | null;
    retained_total_records?: number | null;
    excluded_total_records?: number | null;
    split_counts?: Record<string, number>;
    within_split_exact_duplicate_groups_removed?: number;
    cross_split_exact_duplicate_groups?: number | null;
    lesion_overlap_count?: number | null;
    dependent_training_allowed?: boolean;
    integrity_gate_passed?: boolean;
    audit_status?: string;
    audit_error?: string;
    error?: string;
  };
  governance?: {
    audit_available?: boolean;
    audit_status?: string;
    stale?: boolean;
    audit_version?: string | null;
    algorithm_version?: string | null;
    timestamp?: string | null;
    duplicate_verification_policy_applied?: boolean;
    integrity_gate_passed?: boolean | null;
    dependent_training_allowed?: boolean;
    exact_within_split_duplicate_groups?: number | null;
    exact_cross_split_duplicate_groups?: number | null;
    perceptual_candidate_pairs?: number | null;
    perceptual_verified_match_pairs?: number | null;
    perceptual_unprocessed_candidate_pairs?: number | null;
    perceptual_false_positive_pairs?: number | null;
    cross_split_verified_perceptual_match_groups?: number | null;
    unresolved_candidate_pairs?: number | null;
    cross_split_unresolved_candidate_pairs?: number | null;
    quarantine_overlap_count?: number | null;
    unresolved_quarantine_overlaps?: number | null;
    prohibited_quarantine_overlaps?: number | null;
    blocked_reasons?: string[];
    error?: string;
  };
  manifest_sha256?: string | null;
  audit_timestamp?: string | null;
  validated_at?: string | null;
  error?: string;
};

export type TrainingRunRecord = {
  run_id: string;
  source?: string;
  is_champion_run?: boolean;
  status: string;
  training_regime?: string;
  variant?: string;
  epochs_completed?: number;
  best_val_macro_f1?: number | null;
  best_epoch?: number | null;
  total_time_seconds?: number | null;
  train_samples?: number | null;
  val_samples?: number | null;
  train_class_counts?: Record<string, number>;
  history?: {
    train_loss?: number[];
    train_acc?: number[];
    val_loss?: number[];
    val_overall_acc?: number[];
    val_balanced_acc?: number[];
    val_macro_f1?: number[];
  };
};

export type TrainingHistoryResponse = {
  available: boolean;
  live_training_supported: boolean;
  message: string;
  cli_command?: string;
  latest_run: TrainingRunRecord | null;
  runs: TrainingRunRecord[];
};

export type ReadinessResponse = {
  ready: boolean;
  status: string;
  model_loaded: boolean;
  checks: Record<string, unknown>;
  reasons: string[];
};

export type TrainingJob = {
  job_id: string;
  available?: boolean;
  live_training_supported?: boolean;
  status: 'queued' | 'preparing' | 'running' | 'completed' | 'failed' | 'cancelled';
  training_regime?: string;
  variant?: string;
  epoch?: number;
  epochs_completed?: number;
  total_epochs?: number;
  best_val_macro_f1?: number | null;
  best_epoch?: number | null;
  elapsed_seconds?: number;
  total_time_seconds?: number | null;
  train_samples?: number | null;
  val_samples?: number | null;
  checkpoint_exists?: boolean;
  device?: string;
  message?: string;
  model_variant?: string;
  train_loss?: number;
  val_loss?: number;
  val_macro_f1?: number;
  logs?: string[];
};

export type PerClassMetric = {
  precision: number;
  recall: number;
  f1: number;
  support: number;
};

export type EvaluationData = {
  available?: boolean;
  status?: string;
  message?: string;
  run_id?: string;
  model_variant?: string;
  training_regime?: string;
  dataset?: string;
  split_id?: string;
  test_samples?: number | null;
  computed_at?: string;
  metrics?: Record<string, number | null> | null;
  per_class_metrics?: Record<string, PerClassMetric> | null;
  confusion_matrix?: {
    classes: string[];
    matrix: number[][];
  } | null;
  roc_auc_method?: string;
  hardware?: string;
  training_epochs?: number;
  best_epoch?: number | null;
  calibration_temperature?: number | null;
  disclaimer?: string;
};

export type SystemTelemetry = {
  status: string;
  gpu: {
    cuda_available: boolean;
    device_count: number;
    device_name: string;
    vram_total_mb: number;
    vram_used_mb: number;
    vram_free_mb: number;
    pytorch_version: string;
    error?: string;
  };
  host: {
    os: string;
    os_release: string;
    python_version: string;
    cpu_count: number;
    disk_total_gb: number;
    disk_free_gb: number;
    dataset_storage_mb: number | null;
    artifacts_storage_mb: number | null;
  };
  active_checkpoint: {
    exists: boolean;
    size_mb: number;
    modified_at?: number | null;
  };
};

export type RegisteredModel = {
  model_id: string;
  filename: string;
  architecture: string;
  variant: string;
  training_regime?: string;
  version: string;
  epoch: number | null;
  val_macro_f1: number | null;
  size_mb: number;
  num_classes: number;
  created_at: string;
  is_active: boolean;
  valid?: boolean;
  status?: string;
  error?: string;
  sha256_prefix?: string | null;
  path: string;
};

export type DatasetRecord = {
  image_id: string;
  lesion_id: string;
  dx: string;
  dx_type: string;
  age: number | null;
  sex: string;
  localization: string;
  split: string;
  has_image_file: boolean;
};

export type DatasetExplorerResponse = {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  records: DatasetRecord[];
};

export type UserProfile = {
  user_id: string;
  name: string;
  email: string;
  role: string;
  institution: string;
  avatar_initials: string;
  active_sessions: number;
  last_login: string;
  permissions: string[];
};

export type NotificationItem = {
  id: string;
  type: 'info' | 'success' | 'warning' | 'error';
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
  linkScreen?: ScreenId;
};

export const classes = [
  { code: 'akiec', label: 'Actinic keratoses', risk: 'MODERATE' },
  { code: 'bcc', label: 'Basal cell carcinoma', risk: 'HIGH_SUSPICION' },
  { code: 'bkl', label: 'Benign keratosis-like lesions', risk: 'LOW' },
  { code: 'df', label: 'Dermatofibroma', risk: 'LOW' },
  { code: 'mel', label: 'Melanoma', risk: 'HIGH_SUSPICION' },
  { code: 'nv', label: 'Melanocytic nevus', risk: 'LOW' },
  { code: 'vasc', label: 'Vascular lesions', risk: 'LOW' },
] as const;
