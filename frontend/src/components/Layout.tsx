import { useState } from 'react';
import {
  LayoutDashboard,
  Database,
  Network,
  BarChart3,
  FileSearch,
  Microscope,
  FlaskConical,
  Layers,
  FileText,
  Activity,
  Settings,
  Bell,
  Sun,
  Moon,
  Search,
  Menu,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  LoaderCircle
} from 'lucide-react';
import type { ReactNode } from 'react';
import type { ScreenId, UserProfile, NotificationItem } from '../types';

interface NavItem {
  id: ScreenId;
  label: string;
  icon: typeof LayoutDashboard;
  section: 'Workspace' | 'Research' | 'Operations';
  badge?: string;
}

const navItems: NavItem[] = [
  // Workspace
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, section: 'Workspace' },
  { id: 'image-analysis', label: 'Image Analysis', icon: FileSearch, section: 'Workspace', badge: 'Real AI' },
  { id: 'batch-analysis', label: 'Batch Analysis', icon: Layers, section: 'Workspace' },
  { id: 'explainability', label: 'Explainability (Grad-CAM)', icon: Microscope, section: 'Workspace' },
  
  // Research Pipeline
  { id: 'dataset-manager', label: 'Dataset Manager', icon: Database, section: 'Research' },
  { id: 'model-training', label: 'Model Training', icon: Network, section: 'Research' },
  { id: 'model-evaluation', label: 'Model Evaluation', icon: BarChart3, section: 'Research' },
  { id: 'experiments', label: 'Experiments', icon: FlaskConical, section: 'Research' },
  { id: 'model-registry', label: 'Model Registry', icon: Layers, section: 'Research' },
  
  // Operations
  { id: 'reports', label: 'Research Reports', icon: FileText, section: 'Operations' },
  { id: 'system-monitoring', label: 'System Telemetry', icon: Activity, section: 'Operations' },
  { id: 'settings', label: 'Settings', icon: Settings, section: 'Operations' },
];

export function AppLayout({
  active,
  onNavigate,
  onGlobalSearch,
  apiOnline,
  theme,
  onToggleTheme,
  user,
  notifications,
  children
}: {
  active: ScreenId;
  onNavigate: (id: ScreenId) => void;
  onGlobalSearch?: (query: string) => void;
  apiOnline: boolean | null;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
  user: UserProfile | null;
  notifications: NotificationItem[];
  children: ReactNode;
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');

  const unreadCount = notifications.filter(n => !n.read).length;
  const sections: ('Workspace' | 'Research' | 'Operations')[] = ['Workspace', 'Research', 'Operations'];

  // Map legacy route ids to modern nav item
  const activeNormalized = (() => {
    if (active === 'overview') return 'dashboard';
    if (active === 'single-image' || active === 'prediction-output') return 'image-analysis';
    if (active === 'dataset-training' || active === 'dataset-validation') return 'dataset-manager';
    if (active === 'training-monitor') return 'model-training';
    if (active === 'evaluation-report') return 'model-evaluation';
    if (active === 'model-information') return 'model-registry';
    return active;
  })();

  const currentNavLabel = (() => {
    if (activeNormalized === 'notifications') return 'Notification Center';
    if (activeNormalized === 'profile') return 'Researcher Profile';
    if (activeNormalized === 'login') return 'Sign In';
    return navItems.find(n => n.id === activeNormalized)?.label || navItems[0].label;
  })();

  return (
    <div className="app-shell" data-theme={theme}>
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          role="presentation"
          style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.6)', zIndex: 45 }}
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Left Sidebar */}
      <aside className={`dv-sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}>
        <div className="sidebar-header">
          <div className="brand-wrap">
            <div className="brand-icon">
              <Microscope size={20} />
            </div>
            {!collapsed && (
              <div className="brand-text">
                DermaVision <span>AI</span>
              </div>
            )}
          </div>
          <button
            type="button"
            className="sidebar-toggle-btn"
            onClick={() => setCollapsed(!collapsed)}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
        </div>

        <nav className="sidebar-nav">
          {sections.map(section => {
            const sectionItems = navItems.filter(item => item.section === section);
            return (
              <div key={section} style={{ marginBottom: 16 }}>
                {!collapsed && <div className="nav-section-title">{section}</div>}
                {sectionItems.map(item => {
                  const Icon = item.icon;
                  const isActive = activeNormalized === item.id;
                  return (
                    <button
                      type="button"
                      key={item.id}
                      className={`nav-link ${isActive ? 'active' : ''}`}
                      onClick={() => {
                        onNavigate(item.id);
                        setMobileOpen(false);
                      }}
                      title={collapsed ? item.label : undefined}
                    >
                      <Icon size={18} />
                      {!collapsed && <span>{item.label}</span>}
                      {!collapsed && item.badge && <span className="nav-badge">{item.badge}</span>}
                    </button>
                  );
                })}
              </div>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          {collapsed ? (
            <div style={{ display: 'flex', justifyContent: 'center' }} title="Research Tier v0.17 · Zero-Leakage Protocol">
              <ShieldCheck size={16} color="var(--teal)" />
            </div>
          ) : (
            <>
              <div className="version-pill">
                <span>Research Tier v0.17</span>
                <span style={{ color: 'var(--teal)', fontWeight: 700 }}>PyTorch</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 10, color: '#94A3B8' }}>
                <ShieldCheck size={12} color="var(--teal)" /> Zero-Leakage Protocol
              </div>
            </>
          )}
        </div>
      </aside>

      {/* Main Wrapper */}
      <div className={`main-wrapper ${collapsed ? 'expanded' : ''}`}>
        {/* Top Navbar */}
        <header className="dv-topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="sidebar-toggle-btn mobile-menu-btn"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              aria-expanded={mobileOpen}
            >
              <Menu size={20} />
            </button>
            <div className="breadcrumbs">
              <span>DermaVision</span>
              <span>/</span>
              <b>{currentNavLabel}</b>
            </div>
          </div>

          <div className="global-search">
            <Search size={15} />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              aria-label="Search images, lesions, or experiments"
              placeholder="Search images (ISIC_...), lesions, experiments..."
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  onGlobalSearch?.(searchTerm.trim());
                  onNavigate('dataset-manager');
                }
              }}
            />
          </div>

          <div className="topbar-right">
            {/* API Health Pill */}
            <div
              className={`badge ${
                apiOnline === null ? 'badge-info' : apiOnline ? 'badge-success' : 'badge-danger'
              }`}
            >
              {apiOnline === null ? (
                <LoaderCircle size={13} className="spin" />
              ) : apiOnline ? (
                <CheckCircle2 size={13} />
              ) : (
                <AlertCircle size={13} />
              )}
              <span>{apiOnline === null ? 'Checking API...' : apiOnline ? 'Backend Online' : 'Backend Offline'}</span>
            </div>

            {/* Theme Toggle Button */}
            <button
              type="button"
              className="notify-btn"
              onClick={onToggleTheme}
              title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} mode`}
              aria-label={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} mode`}
            >
              {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
            </button>

            {/* Notifications Button */}
            <button
              type="button"
              className="notify-btn"
              onClick={() => onNavigate('notifications')}
              title="Notification Center"
              aria-label="Open Notification Center"
            >
              <Bell size={17} />
              {unreadCount > 0 && <span className="notify-dot" />}
            </button>

            {/* User Profile Badge */}
            {user ? (
              <button
                type="button"
                className="user-profile-badge"
                onClick={() => onNavigate('profile')}
                title="Researcher Profile & Access"
                aria-label="Open Researcher Profile & Access"
              >
                <div className="user-avatar">{user.avatar_initials}</div>
                <div className="user-meta">
                  <b>{user.name}</b>
                  <span>{user.role}</span>
                </div>
              </button>
            ) : (
              <button
                type="button"
                className="button button-secondary"
                onClick={() => onNavigate('login')}
                style={{ fontSize: '12px', padding: '6px 12px' }}
              >
                Sign In (Read-Only)
              </button>
            )}
          </div>
        </header>

        {/* Content Canvas */}
        <main className="content-canvas">
          {children}
        </main>
      </div>
    </div>
  );
}
