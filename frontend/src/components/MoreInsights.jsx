import React from 'react';
import { Activity, ArrowDownRight, ArrowUpRight, MapPinned, Radar, Route } from 'lucide-react';
import { Badge, Card } from './ui/index.jsx';
import { getLocale, translate } from '../i18n.js';

const CORRIDORS = ['East', 'West', 'Central'];
const TERMINAL = ['Resolved', 'Rejected'];
const safeDate = value => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
};

export function CorridorPage({ reports, language = 'en' }) {
  const t = value => translate(value, language);
  const rows = CORRIDORS.map(name => {
    const items = reports.filter(report => report.corridor === name);
    const resolved = items.filter(report => report.current_status === 'Resolved').length;
    const open = items.filter(report => !TERMINAL.includes(report.current_status)).length;
    const critical = items.filter(report => report.priority === 'Critical').length;
    const hours = items.filter(report => report.resolved_at && safeDate(report.submitted_at) && safeDate(report.resolved_at))
      .map(report => (safeDate(report.resolved_at) - safeDate(report.submitted_at)) / 3600000);
    return { name, total: items.length, resolved, open, critical, rate: items.length ? Math.round(resolved / items.length * 100) : 0, avg: hours.length ? hours.reduce((a, b) => a + b, 0) / hours.length : null };
  });
  const peak = Math.max(...rows.map(row => row.total), 1);
  const leader = [...rows].sort((a, b) => b.rate - a.rate)[0];
  return <div className="page-stack">
    <PageHeader eyebrow="NETWORK COMPARISON" title="Corridor comparison" description="Compare incident volume, open work and resolution performance across the three operating corridors." />
    <div className="insight-kpis">
      <Card className="insight-kpi"><span>{t('Reports across network')}</span><strong>{reports.length}</strong><small>{t('All available incidents')}</small></Card>
      <Card className="insight-kpi"><span>{t('Highest resolution')}</span><strong>{t(leader?.name || '—')} <em>{leader?.rate || 0}%</em></strong><small>{leader?.resolved || 0} {t('Resolved')} / {leader?.total || 0} {t('Incident reports')}</small></Card>
      <Card className="insight-kpi"><span>{t('Open network work')}</span><strong>{rows.reduce((sum, row) => sum + row.open, 0)}</strong><small>{t('Active across all corridors')}</small></Card>
    </div>
    <Card className="insight-panel"><div className="card-heading"><div><p className="eyebrow">{t('Side by side')}</p><h2>{t('Corridor scorecard')}</h2><p>{t('Bars compare report volume; resolution rate and active cases show service pressure.')}</p></div><Route size={19} /></div>
      <div className="corridor-score-list">{rows.map((row, index) => <div className="corridor-score" key={row.name}>
        <div className="corridor-score-name"><span className={`corridor-dot corridor-${index}`} /><strong>{t(row.name)}</strong><small>{row.total} {t('reports')}</small></div>
        <div className="corridor-volume"><div><i style={{ width: `${row.total / peak * 100}%` }} /></div><small>{t('Volume')}</small></div>
        <div className="corridor-resolution"><strong>{row.rate}%</strong><small>{t('Resolved')}</small></div>
        <div className="corridor-open"><strong>{row.open}</strong><small>{t('Open')}</small></div>
        <div className="corridor-critical"><strong>{row.critical}</strong><small>{t('Critical')}</small></div>
        <div className="corridor-time"><strong>{row.avg == null ? '—' : `${row.avg.toFixed(1)}h`}</strong><small>{t('Avg. time')}</small></div>
      </div>)}</div>
    </Card>
    <Card className="insight-note"><MapPinned size={18} /><div><strong>{t('Reading this comparison')}</strong><p>{t('Volume bars are scaled to the busiest corridor. A lower resolution rate alongside more open reports can signal where capacity needs attention.')}</p></div><Badge tone="teal">{t('Live report data')}</Badge></Card>
  </div>;
}

export function IncidentTrendsPage({ reports, language = 'en' }) {
  const t = value => translate(value, language);
  const [period, setPeriod] = React.useState('14');
  const latest = reports.reduce((max, report) => { const date = safeDate(report.submitted_at); return date && date > max ? date : max; }, new Date(0));
  const start = new Date(latest.getTime() - Number(period) * 86400000);
  const filtered = reports.filter(report => { const date = safeDate(report.submitted_at); return date && date >= start; });
  const bucketCount = Number(period) === 7 ? 7 : 14;
  const buckets = Array.from({ length: bucketCount }, (_, index) => {
    const day = new Date(latest);
    day.setDate(day.getDate() - bucketCount + index + 1);
    const dateKey = day.toDateString();
    return { label: new Intl.DateTimeFormat(getLocale(language), { weekday: 'short', day: 'numeric' }).format(day), count: filtered.filter(report => safeDate(report.submitted_at)?.toDateString() === dateKey).length };
  });
  const max = Math.max(...buckets.map(item => item.count), 1);
  const categories = Object.entries(filtered.reduce((acc, report) => { const key = report.category || 'Unclassified'; acc[key] = (acc[key] || 0) + 1; return acc; }, {})).map(([name, count]) => ({ name, count })).sort((a, b) => b.count - a.count).slice(0, 6);
  const priorities = ['Critical', 'High', 'Medium', 'Low'].map(name => ({ name, count: filtered.filter(report => report.priority === name).length }));
  return <div className="page-stack">
    <PageHeader eyebrow="PATTERN EXPLORER" title="Incident trends" description="See how incident volume changes over time and compare category and priority patterns." action={<div className="trend-period"><label htmlFor="trend-period">{t('Show')}</label><select id="trend-period" value={period} onChange={event => setPeriod(event.target.value)}><option value="7">7 {t('days')}</option><option value="14">14 {t('days')}</option></select></div>} />
    <div className="insight-kpis"><Card className="insight-kpi"><span>{t('Reports in period')}</span><strong>{filtered.length}</strong><small>{t('Submitted in selected window')}</small></Card><Card className="insight-kpi"><span>{t('Daily average')}</span><strong>{(filtered.length / Number(period)).toFixed(1)}</strong><small>{t('Reports per day')}</small></Card><Card className="insight-kpi"><span>{t('Top category')}</span><strong>{t(categories[0]?.name || '—')}</strong><small>{categories[0]?.count || 0} {t('reports in this period')}</small></Card></div>
    <div className="trend-grid"><Card className="insight-panel trend-volume"><div className="card-heading"><div><p className="eyebrow">{t('Daily volume')}</p><h2>{t('Submission pattern')}</h2></div><Activity size={18} /></div><div className="trend-bars">{buckets.map((item, index) => <div className="trend-bar-column" key={`${item.label}-${index}`} title={`${item.count} ${t('reports')}`}><strong>{item.count || ''}</strong><div><i style={{ height: `${Math.max(item.count ? 10 : 3, item.count / max * 100)}%` }} /></div><small>{item.label}</small></div>)}</div></Card>
      <Card className="insight-panel"><div className="card-heading"><div><p className="eyebrow">{t('Category ranking')}</p><h2>{t('Most reported')}</h2></div><Radar size={18} /></div><div className="trend-category-list">{categories.map((item, index) => <div key={item.name} className="trend-category"><span>{String(index + 1).padStart(2, '0')}</span><strong>{t(item.name)}</strong><div><i style={{ width: `${item.count / Math.max(categories[0]?.count || 1, 1) * 100}%` }} /></div><b>{item.count}</b></div>)}{!categories.length && <p className="trend-empty">{t('No incidents in this window.')}</p>}</div></Card></div>
    <Card className="insight-panel"><div className="card-heading"><div><p className="eyebrow">{t('Severity mix')}</p><h2>{t('Priority distribution')}</h2></div><ArrowUpRight size={18} /></div><div className="priority-mix">{priorities.map((item, index) => <div key={item.name}><div><span className={`priority-swatch priority-${index}`} />{t(item.name)}<strong>{item.count}</strong></div><div className="priority-track"><i style={{ width: `${filtered.length ? item.count / filtered.length * 100 : 0}%` }} /></div></div>)}</div></Card>
  </div>;
}

function PageHeader({ eyebrow, title, description, action }) {
  const language = localStorage.getItem('metroops-language') || 'en';
  return <div className="page-header"><div><p className="eyebrow">{translate(eyebrow, language)}</p><h1>{translate(title, language)}</h1><p>{translate(description, language)}</p></div>{action && <div className="page-header-action">{action}</div>}</div>;
}
