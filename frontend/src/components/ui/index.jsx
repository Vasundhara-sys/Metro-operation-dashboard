import React from 'react';
import { Check, CircleAlert, LoaderCircle, X } from 'lucide-react';
import { translate } from '../../i18n.js';

const localized = value => translate(value, localStorage.getItem('metroops-language') || 'en');

export function Button({ variant = 'secondary', size = 'md', className = '', children, ...props }) {
  return <button className={`ui-button button-${variant} button-${size} ${className}`} {...props}>{children}</button>;
}

export function Card({ className = '', children, ...props }) {
  return <section className={`ui-card ${className}`} {...props}>{children}</section>;
}

export function Input({ label, hint, error, className = '', ...props }) {
  return (
    <label className={`ui-input-wrap ${className}`}>
      {label && <span className="ui-label">{localized(label)}</span>}
      <input className={`ui-input${error ? ' has-error' : ''}`} {...props} />
      {error ? <span className="field-error">{localized(error)}</span> : hint && <span className="field-hint">{localized(hint)}</span>}
    </label>
  );
}

export function Badge({ tone = 'neutral', children, pulse = false, className = '' }) {
  return <span className={`ui-badge tone-${tone}${pulse ? ' badge-pulse' : ''} ${className}`}><i aria-hidden="true" />{children}</span>;
}

export function StatusBadge({ status }) {
  const tone = ({
    Resolved: 'resolved', 'In Progress': 'assigned', Assigned: 'assigned',
    Routed: 'pending', Submitted: 'pending', Validated: 'pending', Classified: 'pending',
    Rejected: 'critical',
  })[status] || 'neutral';
  return <Badge tone={tone}>{localized(status || 'Unassigned')}</Badge>;
}

export function PriorityBadge({ priority }) {
  const tone = ({ Critical: 'critical', High: 'high', Medium: 'pending', Low: 'neutral' })[priority] || 'neutral';
  return <Badge tone={tone} pulse={priority === 'Critical'}>{localized(priority || '—')}</Badge>;
}

export function Skeleton({ className = '' }) {
  return <span className={`skeleton ${className}`} aria-label={localized('Loading')} />;
}

export function EmptyState({ title, description, action, icon: Icon = CircleAlert }) {
  return (
    <div className="empty-state">
      <div className="empty-illustration"><Icon size={24} strokeWidth={1.5} /></div>
      <strong>{localized(title)}</strong>
      <p>{localized(description)}</p>
      {action}
    </div>
  );
}

export function Modal({ open, onClose, title, children, className = '' }) {
  React.useEffect(() => {
    if (!open) return undefined;
    const onKey = event => event.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="overlay modal-overlay" onMouseDown={event => event.target === event.currentTarget && onClose()}>
      <section className={`ui-modal glass-surface ${className}`} role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-head"><h2>{localized(title)}</h2><Button variant="icon" aria-label="Close dialog" onClick={onClose}><X size={18} /></Button></div>
        {children}
      </section>
    </div>
  );
}

export function Drawer({ open, onClose, children, className = '' }) {
  React.useEffect(() => {
    if (!open) return undefined;
    const onKey = event => event.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="overlay drawer-overlay" onMouseDown={event => event.target === event.currentTarget && onClose()}>
      <aside className={`ui-drawer glass-surface ${className}`} role="dialog" aria-modal="true" aria-label={localized('Report details')}>{children}</aside>
    </div>
  );
}

export function Table({ columns, rows, onRowClick, rowKey = 'id', empty }) {
  return (
    <div className="table-scroll">
      <table className="ui-table">
        <thead><tr>{columns.map(column => <th key={column.key}>{localized(column.label)}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, index) => <tr key={row[rowKey] ?? index} onClick={() => onRowClick?.(row)}>{columns.map(column => <td key={column.key} data-label={localized(column.label)}>{column.render ? column.render(row, index) : row[column.key] ?? '—'}</td>)}</tr>)}
        </tbody>
      </table>
      {!rows.length && empty}
    </div>
  );
}

export function ToastViewport({ toasts, onDismiss }) {
  const icons = { success: Check, error: CircleAlert, warning: CircleAlert, info: LoaderCircle };
  return (
    <div className="toast-stack" aria-live="polite">
      {toasts.map(toast => {
        const Icon = icons[toast.type] || Check;
        return <div key={toast.id} className={`toast toast-${toast.type}`}><Icon size={16} /><span>{localized(toast.message)}</span><button aria-label={localized('Dismiss notification')} onClick={() => onDismiss(toast.id)}><X size={14} /></button></div>;
      })}
    </div>
  );
}
