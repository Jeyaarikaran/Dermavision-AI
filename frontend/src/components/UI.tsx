import { Component } from 'react';
import type { ReactNode, CSSProperties, ErrorInfo } from 'react';
import { AlertCircle, CheckCircle2, CircleHelp, FlaskConical, LoaderCircle } from 'lucide-react';

export function PageHeading({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description?: string; action?: ReactNode }) {
  return <div className="page-heading"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{description && <p>{description}</p>}</div>{action && <div className="heading-action">{action}</div>}</div>;
}

export function Card({ title, subtitle, icon, action, children, className = '', style }: { title?: string; subtitle?: string; icon?: ReactNode; action?: ReactNode; children?: ReactNode; className?: string; style?: CSSProperties }) {
  return <section className={`card ${className}`} style={style}><div className="card-content">{(title || icon || action) && <div className="card-heading">{icon && <span className="icon-tile">{icon}</span>}<div className="card-title-wrap">{title && <h2>{title}</h2>}{subtitle && <p>{subtitle}</p>}</div>{action && <div className="card-action">{action}</div>}</div>}{children}</div></section>;
}

export function EmptyState({ icon, title, description, action }: { icon?: ReactNode; title: string; description: string; action?: ReactNode }) {
  return <div className="empty-state">{icon && <div className="empty-icon">{icon}</div>}<h3>{title}</h3><p>{description}</p>{action && <div className="empty-action">{action}</div>}</div>;
}

export function StatusPill({ status, tone = 'neutral' }: { status: string; tone?: 'neutral' | 'good' | 'warning' | 'danger' }) {
  const Icon = tone === 'good' ? CheckCircle2 : (tone === 'warning' || tone === 'danger') ? AlertCircle : CircleHelp;
  return <span className={`status-pill tone-${tone}`}><Icon size={14}/>{status}</span>;
}

export function Notice({ children, tone = 'info' }: { children: ReactNode; tone?: 'info' | 'warning' | 'error' }) {
  const Icon = tone === 'error' ? AlertCircle : tone === 'warning' ? AlertCircle : CircleHelp;
  return <div className={`notice notice-${tone}`} role={tone === 'error' ? 'alert' : 'status'}><Icon size={17} style={{ flexShrink: 0, marginTop: '1px' }}/><span>{children}</span></div>;
}

export function ResearchNotice() {
  return <div className="research-notice"><FlaskConical size={15}/> Research and educational use only · Not for diagnosis</div>;
}

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return <div className="loading" role="status" aria-live="polite"><LoaderCircle className="spin" size={18}/>{label}</div>;
}

export function MetricValue({ value, unit }: { value: number | string | null | undefined; unit?: string }) {
  if (value === null || value === undefined || value === '') return <span className="metric-unavailable">—</span>;
  return <span className="metric-value">{value}{unit && <small>{unit}</small>}</span>;
}

interface ErrorBoundaryProps {
  children: ReactNode;
  onReset?: () => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      errorMessage: error.message || 'An unexpected rendering error occurred.',
    };
  }

  componentDidCatch(_error: Error, _info: ErrorInfo): void {
    // Error captured in state for structured UI recovery
  }

  render() {
    if (this.state.hasError) {
      return (
        <Card
          title="Screen Rendering Error"
          subtitle="An unexpected UI exception was caught before affecting the rest of the workspace"
          icon={<AlertCircle size={18} />}
        >
          <Notice tone="error">{this.state.errorMessage}</Notice>
          <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
            <button
              type="button"
              className="button button-primary"
              onClick={() => {
                this.setState({ hasError: false, errorMessage: '' });
                this.props.onReset?.();
              }}
            >
              Return to Dashboard
            </button>
          </div>
        </Card>
      );
    }
    return this.props.children;
  }
}
