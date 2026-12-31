import {
  User,
  Shield,
  LogOut,
  Building,
  CheckCircle2,
  Lock
} from 'lucide-react';
import type { UserProfile, ScreenId } from '../types';
import { Card, EmptyState, PageHeading } from '../components/UI';

export function ProfileScreen({
  user,
  onLogout,
  onNavigate,
}: {
  user: UserProfile | null;
  onLogout: () => void;
  onNavigate: (screen: ScreenId) => void;
}) {
  if (!user) {
    return (
      <>
        <PageHeading
          eyebrow="Identity & Governance"
          title="Researcher Profile & Access Controls"
          description="You are currently browsing in unauthenticated read-only mode."
        />
        <Card title="Authentication Required" icon={<Lock size={18} />}>
          <EmptyState
            icon={<Lock />}
            title="Not Signed In"
            description="Sign in with a locally provisioned account (scripts/create_user.py) to view researcher credentials and execute admin actions."
            action={
              <button type="button" className="button button-primary" onClick={() => onNavigate('login')}>
                Sign In
              </button>
            }
          />
        </Card>
      </>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="Identity & Governance"
        title="Researcher Profile & Access Controls"
        description="Review assigned account identity, role, and active authorization scopes."
        action={
          <button type="button" className="button button-danger" onClick={onLogout}>
            <LogOut size={14} /> Sign Out
          </button>
        }
      />

      <div className="grid-2" style={{ marginBottom: '24px' }}>
        <Card title="Account Credentials" icon={<User size={18} />}>
          <div style={{ display: 'flex', gap: '16px', alignItems: 'center', marginBottom: '16px' }}>
            <div
              style={{
                width: '64px',
                height: '64px',
                borderRadius: '50%',
                backgroundColor: 'var(--primary-blue)',
                color: '#ffffff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '22px',
                fontWeight: 700,
                boxShadow: '0 0 0 4px var(--teal-soft)',
              }}
            >
              {user.avatar_initials}
            </div>
            <div>
              <h2 style={{ fontSize: '18px', color: 'var(--text-primary)' }}>{user.name}</h2>
              <p style={{ color: 'var(--teal)', fontSize: '13px', fontWeight: 600 }}>{user.role.toUpperCase()}</p>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                <Building size={14} /> {user.institution}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '13px', borderTop: '1px solid var(--border)', paddingTop: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: 'var(--text-secondary)' }}>Account Email:</span>
              <b>{user.email}</b>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: 'var(--text-secondary)' }}>User Identifier:</span>
              <code className="mono">{user.user_id}</code>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: 'var(--text-secondary)' }}>Active Sessions:</span>
              <b>{user.active_sessions}</b>
            </div>
          </div>
        </Card>

        <Card title="Assigned Authorization Scopes" icon={<Shield size={18} />}>
          <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '12px' }}>
            Server-verified RBAC scopes for role <code>{user.role}</code>:
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {user.permissions.map((perm) => (
              <div
                key={perm}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  backgroundColor: 'var(--surface-muted)',
                  border: '1px solid var(--border)',
                  fontSize: '12px',
                }}
              >
                <CheckCircle2 size={15} style={{ color: 'var(--teal)' }} />
                <code style={{ fontWeight: 600 }}>{perm}</code>
                <span style={{ color: 'var(--text-secondary)', marginLeft: 'auto' }}>Granted</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </>
  );
}
