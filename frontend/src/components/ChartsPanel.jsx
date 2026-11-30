import React from 'react';
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis
} from 'recharts';
import { Download } from 'lucide-react';
import { Button, Card } from './ui/index.jsx';
import { translate } from '../i18n.js';

const t = value => translate(value, localStorage.getItem('metroops-language') || 'en');

const priorityColors = { Critical: '#dc2626', High: '#f97316', Medium: '#f59e0b', Low: '#94a3b8' };
const categoryColors = ['#14b8a6', '#22d3ee', '#94a3b8', '#f59e0b', '#f97316', '#dc2626'];
const tooltipStyle = {
  contentStyle: { background: 'var(--surface-card)', border: '1px solid var(--line)', borderRadius: 9, color: 'var(--ink)', fontSize: 11 },
  itemStyle: { color: 'var(--ink)' },
  labelStyle: { color: 'var(--muted)' },
};

export default function ChartsPanel({ reportsCount, categories, corridors, priorities, trend, onExport }) {
  const localizedCategories = categories.map(item => ({ ...item, name: t(item.name) }));
  const localizedCorridors = corridors.map(item => ({ ...item, name: t(item.name) }));
  const localizedPriorities = priorities.map(item => ({ ...item, name: t(item.name) }));
  return <div className="chart-grid">
    <Card className="chart-card"><div className="card-heading compact-heading"><div><p className="eyebrow">{t('INCIDENT MIX')}</p><h2>{t('Reports by category')}</h2></div><Button variant="icon" aria-label={t('Export category chart')} onClick={() => onExport('category-chart', 'reports-by-category')}><Download size={15} /></Button></div>
      <div className="chart-body donut-wrap"><ResponsiveContainer width="100%" height={185}><PieChart id="category-chart"><Pie data={localizedCategories} dataKey="value" nameKey="name" innerRadius={55} outerRadius={76} paddingAngle={3} cornerRadius={4} stroke="none">{categories.map((item, index) => <Cell key={item.name} fill={categoryColors[index % categoryColors.length]} />)}</Pie><Tooltip {...tooltipStyle} /></PieChart></ResponsiveContainer><div className="donut-center"><strong>{reportsCount}</strong><span>{t('reports')}</span></div></div><div className="chart-legend-chips">{categories.slice(0, 4).map((item, index) => <span key={item.name}><i style={{ background: categoryColors[index % categoryColors.length] }} />{t(item.name)} <b>{item.value}</b></span>)}</div>
    </Card>
    <Card className="chart-card"><div className="card-heading compact-heading"><div><p className="eyebrow">{t('GEOGRAPHIC LOAD')}</p><h2>{t('Reports by corridor')}</h2></div><Button variant="icon" aria-label={t('Export corridor chart')} onClick={() => onExport('corridor-chart', 'reports-by-corridor')}><Download size={15} /></Button></div>
      <div className="chart-body"><ResponsiveContainer width="100%" height={205}><BarChart id="corridor-chart" data={localizedCorridors} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}><CartesianGrid stroke="var(--plot-grid)" vertical={false} /><XAxis dataKey="name" tick={{ fill: 'var(--muted)', fontSize: 10 }} axisLine={false} tickLine={false} /><YAxis allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 9 }} axisLine={false} tickLine={false} /><Tooltip {...tooltipStyle} /><Bar dataKey="Total" name={t('Total reports')} fill="#14b8a6" radius={[6, 6, 0, 0]} maxBarSize={34} /><Bar dataKey="Open" name={t('Open reports')} fill="#22d3ee" radius={[6, 6, 0, 0]} maxBarSize={34} /></BarChart></ResponsiveContainer></div><div className="chart-legend-chips"><span><i className="legend-teal" />{t('Total reports')}</span><span><i className="legend-cyan" />{t('Open reports')}</span></div>
    </Card>
    <Card className="chart-card"><div className="card-heading compact-heading"><div><p className="eyebrow">{t('RESPONSE PRIORITY')}</p><h2>{t('Priority distribution')}</h2></div><Button variant="icon" aria-label={t('Export priority chart')} onClick={() => onExport('priority-chart', 'priority-distribution')}><Download size={15} /></Button></div>
      <div className="chart-body"><ResponsiveContainer width="100%" height={205}><BarChart id="priority-chart" data={localizedPriorities} layout="vertical" margin={{ top: 6, right: 15, left: 2, bottom: 0 }}><CartesianGrid stroke="var(--plot-grid)" horizontal={false} /><XAxis type="number" hide allowDecimals={false} /><YAxis type="category" dataKey="name" width={72} tick={{ fill: 'var(--muted)', fontSize: 10 }} axisLine={false} tickLine={false} /><Tooltip {...tooltipStyle} /><Bar dataKey="value" radius={[0, 6, 6, 0]} maxBarSize={19}>{priorities.map(item => <Cell key={item.name} fill={priorityColors[item.name]} />)}</Bar></BarChart></ResponsiveContainer></div><div className="chart-legend-chips">{priorities.map(item => <span key={item.name}><i style={{ background: priorityColors[item.name] }} />{t(item.name)}</span>)}</div>
    </Card>
    <Card className="chart-card trend-card"><div className="card-heading compact-heading"><div><p className="eyebrow">{t('14-DAY ACTIVITY')}</p><h2>{t('Reports trend')}</h2></div><Button variant="icon" aria-label={t('Export trend chart')} onClick={() => onExport('trend-chart', 'reports-trend')}><Download size={15} /></Button></div>
      <div className="chart-body"><ResponsiveContainer width="100%" height={205}><AreaChart id="trend-chart" data={trend} margin={{ top: 12, right: 9, left: -21, bottom: 0 }}><defs><linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#14b8a6" stopOpacity={.23} /><stop offset="95%" stopColor="#14b8a6" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="var(--plot-grid)" vertical={false} /><XAxis dataKey="day" tick={{ fill: 'var(--muted)', fontSize: 9 }} axisLine={false} tickLine={false} /><YAxis allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 9 }} axisLine={false} tickLine={false} /><Tooltip {...tooltipStyle} /><Area type="monotone" dataKey="reports" stroke="#14b8a6" strokeWidth={2} fill="url(#trendFill)" dot={false} activeDot={{ r: 4 }} /></AreaChart></ResponsiveContainer></div>
    </Card>
  </div>;
}

export function WorkloadChart({ data, onExport }) {
  return <Card className="chart-card workload-chart"><div className="card-heading"><div><p className="eyebrow">{t('RESOURCE BALANCE')}</p><h2>{t('Handler workload distribution')}</h2><p>{t("Current active workload against each responder's capacity.")}</p></div><Button variant="icon" aria-label={t('Export workload chart')} onClick={() => onExport('workload-chart', 'handler-workload')}><Download size={15} /></Button></div><div className="chart-body"><ResponsiveContainer width="100%" height={290}><BarChart id="workload-chart" data={data} margin={{ top: 15, right: 15, left: -18, bottom: 5 }}><CartesianGrid stroke="var(--plot-grid)" vertical={false} /><XAxis dataKey="name" tick={{ fill: 'var(--muted)', fontSize: 10 }} axisLine={false} tickLine={false} /><YAxis allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 9 }} axisLine={false} tickLine={false} /><Tooltip {...tooltipStyle} /><Legend /><Bar dataKey="assigned" name={t('Current workload')} fill="#14b8a6" radius={[5, 5, 0, 0]} maxBarSize={25} /><Bar dataKey="capacity" name={t('Maximum capacity')} fill="#dbe5ea" radius={[5, 5, 0, 0]} maxBarSize={25} /></BarChart></ResponsiveContainer></div></Card>;
}
