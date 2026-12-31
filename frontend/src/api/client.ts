import type {
  DatasetStatus,
  Experiment,
  ModelInfo,
  Prediction,
  ExplanationResponse,
  TrainingJob,
  TrainingHistoryResponse,
  ReadinessResponse,
  EvaluationData,
  SystemTelemetry,
  RegisteredModel,
  DatasetExplorerResponse,
  UserProfile
} from '../types';

const envBase = import.meta.env.VITE_API_BASE_URL;
const defaultBaseUrl = (envBase !== undefined ? envBase : '').replace(/\/$/, '');

function getApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('dv_setting_api_url')?.trim();
    if (custom && /^https?:\/\//i.test(custom)) {
      // Only override proxy when user explicitly configured a non-default origin
      if (custom.replace(/\/$/, '') !== 'http://127.0.0.1:8000' || defaultBaseUrl !== '') {
        return custom.replace(/\/$/, '');
      }
    }
  }
  return defaultBaseUrl;
}

function formatErrorDetail(detail: unknown): string | null {
  if (typeof detail === 'string' && detail.trim()) {
    return detail.trim();
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const parts = detail
      .map((item) => {
        if (typeof item === 'string') return item;
        if (item && typeof item === 'object') {
          const obj = item as { loc?: unknown[]; msg?: unknown };
          const msg = typeof obj.msg === 'string' ? obj.msg : JSON.stringify(item);
          if (Array.isArray(obj.loc) && obj.loc.length > 0) {
            return `${obj.loc.join('.')}: ${msg}`;
          }
          return msg;
        }
        return String(item);
      })
      .filter(Boolean);
    return parts.length > 0 ? parts.join('; ') : null;
  }
  return null;
}

async function request<T>(path: string, init?: RequestInit & { timeoutMs?: number }): Promise<T> {
  const controller = new AbortController();
  const timeoutMs = init?.timeoutMs ?? 10000;
  let timedOut = false;
  const timeoutId = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const externalSignal = init?.signal;
  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  const headers = new Headers(init?.headers || {});
  const token = typeof window !== 'undefined' ? localStorage.getItem('dv_auth_token') : null;
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const activeBase = getApiBaseUrl();
  try {
    const response = await fetch(`${activeBase}${path}`, {
      ...init,
      headers,
      signal: controller.signal,
    });
    if (!response.ok) {
      if (response.status === 401 && typeof window !== 'undefined' && token && !path.includes('/auth/login')) {
        localStorage.removeItem('dv_auth_token');
        window.dispatchEvent(new CustomEvent('dv-session-expired'));
      }
      const body = await response.json().catch(() => null) as { detail?: unknown; message?: string } | null;
      const detailMsg = formatErrorDetail(body?.detail);
      throw new Error(detailMsg || body?.message || `Request failed (${response.status})`);
    }
    return response.json() as Promise<T>;
  } catch (err: unknown) {
    if (err instanceof Error && err.name === 'AbortError') {
      if (timedOut) {
        throw new Error(`Request timed out after ${Math.round(timeoutMs / 1000)}s. Please ensure the backend is running at http://127.0.0.1:8000.`);
      }
      throw err;
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort);
    }
  }
}

export const api = {
  get baseUrl() {
    return getApiBaseUrl();
  },
  health: () => request<{ status: string; service?: string; version?: string }>('/api/v1/health'),
  readiness: async (): Promise<ReadinessResponse> => {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(`${getApiBaseUrl()}/api/v1/ready`, { signal: controller.signal });
      const body = await response.json().catch(() => null) as ReadinessResponse | null;
      if (body && typeof body.ready === 'boolean') {
        return body;
      }
      throw new Error(`Readiness probe failed (${response.status})`);
    } finally {
      clearTimeout(timeoutId);
    }
  },
  modelInfo: () => request<ModelInfo>('/api/v1/model-info'),
  predict: (file: File, signal?: AbortSignal) => {
    const form = new FormData();
    form.append('file', file);
    return request<Prediction>('/api/v1/predict', {
      method: 'POST',
      body: form,
      timeoutMs: 30000,
      signal,
      headers: {
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Pragma': 'no-cache'
      }
    });
  },
  predictBatch: (files: File[]) => {
    const form = new FormData();
    files.forEach((file) => form.append('files', file));
    return request<{ results: Array<{ filename: string; prediction?: Prediction; error?: string }>; total_processed: number; successful: number; failed: number }>(
      '/api/v1/batch-predict', { method: 'POST', body: form, timeoutMs: 60000 },
    );
  },
  explain: (file: File, classCode?: string, method: 'gradcam' | 'gradcam++' = 'gradcam', signal?: AbortSignal) => {
    const form = new FormData();
    form.append('file', file);
    if (classCode) form.append('target_class', classCode);
    form.append('method', method);
    return request<ExplanationResponse>('/api/v1/explain', {
      method: 'POST',
      body: form,
      timeoutMs: 45000,
      signal,
    });
  },
  experiments: () => request<{ available?: boolean; message?: string; experiments: Experiment[] }>('/api/v1/experiments'),
  trainingHistory: () => request<TrainingHistoryResponse>('/api/v1/training/history'),
  datasetIntegrity: () => request<DatasetStatus>('/api/v1/datasets/integrity'),
  datasetStatus: () => request<DatasetStatus>('/api/v1/admin/dataset/status'),
  validateDataset: () => request<DatasetStatus>('/api/v1/admin/dataset/validate', { method: 'POST' }),
  startTraining: (config: Record<string, unknown>) => request<TrainingJob>('/api/v1/admin/training/jobs', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(config),
  }),
  trainingJob: (jobId: string) => request<TrainingJob>(`/api/v1/admin/training/jobs/${encodeURIComponent(jobId)}`),
  evaluation: (runId?: string) => request<EvaluationData>(
    `/api/v1/evaluation${runId ? `?run_id=${encodeURIComponent(runId)}` : ''}`,
  ),
  systemMonitoring: () => request<SystemTelemetry>('/api/v1/system/monitoring', { timeoutMs: 30000 }),
  registeredModels: () => request<{ available?: boolean; direct_activation_enabled?: boolean; message?: string; models: RegisteredModel[] }>('/api/v1/models/registry', { timeoutMs: 30000 }),
  activateModel: (filename: string) => request<{ status: string; message: string; active_model: string }>(
    '/api/v1/models/registry/activate',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename })
    }
  ),
  datasetExplorer: (params?: { page?: number; page_size?: number; split?: string; dx?: string; search?: string }, signal?: AbortSignal) => {
    const query = new URLSearchParams();
    if (params?.page) query.append('page', String(params.page));
    if (params?.page_size) query.append('page_size', String(params.page_size));
    if (params?.split) query.append('split', params.split);
    if (params?.dx) query.append('dx', params.dx);
    if (params?.search) query.append('search', params.search);
    const qs = query.toString();
    return request<DatasetExplorerResponse>(`/api/v1/dataset/explorer${qs ? `?${qs}` : ''}`, { signal });
  },
  datasetImageUrl: (imageId: string) => `${getApiBaseUrl()}/api/v1/dataset/image/${encodeURIComponent(imageId)}`,
  authStatus: () => request<{ auth_configured: boolean; read_only_routes_available: boolean; provisioning_hint: string }>('/api/v1/auth/status'),
  login: (credentials: { email: string; password: string }) => request<{ access_token: string; token_type: string; expires_in?: number; user: UserProfile }>(
    '/api/v1/auth/login',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credentials)
    }
  ),
  logout: () => request<{ status: string; token_revoked: boolean }>('/api/v1/auth/logout', { method: 'POST' }),
  currentUser: () => request<UserProfile>('/api/v1/auth/me'),
};

export function explainError(error: unknown) {
  return error instanceof Error ? error.message : 'The service could not complete this request.';
}
