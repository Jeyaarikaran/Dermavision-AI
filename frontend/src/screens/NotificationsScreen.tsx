import { useState } from 'react';
import {
  Bell,
  CheckCircle2,
  AlertTriangle,
  Info,
  Trash2
} from 'lucide-react';
import type { NotificationItem, ScreenId } from '../types';
import { Card, EmptyState, PageHeading } from '../components/UI';

export function NotificationsScreen({
  notifications,
  onMarkRead,
  onClearAll,
  onNavigate,
}: {
  notifications: NotificationItem[];
  onMarkRead: (id: string) => void;
  onClearAll: () => void;
  onNavigate: (screen: ScreenId) => void;
}) {
  const [filter, setFilter] = useState<'all' | 'unread'>('all');

  const filtered = notifications.filter((n) => {
    if (filter === 'unread') return !n.read;
    return true;
  });

  return (
    <>
      <PageHeading
        eyebrow="System Events / Audit Feed"
        title="Notifications Center"
        description="Review training completion signals, dataset validation passes, and platform alerts."
        action={
          <div style={{ display: 'flex', gap: '8px' }}>
            <button type="button" className="button button-secondary" onClick={onClearAll}>
              <Trash2 size={14} /> Clear All
            </button>
          </div>
        }
      />

      {/* Filter Segmented Control */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
        <button
          type="button"
          className={`button button-secondary ${filter === 'all' ? 'active' : ''}`}
          onClick={() => setFilter('all')}
        >
          All Notifications ({notifications.length})
        </button>
        <button
          type="button"
          className={`button button-secondary ${filter === 'unread' ? 'active' : ''}`}
          onClick={() => setFilter('unread')}
        >
          Unread Only ({notifications.filter((n) => !n.read).length})
        </button>
      </div>

      <Card title="Event History" icon={<Bell size={18} />}>
        {filtered.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {filtered.map((item) => {
              const Icon =
                item.type === 'success'
                  ? CheckCircle2
                  : item.type === 'warning' || item.type === 'error'
                  ? AlertTriangle
                  : Info;

              const toneColor =
                item.type === 'success'
                  ? 'var(--teal)'
                  : item.type === 'warning'
                  ? 'var(--warning)'
                  : item.type === 'error'
                  ? 'var(--danger)'
                  : 'var(--primary-blue)';

              return (
                <div
                  key={item.id}
                  role="button"
                  tabIndex={0}
                  className={`notification-row ${item.read ? 'read' : 'unread'}`}
                  onClick={() => {
                    onMarkRead(item.id);
                    if (item.linkScreen) onNavigate(item.linkScreen);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      onMarkRead(item.id);
                      if (item.linkScreen) onNavigate(item.linkScreen);
                    }
                  }}
                  style={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: '12px',
                    padding: '12px',
                    borderRadius: '8px',
                    backgroundColor: item.read ? 'transparent' : 'var(--teal-soft)',
                    border: '1px solid var(--border)',
                    cursor: !item.read || item.linkScreen ? 'pointer' : 'default',
                  }}
                >
                  <Icon size={18} style={{ color: toneColor, marginTop: '2px', flexShrink: 0 }} />
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <b style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{item.title}</b>
                      <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>{item.timestamp}</span>
                    </div>
                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                      {item.message}
                    </p>
                    {item.linkScreen && (
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--primary-blue)', marginTop: '6px', fontWeight: 600 }}>
                        Navigate to {item.linkScreen} &rarr;
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <EmptyState
            icon={<Bell />}
            title="All Caught Up"
            description="You have no notifications or alerts in the selected filter view."
          />
        )}
      </Card>
    </>
  );
}
