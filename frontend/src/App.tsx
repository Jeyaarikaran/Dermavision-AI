import { useEffect, useState } from 'react';
import { api } from './api/client';
import { AppLayout } from './components/Layout';
import { ErrorBoundary } from './components/UI';
import type {
  ModelInfo,
  Prediction,
  ReadinessResponse,
  ScreenId,
  TrainingJob,
  UserProfile,
  NotificationItem
} from './types';
import {
  LoginScreen,
  DashboardScreen,
  DatasetManagerScreen,
  TrainingScreen,
  EvaluationScreen,
  ImageAnalysisScreen,
  ExplainabilityScreen,
  ExperimentsScreen,
  RegistryScreen,
  ReportsScreen,
  SystemMonitoringScreen,
  SettingsScreen,
  NotificationsScreen,
  ProfileScreen,
  BatchAnalysis
} from './screens';

export default function App() {
  const [screen, setScreen] = useState<ScreenId>('dashboard');
  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    return (localStorage.getItem('dv_theme') as 'dark' | 'light') || 'dark';
  });
  const [user, setUser] = useState<UserProfile | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [model, setModel] = useState<ModelInfo | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [activeJob, setActiveJob] = useState<TrainingJob | null>(null);
  const [globalSearchQuery, setGlobalSearchQuery] = useState('');
  const [selectedRunId, setSelectedRunId] = useState<string | undefined>(undefined);

  function navigate(next: ScreenId, options?: { preserveSelectedRun?: boolean }) {
    if ((next === 'model-evaluation' || next === 'evaluation-report') && !options?.preserveSelectedRun) {
      setSelectedRunId(undefined);
    }
    setScreen(next);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function toggleTheme() {
    const nextTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(nextTheme);
    localStorage.setItem('dv_theme', nextTheme);
    document.documentElement.setAttribute('data-theme', nextTheme);
  }

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  function markNotificationRead(id: string) {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, read: true } : n))
    );
  }

  function clearAllNotifications() {
    setNotifications([]);
  }

  async function handleLogout() {
    try {
      await api.logout();
    } catch {
      // Ignore network errors on logout cleanup
    }
    localStorage.removeItem('dv_auth_token');
    setUser(null);
    navigate('dashboard');
  }

  async function refreshStatus() {
    const derivedNotifications: NotificationItem[] = [];

    try {
      await api.health();
      setApiOnline(true);
    } catch {
      setApiOnline(false);
    }

    try {
      const r = await api.readiness();
      setReadiness(r);
      if (r.ready) {
        derivedNotifications.push({
          id: 'ready_ok',
          type: 'success',
          title: 'Inference Readiness Verified',
          message: `Active checkpoint (${String(r.checks?.arch_variant || 'verified')}) and canonical manifests are ready.`,
          timestamp: 'Checked on startup',
          read: false,
          linkScreen: 'model-registry',
        });
      } else {
        derivedNotifications.push({
          id: 'ready_not_ready',
          type: 'warning',
          title: 'Inference Prerequisites Incomplete',
          message: r.reasons?.length ? r.reasons.join(' ') : 'Checkpoint or canonical manifests are not ready.',
          timestamp: 'Checked on startup',
          read: false,
          linkScreen: 'system-monitoring',
        });
      }
    } catch {
      setReadiness(null);
      derivedNotifications.push({
        id: 'ready_fail',
        type: 'warning',
        title: 'Model Readiness Unavailable',
        message: 'Backend readiness probe failed or checkpoint/manifests are incomplete.',
        timestamp: 'Checked on startup',
        read: false,
        linkScreen: 'system-monitoring',
      });
    }

    try {
      const value = await api.modelInfo();
      setModel(value);
    } catch {
      setModel(null);
    }

    const token = localStorage.getItem('dv_auth_token');
    if (token) {
      try {
        const profile = await api.currentUser();
        setUser(profile);
      } catch {
        localStorage.removeItem('dv_auth_token');
        setUser(null);
      }
    }

    setNotifications((prev) => {
      const readIds = new Set(prev.filter((n) => n.read).map((n) => n.id));
      const preservedSession = prev.filter((n) => n.id === 'session_expired');
      return [
        ...preservedSession,
        ...derivedNotifications.map((n) => (readIds.has(n.id) ? { ...n, read: true } : n)),
      ];
    });
  }

  useEffect(() => {
    void refreshStatus();
  }, []);

  useEffect(() => {
    const handler = (event: Event) => {
      const id = (event as CustomEvent<ScreenId>).detail;
      if (id) navigate(id);
    };
    const expiredHandler = () => {
      setUser(null);
      setNotifications((prev) => [
        {
          id: 'session_expired',
          type: 'warning',
          title: 'Session Expired',
          message: 'Your authentication token expired or was invalidated. Sign in again to perform admin actions.',
          timestamp: new Date().toLocaleTimeString(),
          read: false,
          linkScreen: 'login',
        },
        ...prev.filter((n) => n.id !== 'session_expired'),
      ]);
    };
    window.addEventListener('dv-navigate', handler);
    window.addEventListener('dv-session-expired', expiredHandler);
    return () => {
      window.removeEventListener('dv-navigate', handler);
      window.removeEventListener('dv-session-expired', expiredHandler);
    };
  }, []);

  if (screen === 'login') {
    return (
      <LoginScreen
        onLoginSuccess={(u) => {
          setUser(u);
          navigate('dashboard');
        }}
        onCancel={() => navigate('dashboard')}
      />
    );
  }

  const content = (() => {
    switch (screen) {
      case 'dashboard':
      case 'overview':
        return (
          <DashboardScreen
            apiOnline={apiOnline}
            modelInfo={model}
            readiness={readiness}
            onNavigate={navigate}
            onRefreshStatus={() => void refreshStatus()}
            activeJob={activeJob}
          />
        );

      case 'dataset-manager':
      case 'dataset-training':
      case 'dataset-validation':
        return (
          <DatasetManagerScreen
            onNavigate={navigate}
            initialSearchQuery={globalSearchQuery}
            user={user}
          />
        );

      case 'model-training':
      case 'training-monitor':
        return (
          <TrainingScreen
            activeJob={activeJob}
            onJobUpdate={setActiveJob}
            onNavigate={navigate}
          />
        );

      case 'model-evaluation':
      case 'evaluation-report':
        return (
          <EvaluationScreen
            onNavigate={navigate}
            selectedRunId={selectedRunId}
            onClearSelectedRun={() => setSelectedRunId(undefined)}
          />
        );

      case 'image-analysis':
      case 'single-image':
      case 'prediction-output':
        return (
          <ImageAnalysisScreen
            file={file}
            onFile={setFile}
            prediction={prediction}
            onPrediction={setPrediction}
            modelInfo={model}
            onNavigate={navigate}
          />
        );

      case 'explainability':
        return (
          <ExplainabilityScreen
            file={file}
            prediction={prediction}
            modelInfo={model}
            onNavigate={navigate}
          />
        );

      case 'experiments':
        return (
          <ExperimentsScreen
            onNavigate={navigate}
            onEvaluateRun={(runId) => {
              setSelectedRunId(runId);
              navigate('model-evaluation', { preserveSelectedRun: true });
            }}
          />
        );

      case 'model-registry':
      case 'model-information':
        return <RegistryScreen onNavigate={navigate} />;

      case 'reports':
        return <ReportsScreen onNavigate={navigate} selectedRunId={selectedRunId} />;

      case 'system-monitoring':
        return <SystemMonitoringScreen onNavigate={navigate} />;

      case 'settings':
        return (
          <SettingsScreen
            theme={theme}
            onToggleTheme={toggleTheme}
            onNavigate={navigate}
          />
        );

      case 'notifications':
        return (
          <NotificationsScreen
            notifications={notifications}
            onMarkRead={markNotificationRead}
            onClearAll={clearAllNotifications}
            onNavigate={navigate}
          />
        );

      case 'profile':
        return (
          <ProfileScreen
            user={user}
            onLogout={handleLogout}
            onNavigate={navigate}
          />
        );

      case 'batch-analysis':
        return <BatchAnalysis onNavigate={navigate} />;

      default:
        return (
          <DashboardScreen
            apiOnline={apiOnline}
            modelInfo={model}
            readiness={readiness}
            onNavigate={navigate}
            onRefreshStatus={() => void refreshStatus()}
            activeJob={activeJob}
          />
        );
    }
  })();

  return (
    <AppLayout
      active={screen}
      onNavigate={navigate}
      onGlobalSearch={(q) => setGlobalSearchQuery(q)}
      apiOnline={apiOnline}
      theme={theme}
      onToggleTheme={toggleTheme}
      user={user}
      notifications={notifications}
    >
      <ErrorBoundary key={screen} onReset={() => navigate('dashboard')}>
        {content}
      </ErrorBoundary>
    </AppLayout>
  );
}
