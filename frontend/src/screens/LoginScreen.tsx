import { useEffect, useState } from 'react';
import { Microscope, Lock, Mail, Eye, EyeOff, LoaderCircle, Shield, ArrowRight } from 'lucide-react';
import { api, explainError } from '../api/client';
import type { UserProfile } from '../types';

export function LoginScreen({
  onLoginSuccess,
  onCancel,
}: {
  onLoginSuccess: (user: UserProfile) => void;
  onCancel?: () => void;
}) {
  const [email, setEmail] = useState(() => {
    return typeof window !== 'undefined' ? (localStorage.getItem('dv_user_email') || '') : '';
  });
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [remember, setRemember] = useState(() => {
    return typeof window !== 'undefined' ? Boolean(localStorage.getItem('dv_user_email')) : false;
  });
  const [authNotice, setAuthNotice] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    api.authStatus()
      .then((res) => {
        if (active && !res.auth_configured) {
          setAuthNotice(res.provisioning_hint || 'Server authentication is not configured for password login; read-only routes remain open.');
        }
      })
      .catch(() => {
        // Ignore transient offline status
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const res = await api.login({ email, password });
      if (res.access_token) {
        localStorage.setItem('dv_auth_token', res.access_token);
        if (remember) {
          localStorage.setItem('dv_user_email', email);
        } else {
          localStorage.removeItem('dv_user_email');
        }
      }
      onLoginSuccess(res.user);
    } catch (err) {
      setError(explainError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-screen-wrapper">
      <div className="login-card">
        <div className="login-header">
          <div className="login-brand-icon">
            <Microscope size={28} />
          </div>
          <h1>DermaVision AI V17</h1>
          <p className="login-subtitle">Dermatological Research &amp; Computer Vision Platform</p>
        </div>

        {error && (
          <div className="notice notice-error" style={{ marginBottom: '16px' }}>
            <span>{error}</span>
          </div>
        )}

        {authNotice && !error && (
          <div className="notice notice-warning" style={{ marginBottom: '16px' }}>
            <span>{authNotice}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="login-form">
          <div className="field-group">
            <label htmlFor="login-email">Research Account Email</label>
            <div className="input-with-icon">
              <Mail size={16} className="input-icon" />
              <input
                id="login-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@institution.org"
                required
              />
            </div>
          </div>

          <div className="field-group">
            <label htmlFor="login-password">Password</label>
            <div className="input-with-icon">
              <Lock size={16} className="input-icon" />
              <input
                id="login-password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter account password"
                required
              />
              <button
                type="button"
                className="password-toggle-btn"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <div className="login-options">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
              />
              <span>Remember email on this device</span>
            </label>
            {onCancel && (
              <button
                type="button"
                className="text-button"
                onClick={onCancel}
                style={{ fontSize: '12px', color: 'var(--teal)' }}
              >
                Continue Read-Only
              </button>
            )}
          </div>

          <button
            type="submit"
            className="button button-primary"
            style={{ width: '100%', justifyContent: 'center', marginTop: '8px' }}
            disabled={loading}
          >
            {loading ? (
              <>
                <LoaderCircle className="spin" size={16} /> Authenticating...
              </>
            ) : (
              <>
                Sign In to Workbench <ArrowRight size={16} />
              </>
            )}
          </button>
        </form>

        <div className="login-footer">
          <div className="security-badge">
            <Shield size={14} />
            <span>Accounts provisioned locally via scripts/create_user.py</span>
          </div>
        </div>
      </div>
    </div>
  );
}
