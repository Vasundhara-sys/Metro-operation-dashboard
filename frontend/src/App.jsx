import React from 'react';
import { lazy, Suspense } from 'react';
import {
  Activity, AlertOctagon, AlertTriangle, ArrowDown, ArrowDownRight, ArrowRight,
  ArrowUpRight, Bell, Check, CheckCircle2, ChevronDown, ChevronLeft, ChevronRight,
  Circle, Clock3, Command, Copy, Download, FileCheck2, FilePlus2, Filter, Gauge,
  Languages, LayoutDashboard, LogOut, MapPinned, Menu, Moon, MoreHorizontal, Pause, Play,
  Printer, Radio, RefreshCw, Route, Search, Settings, ShieldCheck, Siren,
  SlidersHorizontal, Sun, TrainFront, Users, X, Zap
} from 'lucide-react';
import { CorridorPage, IncidentTrendsPage } from './components/MoreInsights.jsx';
import { getLocale, LANGUAGES, translate } from './i18n.js';
import LocalizedTree from './components/LocalizedTree.jsx';
import {
  Badge, Button, Card, Drawer, EmptyState, Input, Modal, PriorityBadge,
  Skeleton, StatusBadge, Table, ToastViewport
} from './components/ui/index.jsx';

const API = '/api';
const ChartsPanel = lazy(() => import('./components/ChartsPanel.jsx'));
const WorkloadChart = lazy(() => import('./components/ChartsPanel.jsx').then(module => ({ default: module.WorkloadChart })));
const DEMO_USERS = {
  admin: { name: 'Metro Admin', email: 'admin@metro.com', role: 'Admin', initials: 'MA' },
  reporter: { name: 'Metro Reporter', email: 'reporter@metro.com', role: 'Reporter', initials: 'MR' },
  handler: { name: 'Metro Handler', email: 'handler@metro.com', role: 'Handler', initials: 'MH' },
};
const ROUTE_COLORS = { East: '#14b8a6', West: '#22d3ee', Central: '#7c91a6' };
const PRIORITY_COLORS = { Critical: '#dc2626', High: '#f97316', Medium: '#f59e0b', Low: '#94a3b8' };
const ROUTE_STOPS = [
  { code: 'STAEA100', x: 120, y: 58, zone: 'EA', corridor: 'East' },
  { code: 'STAEZ123', x: 225, y: 91, zone: 'EZ', corridor: 'East' },
  { code: 'STAEB200', x: 326, y: 126, zone: 'EB', corridor: 'East' },
  { code: 'STAWA200', x: 120, y: 195, zone: 'WA', corridor: 'West' },
  { code: 'STAWK300', x: 225, y: 178, zone: 'WK', corridor: 'West' },
  { code: 'STAWB410', x: 326, y: 159, zone: 'WB', corridor: 'West' },
  { code: 'STACA300', x: 120, y: 319, zone: 'CA', corridor: 'Central' },
  { code: 'STACM220', x: 225, y: 276, zone: 'CM', corridor: 'Central' },
  { code: 'STACB510', x: 326, y: 238, zone: 'CB', corridor: 'Central' },
];
const STATUS_STEPS = ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved'];
const NAV_ITEMS = [
  { id: 'overview', label: 'Operations overview', icon: LayoutDashboard, roles: ['Admin', 'Handler'] },
  { id: 'user', label: 'My dashboard', icon: Activity, roles: ['Reporter'] },
  { id: 'reports', label: 'Incident reports', icon: FileCheck2, roles: ['Admin', 'Handler', 'Reporter'] },
  { id: 'submit', label: 'Submit anomaly', icon: FilePlus2, roles: ['Admin', 'Reporter'] },
  { id: 'dispatch', label: 'Dispatch queue', icon: Radio, roles: ['Admin', 'Handler'] },
  { id: 'team', label: 'Response team', icon: Users, roles: ['Admin'] },
  { id: 'routing', label: 'Routing management', icon: Route, roles: ['Admin'] },
  { id: 'analytics', label: 'Analytics', icon: Activity, roles: ['Admin', 'Handler'] },
  { id: 'executive', label: 'Executive summary', icon: LayoutDashboard, roles: ['Admin'] },
  { id: 'forecast', label: 'Forecasting', icon: ArrowUpRight, roles: ['Admin', 'Handler'] },
  { id: 'benchmark', label: 'Performance benchmark', icon: Gauge, roles: ['Admin', 'Handler'] },
  { id: 'corridors', label: 'Corridor comparison', icon: MapPinned, roles: ['Admin', 'Handler', 'Reporter'] },
  { id: 'trends', label: 'Incident trends', icon: Activity, roles: ['Admin', 'Handler', 'Reporter'] },
  { id: 'validation', label: 'Test validation', icon: ShieldCheck, roles: ['Admin'] },
  { id: 'settings', label: 'Settings', icon: Settings, roles: ['Admin', 'Handler', 'Reporter'] },
];

const $ = (selector, root = document) => root.querySelector(selector);
const uiText = value => translate(value, localStorage.getItem('metroops-language') || 'en');
const formatDate = (value, time = true) => {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  const locale = getLocale(localStorage.getItem('metroops-language') || 'en');
  return new Intl.DateTimeFormat(locale, time
    ? { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }
    : { month: 'short', day: 'numeric' }).format(date);
};
const escapeText = value => String(value ?? '');
const zoneFromCode = code => String(code || '').slice(3, 5).toUpperCase();
const reportKey = report => Number(report?.id);

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers }
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || data.reason || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return data;
}

function validateCode(value, type) {
  const normalized = value.toUpperCase().trim();
  const pattern = type === 'station' ? /^STA[A-Z]{2}\d{3}$/ : /^A\d{2}$/;
  const valid = pattern.test(normalized);
  const expectedLength = type === 'station' ? 8 : 3;
  let state = 0;
  const path = [state];
  for (const char of normalized) {
    const isLetter = /^[A-Z]$/.test(char);
    const isDigit = /^\d$/.test(char);
    if (type === 'station') {
      state = [
        char === 'S' ? 1 : -1,
        char === 'T' ? 2 : -1,
        char === 'A' ? 3 : -1,
        isLetter ? 4 : -1,
        isLetter ? 5 : -1,
        isDigit ? 6 : -1,
        isDigit ? 7 : -1,
        isDigit ? 8 : -1,
        -1,
      ][state] ?? -1;
    } else {
      state = [
        char === 'A' ? 1 : -1,
        isDigit ? 2 : -1,
        isDigit ? 3 : -1,
        -1,
      ][state] ?? -1;
    }
    path.push(state);
  }
  const dfaValid = valid && normalized.length === expectedLength && state === (type === 'station' ? 8 : 3);
  return { valid, dfaValid, agreement: valid === dfaValid, path, normalized, expectedLength };
}

function useToasts() {
  const [toasts, setToasts] = React.useState([]);
  const push = React.useCallback((message, type = 'success') => {
    const id = `${Date.now()}-${Math.random()}`;
    setToasts(items => [...items, { id, message, type }]);
    window.setTimeout(() => setToasts(items => items.filter(item => item.id !== id)), 4200);
  }, []);
  const dismiss = React.useCallback(id => setToasts(items => items.filter(item => item.id !== id)), []);
  return { toasts, push, dismiss };
}

function App() {
  const [theme, setTheme] = React.useState(() => localStorage.getItem('metroops-theme') || 'light');
  const [language, setLanguage] = React.useState(() => localStorage.getItem('metroops-language') || 'en');
  const [compactDensity, setCompactDensity] = React.useState(() => localStorage.getItem('metroops-density') === 'compact');
  const [persona, setPersona] = React.useState(() => localStorage.getItem('metroops-persona') || '');
  const [selectedDemo, setSelectedDemo] = React.useState('');
  const [email, setEmail] = React.useState('');
  const [password, setPassword] = React.useState('');
  const [showPassword, setShowPassword] = React.useState(false);
  const [loginError, setLoginError] = React.useState('');
  const [page, setPage] = React.useState(() => localStorage.getItem('metroops-persona') === 'reporter' ? 'user' : 'overview');
  const [collapsed, setCollapsed] = React.useState(false);
  const [mobileMenu, setMobileMenu] = React.useState(false);
  const [reports, setReports] = React.useState([]);
  const [dashboard, setDashboard] = React.useState(null);
  const [handlers, setHandlers] = React.useState([]);
  const [queue, setQueue] = React.useState([]);
  const [routingRules, setRoutingRules] = React.useState([]);
  const [classificationRules, setClassificationRules] = React.useState([]);
  const [loading, setLoading] = React.useState(false);
  const [apiError, setApiError] = React.useState('');
  const [clock, setClock] = React.useState(new Date());
  const [searchOpen, setSearchOpen] = React.useState(false);
  const [searchText, setSearchText] = React.useState('');
  const [paletteIndex, setPaletteIndex] = React.useState(0);
  const [notificationsOpen, setNotificationsOpen] = React.useState(false);
  const [notificationSeen, setNotificationSeen] = React.useState(() => localStorage.getItem('metroops-notifications-seen') || '');
  const [drawerReport, setDrawerReport] = React.useState(null);
  const [drawerTab, setDrawerTab] = React.useState('Overview');
  const [modal, setModal] = React.useState('');
  const [resolveReport, setResolveReport] = React.useState(null);
  const [resolveRemarks, setResolveRemarks] = React.useState('');
  const [availabilityChange, setAvailabilityChange] = React.useState(null);
  const [demoCaption, setDemoCaption] = React.useState('');
  const [settingsTab, setSettingsTab] = React.useState('Profile');
  const [pausedFeed, setPausedFeed] = React.useState(false);
  const [feedEvents, setFeedEvents] = React.useState([]);
  const [reportsQuery, setReportsQuery] = React.useState('');
  const [reportFilters, setReportFilters] = React.useState({ status: '', category: '', corridor: '', priority: '' });
  const [dateRange, setDateRange] = React.useState({ from: '', to: '' });
  const [sortKey, setSortKey] = React.useState('submitted_at');
  const [sortDirection, setSortDirection] = React.useState('desc');
  const [pageIndex, setPageIndex] = React.useState(0);
  const [pageSize] = React.useState(10);
  const [stationFilter, setStationFilter] = React.useState('');
  const [validationProgress, setValidationProgress] = React.useState(0);
  const [validationResults, setValidationResults] = React.useState(null);
  const [validationCode, setValidationCode] = React.useState({ station: '', anomaly: '' });
  const [routingEdit, setRoutingEdit] = React.useState(null);
  const [routingDraft, setRoutingDraft] = React.useState({});
  const [submitForm, setSubmitForm] = React.useState({ reporter_name: '', employee_id: '', station_code: '', anomaly_code: '', description: '', urgency: 'Medium' });
  const [submitErrors, setSubmitErrors] = React.useState({});
  const [submitBusy, setSubmitBusy] = React.useState(false);
  const [submittedResult, setSubmittedResult] = React.useState(null);
  const [testRunning, setTestRunning] = React.useState(false);
  const [testResults, setTestResults] = React.useState(null);
  const [mobileSearch, setMobileSearch] = React.useState(false);
  const [analyticsPeriod, setAnalyticsPeriod] = React.useState('30');
  const { toasts, push, dismiss } = useToasts();
  const user = DEMO_USERS[persona] || DEMO_USERS.admin;
  const isLoggedIn = Boolean(persona);

  React.useEffect(() => {
    document.documentElement.dataset.theme = theme === 'night' ? 'night' : 'light';
    localStorage.setItem('metroops-theme', theme);
  }, [theme]);

  React.useEffect(() => {
    localStorage.setItem('metroops-language', language);
    document.documentElement.lang = language;
    document.title = language === 'kn' ? 'ಮೆಟ್ರೋಆಪ್ಸ್ — ಕಾರ್ಯಾಚರಣೆ ನಿಯಂತ್ರಣ ಕೇಂದ್ರ' : language === 'hi' ? 'मेट्रोऑप्स — संचालन नियंत्रण केंद्र' : 'MetroOps — Operations Control Center';
  }, [language]);

  React.useEffect(() => {
    document.body.classList.toggle('compact-density', compactDensity);
    localStorage.setItem('metroops-density', compactDensity ? 'compact' : 'comfortable');
  }, [compactDensity]);

  const refresh = React.useCallback(async (silent = false) => {
    if (!isLoggedIn) return;
    if (!silent) setLoading(true);
    try {
      const [dash, reportData, handlerData, queueData, routeData, classData] = await Promise.all([
        request('/dashboard'), request('/reports'), request('/handlers'), request('/queue'),
        request('/routing-rules'), request('/classification-rules')
      ]);
      setDashboard(dash);
      setReports(reportData);
      setHandlers(handlerData);
      setQueue(queueData);
      setRoutingRules(routeData);
      setClassificationRules(classData);
      setFeedEvents(reportData.slice(0, 10).map(report => ({
        id: `report-${report.id}`, report, type: report.current_status || 'Submitted',
        at: report.submitted_at
      })));
      setApiError('');
    } catch (error) {
      setApiError(error.message);
      if (!silent) push(`Network connection issue: ${error.message}`, 'error');
    } finally {
      setLoading(false);
    }
  }, [isLoggedIn, push]);

  React.useEffect(() => {
    if (!isLoggedIn) return undefined;
    refresh();
    const interval = window.setInterval(() => {
      setClock(new Date());
      if (!pausedFeed) refresh(true);
    }, 5000);
    return () => window.clearInterval(interval);
  }, [isLoggedIn, refresh, pausedFeed]);

  React.useEffect(() => {
    const onKey = event => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setSearchOpen(open => !open);
      }
      if (event.key === 'Escape') {
        setSearchOpen(false);
        setNotificationsOpen(false);
        setMobileMenu(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const goTo = React.useCallback(nextPage => {
    setPage(nextPage);
    setMobileMenu(false);
    setSearchOpen(false);
    setMobileSearch(false);
  }, []);

  function chooseDemo(key) {
    const selected = DEMO_USERS[key];
    setSelectedDemo(key);
    setEmail(selected.email);
    setPassword('••••••••');
    setLoginError('');
  }

  function enterDemo(event) {
    event.preventDefault();
    const match = Object.entries(DEMO_USERS).find(([, demo]) => demo.email.toLowerCase() === email.toLowerCase());
    if (!match) {
      setLoginError('Choose one of the demo profiles to enter the workspace.');
      return;
    }
    setPersona(match[0]);
    setSelectedDemo(match[0]);
    localStorage.setItem('metroops-persona', match[0]);
    setPage(match[0] === 'reporter' ? 'user' : 'overview');
    setLoginError('');
  }

  function signOut() {
    setPersona('');
    setSelectedDemo('');
    localStorage.removeItem('metroops-persona');
    setPassword('');
    setPage('overview');
  }

  const openReport = React.useCallback(async report => {
    setDrawerTab('Overview');
    setDrawerReport({ ...report, loading: true });
    try {
      const detail = await request(`/reports/${reportKey(report)}`);
      setDrawerReport(detail);
    } catch (error) {
      push(`Could not load report details: ${error.message}`, 'error');
      setDrawerReport(null);
    }
  }, [push]);

  const updateReportStatus = React.useCallback(async (report, status, remarks = '') => {
    try {
      await request(`/reports/${reportKey(report)}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status, remarks, updated_by: user.name })
      });
      push(`${report.report_id} updated to ${status}.`);
      setResolveReport(null);
      setResolveRemarks('');
      await refresh(true);
      if (drawerReport && reportKey(drawerReport) === reportKey(report)) openReport(report);
    } catch (error) {
      push(`Could not update report: ${error.message}`, 'error');
    }
  }, [drawerReport, openReport, push, refresh, user.name]);

  function openResolve(report) {
    setResolveReport(report);
    setResolveRemarks('');
    setModal('resolve');
  }

  async function submitResolution(event) {
    event.preventDefault();
    if (!resolveRemarks.trim()) return;
    await updateReportStatus(resolveReport, 'Resolved', resolveRemarks.trim());
    setModal('');
  }

  async function dispatchNext() {
    try {
      const result = await request('/queue/dispatch-next', { method: 'POST' });
      push(result.dispatched ? `${result.report_id} dispatched to ${result.handler?.name || 'responder'}.` : result.reason || 'No report dispatched.', result.dispatched ? 'success' : 'warning');
    } catch (error) {
      push(error.message, 'warning');
    }
    refresh(true);
  }

  async function changeAvailability(handler, availability) {
    setAvailabilityChange({ handler, availability });
    setModal('availability');
  }

  async function confirmAvailabilityChange() {
    if (!availabilityChange) return;
    try {
      await request(`/handlers/${availabilityChange.handler.id}`, { method: 'PATCH', body: JSON.stringify({ availability: availabilityChange.availability }) });
      push(`${availabilityChange.handler.name} marked ${availabilityChange.availability.toLowerCase()}.`);
      setModal('');
      setAvailabilityChange(null);
      refresh(true);
    } catch (error) {
      push(error.message, 'error');
    }
  }

  async function saveRouting(ruleId) {
    try {
      await request(`/routing-rules/${ruleId}`, { method: 'PATCH', body: JSON.stringify(routingDraft) });
      push('Routing rule saved.');
      setRoutingEdit(null);
      refresh(true);
    } catch (error) {
      push(`Could not save rule: ${error.message}`, 'error');
    }
  }

  function setFormValue(name, value) {
    const normalized = ['station_code', 'anomaly_code'].includes(name) ? value.toUpperCase() : value;
    setSubmitForm(previous => ({ ...previous, [name]: normalized }));
    setSubmitErrors(previous => ({ ...previous, [name]: '' }));
    if (name === 'station_code') setValidationCode(previous => ({ ...previous, station: normalized }));
    if (name === 'anomaly_code') setValidationCode(previous => ({ ...previous, anomaly: normalized }));
  }

  async function runLiveValidation() {
    if (!validationCode.station && !validationCode.anomaly) return;
    setValidationProgress(0);
    setValidationResults(null);
    const steps = [20, 45, 70, 100];
    for (const progress of steps) {
      await new Promise(resolve => window.setTimeout(resolve, 70));
      setValidationProgress(progress);
    }
    setValidationResults({
      station: validateCode(validationCode.station, 'station'),
      anomaly: validateCode(validationCode.anomaly, 'anomaly')
    });
  }

  React.useEffect(() => {
    if (page !== 'submit') return undefined;
    const timeout = window.setTimeout(runLiveValidation, 280);
    return () => window.clearTimeout(timeout);
  }, [validationCode, page]);

  async function submitReport(event) {
    event.preventDefault();
    const errors = {};
    for (const field of ['reporter_name', 'employee_id', 'station_code', 'anomaly_code', 'description']) {
      if (!submitForm[field].trim()) errors[field] = 'This field is required.';
    }
    const station = validateCode(submitForm.station_code, 'station');
    const anomaly = validateCode(submitForm.anomaly_code, 'anomaly');
    if (submitForm.station_code && !station.valid) errors.station_code = 'Enter a station code in STA + 2 letters + 3 digits format.';
    if (submitForm.anomaly_code && !anomaly.valid) errors.anomaly_code = 'Enter an anomaly code in A + 2 digits format.';
    setSubmitErrors(errors);
    if (Object.keys(errors).length) return;
    setSubmitBusy(true);
    try {
      const result = await request('/reports', { method: 'POST', body: JSON.stringify(submitForm) });
      setSubmittedResult(result);
      setSubmitForm(previous => ({ ...previous, station_code: '', anomaly_code: '', description: '', urgency: 'Medium' }));
      setValidationCode({ station: '', anomaly: '' });
      await refresh(true);
      push(`${result.report.report_id} received and routed.`);
    } catch (error) {
      setSubmitErrors({ form: error.message });
    } finally {
      setSubmitBusy(false);
    }
  }

  async function runTests() {
    setTestRunning(true);
    setTestResults(null);
    const tests = [
      ['Station code accepts STAEZ123', validateCode('STAEZ123', 'station').valid],
      ['Station code rejects incomplete STAEZ12', !validateCode('STAEZ12', 'station').valid],
      ['Anomaly code accepts A01', validateCode('A01', 'anomaly').valid],
      ['Anomaly code rejects B01', !validateCode('B01', 'anomaly').valid],
      ['Lowercase codes normalize before validation', validateCode('staez123', 'station').valid],
      ['Station DFA and regex results agree', validateCode('STAWA200', 'station').agreement],
    ];
    for (let index = 0; index < tests.length; index += 1) {
      await new Promise(resolve => window.setTimeout(resolve, 160));
      setValidationProgress(Math.round((index + 1) / tests.length * 100));
    }
    setTestResults(tests);
    setTestRunning(false);
    push(`${tests.filter(([, passed]) => passed).length} validation checks passed.`);
  }

  async function startDemoMode() {
    setDemoCaption('Malformed station identifier rejected by DFA and regex.');
    try {
      await request('/reports', { method: 'POST', body: JSON.stringify({
        reporter_name: user.name, employee_id: 'DEMO-OPS', station_code: 'STA--123',
        anomaly_code: 'A40', description: 'Demo validation case', urgency: 'High'
      }) });
    } catch (error) {
      if (error.status !== 422) {
        push(`Demo sequence could not validate the malformed sample: ${error.message}`, 'error');
        setDemoCaption('');
        return;
      }
    }
    await new Promise(resolve => window.setTimeout(resolve, 900));
    setDemoCaption('Valid medical report triggers the Central Emergency override.');
    try {
      const result = await request('/reports', { method: 'POST', body: JSON.stringify({
        reporter_name: user.name, employee_id: 'DEMO-OPS', station_code: 'STACM221',
        anomaly_code: 'A40', description: 'Demo medical response drill. Passenger requires assistance.',
        urgency: 'Emergency'
      }) });
      push(`Demo event ${result.report.report_id} added to the live network.`, 'warning');
      await refresh(true);
    } catch (error) {
      push(`Demo sequence failed: ${error.message}`, 'error');
    }
    window.setTimeout(() => setDemoCaption(''), 5000);
  }

  const filteredReports = React.useMemo(() => {
    const term = reportsQuery.trim().toLowerCase();
    let rows = reports.filter(report => {
      const textMatch = !term || [report.report_id, report.description, report.station_code, report.reporter_name, report.anomaly_code].some(value => String(value || '').toLowerCase().includes(term));
      const submittedAt = report.submitted_at ? new Date(report.submitted_at) : null;
      const afterFrom = !dateRange.from || submittedAt >= new Date(`${dateRange.from}T00:00:00`);
      const beforeTo = !dateRange.to || submittedAt <= new Date(`${dateRange.to}T23:59:59`);
      return textMatch && afterFrom && beforeTo
        && (!reportFilters.status || report.current_status === reportFilters.status)
        && (!reportFilters.category || report.category === reportFilters.category)
        && (!reportFilters.corridor || report.corridor === reportFilters.corridor)
        && (!reportFilters.priority || report.priority === reportFilters.priority)
        && (!stationFilter || report.station_code === stationFilter);
    });
    rows = [...rows].sort((a, b) => {
      const aValue = a[sortKey] || '';
      const bValue = b[sortKey] || '';
      return (String(aValue).localeCompare(String(bValue), undefined, { numeric: true }) * (sortDirection === 'asc' ? 1 : -1));
    });
    return rows;
  }, [reports, reportsQuery, reportFilters, sortKey, sortDirection, stationFilter, dateRange]);

  const assignedToMe = React.useMemo(() => reports.filter(report => {
    if (persona === 'handler') return report.assigned_handler_id === handlers.find(handler => handler.email === user.email)?.id;
    if (persona === 'reporter') return report.reporter_name === user.name;
    return true;
  }), [reports, handlers, persona, user.email, user.name]);

  const categoryData = React.useMemo(() => {
    const counts = {};
    reports.forEach(report => { const name = report.category || 'Review'; counts[name] = (counts[name] || 0) + 1; });
    return Object.entries(counts).map(([name, value]) => ({ name, value }));
  }, [reports]);
  const corridorData = React.useMemo(() => ['East', 'West', 'Central'].map(name => ({
    name, Open: reports.filter(report => report.corridor === name && !['Resolved', 'Rejected'].includes(report.current_status)).length,
    Total: reports.filter(report => report.corridor === name).length
  })), [reports]);
  const priorityData = React.useMemo(() => ['Critical', 'High', 'Medium', 'Low'].map(name => ({
    name, value: reports.filter(report => report.priority === name).length
  })), [reports]);
  const trendData = React.useMemo(() => {
    const result = [];
    for (let offset = 13; offset >= 0; offset -= 1) {
      const date = new Date();
      date.setDate(date.getDate() - offset);
      const key = date.toDateString();
      result.push({
        day: new Intl.DateTimeFormat(getLocale(localStorage.getItem('metroops-language') || 'en'), { weekday: 'short' }).format(date),
        reports: reports.filter(report => new Date(report.submitted_at).toDateString() === key).length
      });
    }
    return result;
  }, [reports]);

  const activeEmergencies = reports.filter(report => report.priority === 'Critical' && !['Resolved', 'Rejected'].includes(report.current_status));
  const latestSeen = reports[0]?.submitted_at || '';
  const unreadCount = reports.filter(report => report.submitted_at && report.submitted_at > notificationSeen).length;
  const currentHandler = handlers.find(handler => handler.email === user.email) || (persona === 'handler' ? handlers[0] : null);
  const currentWorkload = currentHandler?.current_workload || 0;
  const currentCapacity = currentHandler?.max_capacity || 1;
  const myHandlerReports = currentHandler ? reports.filter(report => report.assigned_handler_id === currentHandler.id) : [];
  const totalActiveQueue = queue.filter(item => item.queue_status === 'Waiting');

  function openNotifications() {
    setNotificationsOpen(open => !open);
    if (!notificationsOpen && latestSeen) {
      setNotificationSeen(latestSeen);
      localStorage.setItem('metroops-notifications-seen', latestSeen);
    }
  }

  const canAct = user.role !== 'Reporter';

  function changeLanguage(nextLanguage) {
    localStorage.setItem('metroops-language', nextLanguage);
    setLanguage(nextLanguage);
  }

  function languageSelector() {
    return <label className="language-switch-wrap"><Languages size={14} /><span className="sr-only">Language</span><select className="language-switch" aria-label="Language" value={language} onChange={event => changeLanguage(event.target.value)}>{LANGUAGES.map(item => <option key={item.code} value={item.code}>{item.nativeName}</option>)}</select></label>;
  }

  function renderLogin() {
    return (
      <main className="login-shell">
        <section className="login-visual">
          <div className="login-brand"><span className="metro-mark"><i /><i /><i /></span><span>METRO<span>OPS</span></span></div>
          <div className="login-copy"><Badge tone="teal">OPERATIONS CONTROL CENTER</Badge><h1>Every anomaly.<br /><span>Routed in seconds.</span></h1><p>One calm view of the network. The right signal, on the right desk, at the right moment.</p></div>
          <MetroNetworkIllustration />
          <div className="login-visual-foot"><span><i className="live-led" /> NETWORK SIMULATION ACTIVE</span><span>DEMO ENVIRONMENT · 24/7</span></div>
        </section>
        <section className="login-panel">
          <div className="login-card">
            <div className="login-language">{languageSelector()}</div>
            <p className="eyebrow">WELCOME BACK</p><h2>Sign in to MetroOps</h2><p className="login-hint">Use a demo profile to explore the control center.</p>
            <div className="demo-chips" aria-label="Select demo profile">{Object.entries(DEMO_USERS).map(([key, demo]) => (
              <button key={key} className={`demo-chip${selectedDemo === key ? ' selected' : ''}`} onClick={() => chooseDemo(key)} type="button"><span className="demo-avatar">{demo.initials}</span><span><strong>{demo.role}</strong><small>{demo.email}</small></span><ArrowRight size={14} /></button>
            ))}</div>
            <form onSubmit={enterDemo} className="login-form">
              <Input label="Email address" type="email" placeholder="name@metro.com" autoComplete="username" value={email} onChange={event => setEmail(event.target.value)} />
              <label className="ui-input-wrap"><span className="ui-label">Password</span><span className="password-wrap"><input className="ui-input" type={showPassword ? 'text' : 'password'} placeholder="Select a demo profile above" autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} /><button type="button" className="password-toggle" onClick={() => setShowPassword(value => !value)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? 'HIDE' : 'SHOW'}</button></span></label>
              {loginError && <p className="field-error" role="alert">{loginError}</p>}
              <Button variant="primary" className="login-submit" type="submit">Enter demo workspace <ArrowRight size={15} /></Button>
            </form>
            <div className="demo-note"><ShieldCheck size={14} /> Demo profiles only. Sign-in is simulated; do not enter production credentials.</div>
          </div>
          <div className="login-foot">METRO STATION ANOMALY REPORTER <span>BUILD 1.0 · LOCAL DEMO</span></div>
        </section>
      </main>
    );
  }

  function renderSidebar() {
    const nav = NAV_ITEMS.filter(item => item.roles.includes(user.role));
    return (
      <>
        <aside className={`sidebar${collapsed ? ' is-collapsed' : ''}${mobileMenu ? ' mobile-open' : ''}`}>
          <button className="sidebar-brand" onClick={() => goTo(user.role === 'Reporter' ? 'user' : 'overview')} title="MetroOps home">
            <span className="metro-mark"><i /><i /><i /></span>{!collapsed && <span className="brand-title">metro<span>ops</span><small>CONTROL CENTER</small></span>}
          </button>
          <div className="sidebar-section-label">{!collapsed && translate('Workspace', language).toUpperCase()}</div>
          <nav className="side-nav" aria-label={translate('Workspace', language)}>
            {nav.map(item => <button key={item.id} className={`side-link${page === item.id ? ' active' : ''}`} onClick={() => goTo(item.id)} title={collapsed ? translate(item.label, language) : undefined} aria-current={page === item.id ? 'page' : undefined}><item.icon size={18} strokeWidth={1.8} /><span>{translate(item.label, language)}</span>{item.id === 'reports' && <b className="nav-indicator">{reports.length}</b>}</button>)}
          </nav>
          <div className="sidebar-lower">
            {user.role === 'Admin' && <button className="demo-mode-button" onClick={startDemoMode}><Zap size={15} />{!collapsed && 'Run demo sequence'}</button>}
            <div className="sidebar-profile">
              <span className="profile-avatar">{user.initials}</span>
              {!collapsed && <span className="profile-text"><strong>{user.name}</strong><small>{user.role} · Demo session</small></span>}
              <button className="profile-exit" onClick={signOut} aria-label="Sign out of demo workspace" title="Sign out"><LogOut size={15} /></button>
            </div>
          </div>
        </aside>
        {mobileMenu && <button className="mobile-menu-scrim" aria-label="Close navigation" onClick={() => setMobileMenu(false)} />}
      </>
    );
  }

  function renderTopbar() {
    const currentItem = NAV_ITEMS.find(item => item.id === page);
    return (
      <header className="topbar">
        <div className="topbar-left"><Button variant="icon" className="mobile-nav-trigger" aria-label="Open menu" onClick={() => setMobileMenu(true)}><Menu size={19} /></Button><Button variant="icon" className="collapse-trigger" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} onClick={() => setCollapsed(value => !value)}><ChevronLeft size={17} /></Button><div className="page-breadcrumb"><span>{translate('Metro network', language)}</span><span className="crumb-divider">/</span><strong>{translate(currentItem?.label || 'Control Center', language)}</strong></div></div>
        <div className="topbar-right">
          {languageSelector()}
          <button className="command-search" onClick={() => { setSearchText(''); setPaletteIndex(0); setSearchOpen(true); }} aria-label="Open command search"><Search size={15} /><span>Search reports, stations…</span><kbd>Ctrl K</kbd></button>
          <div className="topbar-popover-wrap"><Button variant="icon" className="notification-trigger" aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ''}`} onClick={openNotifications}><Bell size={17} />{unreadCount > 0 && <span className="notification-dot">{Math.min(unreadCount, 9)}</span>}</Button>
            {notificationsOpen && <div className="notification-popover"><div className="popover-head"><strong>Network activity</strong><span>{unreadCount} new</span></div>{reports.slice(0, 5).map(report => <button key={report.id} className="notification-row" onClick={() => { setNotificationsOpen(false); openReport(report); }}><span className={`feed-symbol ${report.priority === 'Critical' ? 'feed-critical' : ''}`}><AlertTriangle size={14} /></span><span><strong>{report.report_id} · {report.category || 'Review required'}</strong><small>{report.description}</small><small>{formatDate(report.submitted_at)}</small></span></button>)}{!reports.length && <p className="popover-empty">No activity to show.</p>}</div>}
          </div>
          <div className={`system-pill${apiError ? ' system-degraded' : ''}`}><span className="live-led" />{apiError ? 'API attention' : 'Systems operational'}</div>
          <div className="live-clock"><span>{uiText('LOCAL TIME')}</span><strong>{clock.toLocaleTimeString(getLocale(language), { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</strong></div>
          <span className="role-chip">{user.role}</span>
          <Button variant="icon" aria-label={`Switch to ${theme === 'light' ? 'Night Ops' : 'light'} theme`} onClick={() => setTheme(value => value === 'light' ? 'night' : 'light')}>{theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}</Button>
        </div>
      </header>
    );
  }

  function renderMetric(label, value, icon, tone, note = 'Current reporting period') {
    const Icon = icon;
    return <Card className="stat-card" key={label}><div className={`stat-icon ${tone}`}><Icon size={17} /></div><div className="stat-meta"><span>{label}</span><strong>{loading ? <Skeleton className="stat-skeleton" /> : value}</strong><small><ArrowUpRight size={12} /> <b>Live</b> · {note}</small></div><Sparkline color={tone === 'critical' ? '#dc2626' : '#14b8a6'} /></Card>;
  }

  function renderMap() {
    const reportCounts = new Map(ROUTE_STOPS.map(stop => [stop.code, reports.filter(report => report.station_code === stop.code).length]));
    const openCounts = new Map(ROUTE_STOPS.map(stop => [stop.code, reports.filter(report => report.station_code === stop.code && !['Resolved', 'Rejected'].includes(report.current_status)).length]));
    return (
      <Card className="map-card">
        <div className="card-heading"><div><p className="eyebrow">NETWORK VIEW</p><h2>Metro network map</h2><p>Incident activity by station · illustrative, not live train positions</p></div><div className="map-legend"><span><i className="legend-east" />East</span><span><i className="legend-west" />West</span><span><i className="legend-central" />Central</span></div></div>
        <div className="network-map">
          <svg viewBox="0 0 430 365" role="img" aria-label="Illustrative map of East, West and Central metro corridors">
            <path d="M37 33 C77 38 86 55 120 58 S184 79 225 91 S286 115 326 126 S373 142 395 147" className="route-line route-east" />
            <path d="M37 209 C77 204 91 199 120 195 S183 183 225 178 S285 164 326 159 S374 153 395 147" className="route-line route-west" />
            <path d="M37 348 C73 336 91 328 120 319 S181 293 225 276 S285 255 326 238 S375 212 395 147" className="route-line route-central" />
            <text x="34" y="21" className="map-route-label">EAST CORRIDOR</text><text x="34" y="232" className="map-route-label">WEST CORRIDOR</text><text x="34" y="361" className="map-route-label">CENTRAL CORRIDOR</text>
            {ROUTE_STOPS.map(stop => {
              const open = openCounts.get(stop.code) || 0;
              const total = reportCounts.get(stop.code) || 0;
              const selected = stationFilter === stop.code;
              return <g key={stop.code} className="map-station" role="button" tabIndex="0" aria-label={`${stop.code}: ${open} open reports`} onClick={() => { setStationFilter(selected ? '' : stop.code); goTo('reports'); }} onKeyDown={event => event.key === 'Enter' && (setStationFilter(selected ? '' : stop.code), goTo('reports'))}>
                {reports.some(report => report.station_code === stop.code && report.priority === 'Critical' && !['Resolved', 'Rejected'].includes(report.current_status)) && <circle cx={stop.x} cy={stop.y} r="11" className="critical-ring" />}
                <circle cx={stop.x} cy={stop.y} r={selected ? 7 : 5.5} className={`station-dot station-${stop.corridor.toLowerCase()}${selected ? ' station-selected' : ''}`} />
                <text x={stop.x} y={stop.y - 13} className="station-code">{stop.zone}</text>
                {total > 0 && <g className="station-count"><circle cx={stop.x + 12} cy={stop.y - 10} r="8" /><text x={stop.x + 12} y={stop.y - 7}>{total}</text></g>}
                <title>{stop.code} · {open} open · {total} total reports</title>
              </g>;
            })}
            <g className="transfer-station"><circle cx="395" cy="147" r="8" /><circle cx="395" cy="147" r="3" /></g><text x="408" y="151" className="map-hub-label">HUB</text>
          </svg>
          <div className="map-map-corner"><MapPinned size={14} /> 9 response zones</div>
        </div>
        <div className="route-divider"><span>Illustrative network · station dots show report volume</span><span className="route-dots"><i /><i /><i /></span></div>
      </Card>
    );
  }

  function renderEmergencyPanel() {
    return (
      <Card className="emergency-card glass-surface">
        <div className="emergency-head"><div className="emergency-heading"><span className="emergency-icon"><Siren size={16} /></span><div><p className="eyebrow">PRIORITY RESPONSE</p><h2>Emergency command</h2></div></div><Badge tone={activeEmergencies.length ? 'critical' : 'resolved'} pulse={activeEmergencies.length > 0}>{activeEmergencies.length} ACTIVE</Badge></div>
        <div className="emergency-route"><span /><i /><span /><i /><span /><i /><span /></div>
        {activeEmergencies.length ? <div className="emergency-list">{activeEmergencies.slice(0, 4).map(report => <div key={report.id} className="emergency-item">
          <div className="emergency-item-top"><span className="mono emergency-id">{report.report_id}</span><span className="open-timer"><Clock3 size={12} />{timeSince(report.submitted_at)}</span></div>
          <strong>{report.description}</strong><small>{report.station_code} · {report.category || 'Manual review'}</small>
          <div className="emergency-item-bottom"><Badge tone="critical">Escalated to Central Emergency Control Room</Badge><Button size="sm" variant="ghost" onClick={() => openReport(report)}>Open <ArrowRight size={13} /></Button></div>
        </div>)}</div> : <div className="emergency-clear"><span><CheckCircle2 size={20} /></span><strong>No active emergencies</strong><p>Network is stable. Critical events appear here for immediate action.</p></div>}
        <div className="emergency-foot"><span><span className="live-led red-led" />{uiText('Live monitoring')}</span><span>{uiText('Updated')} {clock.toLocaleTimeString(getLocale(language), { hour: '2-digit', minute: '2-digit' })}</span></div>
      </Card>
    );
  }

  function renderFeed() {
    return <Card className="feed-card">
      <div className="card-heading compact-heading"><div><p className="eyebrow">REAL-TIME ACTIVITY</p><h2>Live operations feed</h2></div><Button variant="icon" size="sm" aria-label={pausedFeed ? 'Resume live feed' : 'Pause live feed'} onClick={() => setPausedFeed(value => !value)}>{pausedFeed ? <Play size={14} /> : <Pause size={14} />}</Button></div>
      <div className={`feed-state ${pausedFeed ? 'paused' : ''}`}><span className="live-led" />{pausedFeed ? 'FEED PAUSED' : 'POLLING EVERY 5 SEC'}</div>
      <div className="feed-list">{feedEvents.slice(0, 6).map(event => {
        const report = event.report;
        const Icon = report.priority === 'Critical' ? AlertTriangle : event.type === 'Resolved' ? CheckCircle2 : event.type === 'Assigned' ? Users : FilePlus2;
        return <button className="feed-event" key={event.id} onClick={() => openReport(report)}><span className={`feed-symbol${report.priority === 'Critical' ? ' feed-critical' : ''}`}><Icon size={14} /></span><span className="feed-event-copy"><span><strong>{report.report_id}</strong><span className="feed-separator">·</span>{report.current_status || 'Submitted'}</span><small>{report.description}</small><time>{formatDate(event.at)}</time></span></button>;
      })}{!feedEvents.length && <EmptyState title="All quiet on the network" description="New report activity will appear here as it comes in." icon={Activity} />}</div>
    </Card>;
  }

  function renderCharts() {
    return <Suspense fallback={<div className="chart-grid">{Array.from({ length: 4 }, (_, index) => <Card className="chart-card" key={index}><Skeleton className="skeleton-map" /></Card>)}</div>}>
      <ChartsPanel reportsCount={reports.length} categories={categoryData} corridors={corridorData} priorities={priorityData} trend={trendData} onExport={exportChart} />
    </Suspense>;
  }

  function renderDashboard() {
    const metrics = [
      ['Total', reports.length, FileCheck2, 'blue', 'All reports'],
      ['Pending', reports.filter(report => ['Submitted', 'Validated', 'Classified', 'Routed'].includes(report.current_status)).length, Clock3, 'amber', 'Awaiting action'],
      ['Assigned', reports.filter(report => report.current_status === 'Assigned').length, Users, 'orange', 'Responder assigned'],
      ['In progress', reports.filter(report => report.current_status === 'In Progress').length, Activity, 'cyan', 'Active response'],
      ['Resolved', reports.filter(report => report.current_status === 'Resolved').length, CheckCircle2, 'green', 'Closed incidents'],
      ['Critical', activeEmergencies.length, AlertOctagon, 'critical', 'Immediate attention'],
    ];
    const recentColumns = [
      { key: 'report_id', label: 'REPORT ID', render: row => <span className="mono id-link">{row.report_id}</span> },
      { key: 'station_code', label: 'STATION', render: row => <span className="mono">{row.station_code}</span> },
      { key: 'category', label: 'CATEGORY', render: row => row.category || 'Needs review' },
      { key: 'priority', label: 'PRIORITY', render: row => <PriorityBadge priority={row.priority} /> },
      { key: 'current_status', label: 'STATUS', render: row => <StatusBadge status={row.current_status} /> },
      { key: 'submitted_at', label: 'REPORTED', render: row => <span className="mono subdued">{formatDate(row.submitted_at)}</span> },
    ];
    const recentReports = [...reports].sort((a, b) => new Date(b.submitted_at) - new Date(a.submitted_at)).slice(0, 7);
    return <div className="page-stack">
      <div className="page-title-row"><div><p className="eyebrow">FRIDAY · NETWORK OPERATIONS</p><h1>Good {clock.getHours() < 12 ? 'morning' : clock.getHours() < 17 ? 'afternoon' : 'evening'}, {user.name.split(' ')[0]}.</h1><p>Network status is stable. Here is the current operating picture.</p></div><div className="heading-actions"><span className="updated-note"><span className="live-led" /> Live data · refreshed 5s</span><Button variant="primary" onClick={() => goTo('submit')}><FilePlus2 size={16} /> New report</Button></div></div>
      <div className="stat-grid">{metrics.map(metric => renderMetric(...metric))}</div>
      <div className="hero-grid">{renderMap()}{renderEmergencyPanel()}</div>
      {renderCharts()}
      <div className="bottom-grid"><Card className="table-card"><div className="card-heading"><div><p className="eyebrow">LATEST SIGNALS</p><h2>Recent anomaly reports</h2><p>Click a row to inspect the routing and status history.</p></div><Button variant="ghost" onClick={() => goTo('reports')}>All reports <ArrowRight size={14} /></Button></div><Table columns={recentColumns} rows={recentReports} onRowClick={openReport} empty={<EmptyState title="No reports in the network" description="Submit an anomaly to see it move through the response workflow." icon={TrainFront} action={<Button variant="primary" size="sm" onClick={() => goTo('submit')}>Submit report</Button>} />} /></Card>{renderFeed()}</div>
      {user.role === 'Handler' && renderHandlerKanban()}
      {demoCaption && <div className="demo-caption"><span className="live-led red-led" /><strong>DEMO SEQUENCE</strong><span>{demoCaption}</span><Button variant="icon" size="sm" aria-label="Dismiss demo caption" onClick={() => setDemoCaption('')}><X size={14} /></Button></div>}
    </div>;
  }

  function renderReportsPage() {
    const columns = [
      { key: 'report_id', label: sortableLabel('Report ID', 'report_id'), render: row => <span className="mono id-link">{row.report_id}</span> },
      { key: 'station_code', label: sortableLabel('Station', 'station_code'), render: row => <span className="mono">{row.station_code}</span> },
      { key: 'anomaly_code', label: 'ANOMALY', render: row => <span className="mono">{row.anomaly_code}</span> },
      { key: 'category', label: 'CATEGORY', render: row => row.category || 'Needs review' },
      { key: 'corridor', label: 'CORRIDOR', render: row => <span className={`corridor-chip corridor-${String(row.corridor || 'unknown').toLowerCase()}`}><i />{row.corridor || 'Review'}</span> },
      { key: 'priority', label: 'PRIORITY', render: row => <PriorityBadge priority={row.priority} /> },
      { key: 'current_status', label: 'STATUS', render: row => <StatusBadge status={row.current_status} /> },
      { key: 'submitted_at', label: sortableLabel('SUBMITTED', 'submitted_at'), render: row => <span className="mono subdued">{formatDate(row.submitted_at)}</span> },
    ];
    function filter(label, key, values) {
      return <label className="filter-select"><span>{uiText(label)}</span><select value={reportFilters[key]} onChange={event => { setReportFilters(previous => ({ ...previous, [key]: event.target.value })); setPageIndex(0); }}><option value="">{uiText('All')}</option>{values.map(value => <option key={value} value={value}>{uiText(value)}</option>)}</select></label>;
    }
    const activeFilters = Object.entries(reportFilters).filter(([, value]) => value);
    if (dateRange.from) activeFilters.push(['from', dateRange.from]);
    if (dateRange.to) activeFilters.push(['to', dateRange.to]);
    const pageRows = filteredReports.slice(pageIndex * pageSize, (pageIndex + 1) * pageSize);
    function exportCsv() {
      const fields = ['report_id', 'station_code', 'anomaly_code', 'category', 'corridor', 'priority', 'current_status', 'reporter_name', 'submitted_at'];
      const csv = [fields.join(','), ...filteredReports.map(report => fields.map(field => `"${String(report[field] ?? '').replaceAll('"', '""')}"`).join(','))].join('\r\n');
      downloadFile(csv, 'metroops-reports.csv', 'text/csv');
      push(`Exported ${filteredReports.length} reports.`);
    }
    return <div className="page-stack">
      <PageHeader eyebrow="INCIDENT MANAGEMENT" title="Anomaly reports" description="A single, sortable record of every signal in the network." action={<Button variant="primary" onClick={() => goTo('submit')}><FilePlus2 size={16} /> Submit anomaly</Button>} />
      {stationFilter && <div className="station-filter-banner"><MapPinned size={15} /> Map filter: <strong>{stationFilter}</strong><button onClick={() => setStationFilter('')} aria-label="Clear station filter"><X size={14} /></button></div>}
      <Card className="reports-page-card"><div className="filter-toolbar">
        <label className="search-input"><Search size={15} /><input placeholder="Search ID, station, reporter or description…" value={reportsQuery} onChange={event => { setReportsQuery(event.target.value); setPageIndex(0); }} /><kbd>⌘ F</kbd></label>
        <div className="filter-options">{filter('STATUS', 'status', ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved', 'Rejected'])}{filter('CATEGORY', 'category', ['Safety', 'Technical', 'Crowd', 'Cleanliness', 'Medical', 'Unknown'])}{filter('CORRIDOR', 'corridor', ['East', 'West', 'Central'])}{filter('PRIORITY', 'priority', ['Critical', 'High', 'Medium', 'Low'])}<label className="date-filter" title="Start date"><span>FROM</span><input type="date" aria-label="Filter reports from date" value={dateRange.from} onChange={event => { setDateRange(previous => ({ ...previous, from: event.target.value })); setPageIndex(0); }} /></label><label className="date-filter" title="End date"><span>TO</span><input type="date" aria-label="Filter reports to date" value={dateRange.to} onChange={event => { setDateRange(previous => ({ ...previous, to: event.target.value })); setPageIndex(0); }} /></label><Button variant="secondary" size="sm" onClick={exportCsv}><Download size={14} /> CSV</Button></div>
      </div>
      {activeFilters.length > 0 && <div className="active-filter-row">{activeFilters.map(([key, value]) => <button className="filter-chip" key={key} onClick={() => key === 'from' || key === 'to' ? setDateRange(previous => ({ ...previous, [key]: '' })) : setReportFilters(previous => ({ ...previous, [key]: '' }))}>{key}: {value}<X size={12} /></button>)}<button className="clear-filters" onClick={() => { setReportsQuery(''); setReportFilters({ status: '', category: '', corridor: '', priority: '' }); setDateRange({ from: '', to: '' }); }}>Clear all</button></div>}
      <Table columns={columns} rows={pageRows} onRowClick={openReport} empty={<EmptyState title="No reports match your filters" description="Try clearing filters or searching for another station or report ID." icon={Filter} action={<Button variant="ghost" size="sm" onClick={() => { setReportsQuery(''); setReportFilters({ status: '', category: '', corridor: '', priority: '' }); }}>Clear filters</Button>} />} />
      <div className="table-footer"><span>Showing <strong>{filteredReports.length ? pageIndex * pageSize + 1 : 0}–{Math.min((pageIndex + 1) * pageSize, filteredReports.length)}</strong> of <strong>{filteredReports.length}</strong> reports</span><div><Button size="sm" variant="secondary" disabled={pageIndex === 0} aria-label="Previous page" onClick={() => setPageIndex(index => Math.max(0, index - 1))}><ChevronLeft size={15} /></Button><span>Page {pageIndex + 1} of {Math.max(1, Math.ceil(filteredReports.length / pageSize))}</span><Button size="sm" variant="secondary" disabled={(pageIndex + 1) * pageSize >= filteredReports.length} aria-label="Next page" onClick={() => setPageIndex(index => index + 1)}><ChevronRight size={15} /></Button></div></div>
      </Card>
    </div>;
  }

  function renderSubmitPage() {
    const station = validateCode(submitForm.station_code, 'station');
    const anomaly = validateCode(submitForm.anomaly_code, 'anomaly');
    const currentStage = submittedResult ? 5 : submitForm.description ? 2 : submitForm.station_code ? 1 : 0;
    return <div className="page-stack">
      <PageHeader eyebrow="FIELD REPORTING" title="Submit anomaly" description="Identifiers are validated before classification and routing." />
      {submittedResult ? <SubmissionResult result={submittedResult} onView={() => openReport(submittedResult.report)} onAnother={() => setSubmittedResult(null)} /> :
      <div className="submit-layout">
        <Card className="submit-form-card"><div className="card-heading"><div><p className="eyebrow">NEW NETWORK EVENT</p><h2>Report an anomaly</h2><p>Required fields are marked with an asterisk.</p></div><Badge tone="teal"><Radio size={11} /> LIVE VALIDATION</Badge></div>
          <form onSubmit={submitReport} noValidate>
            <div className="form-grid">
              <Input label="Reporter name *" placeholder="Your full name" value={submitForm.reporter_name} error={submitErrors.reporter_name} onChange={event => setFormValue('reporter_name', event.target.value)} />
              <Input label="Employee ID *" placeholder="EMP-1042" value={submitForm.employee_id} error={submitErrors.employee_id} onChange={event => setFormValue('employee_id', event.target.value)} />
              <div className="code-field"><Input className="mono-field" label="Station code *" placeholder="STAEZ123" maxLength={8} value={submitForm.station_code} error={submitErrors.station_code} onChange={event => setFormValue('station_code', event.target.value)} /><ValidationChip validation={submitForm.station_code ? station : null} /></div>
              <div className="code-field"><Input className="mono-field" label="Anomaly code *" placeholder="A01" maxLength={3} value={submitForm.anomaly_code} error={submitErrors.anomaly_code} onChange={event => setFormValue('anomaly_code', event.target.value)} /><ValidationChip validation={submitForm.anomaly_code ? anomaly : null} /></div>
              <div className="urgency-field"><span className="ui-label">Urgency</span><div className="urgency-control">{['Low', 'Medium', 'High', 'Emergency'].map(level => <button key={level} type="button" className={`urgency-option urgency-${level.toLowerCase()}${submitForm.urgency === level ? ' selected' : ''}`} onClick={() => setFormValue('urgency', level)}>{level}</button>)}</div></div>
              <label className="ui-input-wrap description-field"><span className="ui-label">What happened? *</span><textarea className={`ui-input description-input${submitErrors.description ? ' has-error' : ''}`} maxLength={600} rows={5} value={submitForm.description} placeholder="Describe the incident, exact location and immediate risks…" onChange={event => setFormValue('description', event.target.value)} /><span className="character-count">{submitErrors.description || `${submitForm.description.length} / 600`}</span></label>
            </div>
            {submitErrors.form && <div className="form-error-banner"><AlertTriangle size={15} />{submitErrors.form}</div>}
            <div className="form-actions"><span><ShieldCheck size={14} /> DFA + regex cross-validation enabled</span><Button variant="primary" type="submit" disabled={submitBusy}>{submitBusy ? <><span className="button-spinner" /> Routing report…</> : <>Validate & route <ArrowRight size={15} /></>}</Button></div>
          </form>
        </Card>
        <div className="submit-aside"><Card className="preview-card"><div className="card-heading compact-heading"><div><p className="eyebrow">LIVE PREVIEW</p><h2>Routing pipeline</h2></div><span className="preview-live"><i className="live-led" /> PREVIEW</span></div><SmartRoutingPipeline category={classifyPreview(submitForm.anomaly_code)} stage={currentStage} />
          <div className="preview-summary"><span className="preview-id mono">RPT-NEW</span><div><strong>{submitForm.description || 'Incident description preview'}</strong><small>{submitForm.station_code || 'STATION CODE'} · {submitForm.anomaly_code || 'ANOMALY CODE'}</small></div></div>
          <div className="preview-route"><Route size={14} /><span>Expected control room</span><strong>{classifyPreview(submitForm.anomaly_code) === 'Medical' ? 'Central Emergency Control' : 'Assigned after classification'}</strong></div>
        </Card>
        <Card className="helper-card"><p className="eyebrow">QUICK REFERENCE</p><h3>Code formats</h3><div className="helper-code"><span>STATION</span><code>STA + 2 letters + 3 digits</code><small>Example: STAEZ123</small></div><div className="helper-code"><span>ANOMALY</span><code>A + 2 digits</code><small>A01–A49 · A90 generic</small></div><p className="helper-note"><AlertTriangle size={13} /> Medical anomalies route to Central Emergency Control.</p></Card></div>
      </div>}
    </div>;
  }

  function renderUserDashboard() {
    const myReports = assignedToMe;
    const resolved = myReports.filter(report => report.current_status === 'Resolved').length;
    return <div className="page-stack"><PageHeader eyebrow="REPORTER WORKSPACE" title={`Welcome, ${user.name.split(' ')[0]}`} description="Follow your submitted reports from validation through resolution." action={<Button variant="primary" onClick={() => goTo('submit')}><FilePlus2 size={16} /> New anomaly</Button>} />
      <div className="user-metrics"><SmallStat label="My reports" value={myReports.length} icon={FileCheck2} /><SmallStat label="In review" value={myReports.filter(report => !['Resolved', 'Rejected'].includes(report.current_status)).length} icon={Clock3} /><SmallStat label="Resolved" value={resolved} icon={CheckCircle2} /><SmallStat label="Needs follow-up" value={myReports.filter(report => report.needs_manual_review).length} icon={AlertTriangle} /></div>
      <Card className="lookup-card"><div><p className="eyebrow">QUICK LOOKUP</p><h2>Find a report by ID</h2><p>Enter the report reference from your confirmation.</p></div><form onSubmit={event => { event.preventDefault(); const report = reports.find(item => item.report_id.toLowerCase() === event.currentTarget.elements.reportId.value.trim().toLowerCase()); report ? openReport(report) : push('No report found with that ID.', 'warning'); }}><input name="reportId" className="ui-input mono" placeholder="RPT-0045" aria-label="Report ID to find" /><Button variant="primary">Open report <ArrowRight size={14} /></Button></form></Card>
      <div className="section-title"><div><p className="eyebrow">PERSONAL ACTIVITY</p><h2>Your submitted reports</h2></div><span>{myReports.length} total</span></div>
      {myReports.length ? <div className="user-report-list">{myReports.map(report => <button key={report.id} className="user-report-card" onClick={() => openReport(report)}><div className="user-report-top"><span className="mono id-link">{report.report_id}</span><StatusBadge status={report.current_status} /></div><strong>{report.description}</strong><div className="user-report-meta"><span className="mono">{report.station_code}</span><PriorityBadge priority={report.priority} /><time>{formatDate(report.submitted_at)}</time></div><MiniTimeline status={report.current_status} /></button>)}</div> : <Card><EmptyState title="No reports yet" description="Submit an anomaly and follow its status here." icon={TrainFront} action={<Button variant="primary" onClick={() => goTo('submit')}>Submit an anomaly</Button>} /></Card>}
    </div>;
  }

  function renderDispatchPage() {
    const queueColumns = [
      { key: 'priority_order', label: 'ORDER', render: (row, index) => <span className="queue-number">{index + 1}</span> },
      { key: 'report', label: 'REPORT', render: row => <span className="mono id-link">{row.report?.report_id || `#${row.report_id}`}</span> },
      { key: 'description', label: 'INCIDENT', render: row => <span className="cell-description">{row.report?.description || row.reason}</span> },
      { key: 'station', label: 'STATION', render: row => <span className="mono">{row.report?.station_code || '—'}</span> },
      { key: 'priority', label: 'PRIORITY', render: row => <PriorityBadge priority={row.report?.priority} /> },
      { key: 'queue_status', label: 'QUEUE STATUS', render: row => <StatusBadge status={row.queue_status} /> },
      { key: 'queued_at', label: 'WAITING SINCE', render: row => <span className="mono subdued">{formatDate(row.queued_at)}</span> },
    ];
    return <div className="page-stack"><PageHeader eyebrow="PRIORITY RESPONSE" title="Dispatch queue" description="Priority-ordered reports awaiting assignment to a response handler." action={<Button variant="primary" onClick={dispatchNext} disabled={!totalActiveQueue.length}><Radio size={15} /> Dispatch next</Button>} />
      <div className="kpi-strip"><SmallStat label="Waiting dispatch" value={totalActiveQueue.length} icon={Clock3} /><SmallStat label="Critical in queue" value={totalActiveQueue.filter(item => item.report?.priority === 'Critical').length} icon={AlertOctagon} /><SmallStat label="Available handlers" value={handlers.filter(handler => handler.availability === 'Available' && handler.current_workload < handler.max_capacity).length} icon={Users} /></div>
      <Card className="table-card"><div className="card-heading"><div><p className="eyebrow">PRIORITY ORDER · CRITICAL FIRST</p><h2>Waiting reports</h2><p>Earlier submissions are prioritized within the same level.</p></div><Button variant="secondary" onClick={() => refresh()}><RefreshCw size={14} /> Refresh queue</Button></div><Table columns={queueColumns} rows={queue.filter(item => item.queue_status === 'Waiting')} onRowClick={item => item.report && openReport(item.report)} empty={<EmptyState title="Dispatch queue clear" description="New escalated reports will appear here automatically." icon={CheckCircle2} />} /></Card>
      {user.role === 'Handler' && renderHandlerKanban()}
    </div>;
  }

  function renderHandlerKanban() {
    const groups = ['Assigned', 'In Progress', 'Resolved'];
    return <div className="handler-dashboard-block"><div className="section-title"><div><p className="eyebrow">YOUR WORKLOAD</p><h2>Handler workboard</h2></div><Badge tone={currentHandler?.availability === 'Available' ? 'resolved' : 'pending'}>{currentHandler?.availability || 'Unavailable'}</Badge></div>
      {currentHandler && <Card className="handler-self-card"><div className="handler-self-gauge"><div className="radial-gauge" style={{ '--gauge-angle': `${Math.min(100, currentWorkload / currentCapacity * 100) * 3.6}deg`, '--gauge-tone': currentWorkload >= currentCapacity * .85 ? 'var(--critical)' : 'var(--teal)' }}><span>{currentWorkload}<small>/{currentCapacity}</small></span></div><div><p className="eyebrow">ASSIGNMENT CAPACITY</p><strong>{currentWorkload} of {currentCapacity} active assignments</strong><small>Workload updates when incidents are assigned or resolved.</small></div></div><label className="availability-control"><span>Availability</span><select value={currentHandler.availability} onChange={event => changeAvailability(currentHandler, event.target.value)}><option>Available</option><option>Busy</option><option>Unavailable</option></select></label></Card>}
      <div className="workboard-grid">{groups.map(status => {
        const rows = myHandlerReports.filter(report => report.current_status === status);
        return <Card key={status} className="kanban-column"><div className="kanban-heading"><StatusBadge status={status} /><span>{rows.length}</span></div>{rows.map(report => <button className="kanban-report" key={report.id} onClick={() => openReport(report)}><span className="mono">{report.report_id}</span><strong>{report.description}</strong><small>{report.station_code}</small><div className="kanban-actions">{status === 'Assigned' && <Button size="sm" variant="secondary" onClick={event => { event.stopPropagation(); updateReportStatus(report, 'In Progress'); }}>Start response</Button>}{status === 'In Progress' && <Button size="sm" variant="primary" onClick={event => { event.stopPropagation(); openResolve(report); }}>Resolve</Button>}</div></button>)}{!rows.length && <EmptyState title="No reports" description={`Nothing ${status.toLowerCase()} right now.`} icon={CheckCircle2} />}</Card>;
      })}</div>
    </div>;
  }

  function renderTeamPage() {
    const counts = ['Available', 'Busy', 'Unavailable'].map(status => [status, handlers.filter(handler => handler.availability === status).length]);
    const capacity = handlers.reduce((sum, handler) => sum + handler.max_capacity, 0);
    const workload = handlers.reduce((sum, handler) => sum + handler.current_workload, 0);
    return <div className="page-stack"><PageHeader eyebrow="PEOPLE & CAPACITY" title="Response team" description="Availability, corridor assignments and current responder utilization." />
      <div className="kpi-strip">{counts.map(([label, value]) => <SmallStat key={label} label={`${label} handlers`} value={value} icon={Users} />)}<SmallStat label="Network utilization" value={`${capacity ? Math.round(workload / capacity * 100) : 0}%`} icon={Gauge} /><SmallStat label="Open capacity" value={Math.max(0, capacity - workload)} icon={Activity} /></div>
      <div className="team-card-grid">{handlers.map(handler => <HandlerCard key={handler.id} handler={handler} onAvailability={changeAvailability} />)}</div>
    </div>;
  }

  function renderRoutingPage() {
    const activeQueue = queue.filter(item => item.queue_status === 'Waiting');
    const totalCapacity = handlers.reduce((sum, handler) => sum + handler.max_capacity, 0);
    const workload = handlers.reduce((sum, handler) => sum + handler.current_workload, 0);
    return <div className="page-stack"><PageHeader eyebrow="NETWORK CONFIGURATION" title="Routing management" description="Control handler availability, inspect the queue and maintain routing priorities." action={<Button variant="secondary" onClick={() => refresh()}><RefreshCw size={14} /> Refresh</Button>} />
      <div className="kpi-strip routing-kpis"><SmallStat label="Available handlers" value={handlers.filter(handler => handler.availability === 'Available').length} icon={CheckCircle2} /><SmallStat label="Busy" value={handlers.filter(handler => handler.availability === 'Busy').length} icon={Activity} /><SmallStat label="Unavailable" value={handlers.filter(handler => handler.availability === 'Unavailable').length} icon={Circle} /><SmallStat label="Utilization" value={`${totalCapacity ? Math.round(workload / totalCapacity * 100) : 0}%`} icon={Gauge} /><SmallStat label="Queued" value={activeQueue.length} icon={Clock3} /><SmallStat label="Backup routes" value={routingRules.filter(rule => rule.backup_handler).length} icon={Route} /><SmallStat label="Escalated" value={activeQueue.length} icon={AlertTriangle} /></div>
      <Card className="routing-flow-card"><div className="card-heading"><div><p className="eyebrow">DECISION PIPELINE</p><h2>Smart routing flow</h2><p>Medical anomalies bypass corridor assignment and route to Central Emergency Control.</p></div><Badge tone="teal"><Activity size={11} /> Active rules</Badge></div><SmartRoutingPipeline category="Safety" stage={5} /><div className="route-medical-branch"><span className="branch-start" /><span className="branch-line" /><Badge tone="critical">MEDICAL OVERRIDE</Badge><span className="branch-line" /><strong>Central Emergency Control Room</strong><span className="branch-end" /></div></Card>
      <div className="routing-columns">      <Card className="table-card"><div className="card-heading"><div><p className="eyebrow">RULES · {routingRules.length}</p><h2>Routing matrix</h2><p>Inline edit to change primary and backup handlers.</p></div></div><div className="table-scroll"><table className="ui-table"><thead><tr><th>ZONE</th><th>CORRIDOR</th><th>CATEGORY</th><th>CONTROL ROOM</th><th>PRIMARY</th><th>BACKUP</th><th /></tr></thead><tbody>{routingRules.slice(0, 24).map(rule => <tr key={rule.id}><td data-label="Zone" className="mono">{rule.zone_prefix}</td><td data-label="Corridor">{rule.corridor}</td><td data-label="Category">{rule.category}</td><td data-label="Control room">{rule.control_room}</td>{routingEdit === rule.id ? <>
        <td data-label="Primary"><select className="inline-select" value={routingDraft.primary_handler_id ?? ''} onChange={event => setRoutingDraft(previous => ({ ...previous, primary_handler_id: event.target.value || null }))}><option value="">Unassigned</option>{handlers.map(handler => <option value={handler.id} key={handler.id}>{handler.name}</option>)}</select></td>
        <td data-label="Backup"><select className="inline-select" value={routingDraft.backup_handler_id ?? ''} onChange={event => setRoutingDraft(previous => ({ ...previous, backup_handler_id: event.target.value || null }))}><option value="">None</option>{handlers.map(handler => <option value={handler.id} key={handler.id}>{handler.name}</option>)}</select></td>
        <td data-label="Actions" className="edit-actions"><Button size="sm" variant="primary" aria-label="Save routing edit" onClick={() => saveRouting(rule.id)}><Check size={13} /></Button><Button size="sm" variant="ghost" aria-label="Cancel routing edit" onClick={() => setRoutingEdit(null)}><X size={13} /></Button></td>
      </> : <>
        <td data-label="Primary">{rule.primary_handler || '—'}</td><td data-label="Backup">{rule.backup_handler || '—'}</td><td data-label="Actions"><Button size="sm" variant="ghost" aria-label={`Edit ${rule.zone_prefix} ${rule.category} routing`} onClick={() => { setRoutingEdit(rule.id); setRoutingDraft({ primary_handler_id: rule.primary_handler_id, backup_handler_id: rule.backup_handler_id }); }}><MoreHorizontal size={15} /></Button></td>
      </>}</tr>)}</tbody></table></div></Card>
      <Card className="table-card queue-inspector"><div className="card-heading"><div><p className="eyebrow">MANUAL ASSIGNMENT</p><h2>Queue inspector</h2><p>Dispatch blocked reports after restoring responder capacity.</p></div><Button variant="primary" size="sm" onClick={dispatchNext} disabled={!activeQueue.length}>Dispatch next</Button></div>{activeQueue.slice(0, 7).map((item, index) => <button className="queue-inspector-item" key={item.id} onClick={() => item.report && openReport(item.report)}><span className="queue-number">{index + 1}</span><span className="mono id-link">{item.report?.report_id}</span><span className="queue-item-description">{item.report?.description}</span><PriorityBadge priority={item.report?.priority} /></button>)}{!activeQueue.length && <EmptyState title="No escalated reports" description="Queue is clear and all reports have an assignment path." icon={CheckCircle2} />}</Card></div>
      <div className="section-title"><div><p className="eyebrow">RESPONDER CAPACITY</p><h2>Team availability</h2></div><Button variant="ghost" onClick={() => goTo('team')}>Manage team <ArrowRight size={13} /></Button></div><div className="team-card-grid compact-team-grid">{handlers.slice(0, 6).map(handler => <HandlerCard key={handler.id} handler={handler} onAvailability={changeAvailability} compact />)}</div>
    </div>;
  }

  function renderAnalyticsPage() {
    const latestReportDate = reports.reduce((latest, report) => {
      const value = new Date(report.submitted_at);
      return Number.isNaN(value.getTime()) ? latest : (value > latest ? value : latest);
    }, new Date(0));
    const periodDays = analyticsPeriod === 'all' ? null : Number(analyticsPeriod);
    const periodStart = periodDays ? new Date(latestReportDate.getTime() - periodDays * 24 * 60 * 60 * 1000) : null;
    const periodReports = periodStart
      ? reports.filter(report => new Date(report.submitted_at) >= periodStart)
      : reports;
    const resolutionHours = periodReports.filter(report => report.resolved_at && report.submitted_at).map(report => (new Date(report.resolved_at) - new Date(report.submitted_at)) / 3600000);
    const avgResolution = resolutionHours.length ? (resolutionHours.reduce((sum, value) => sum + value, 0) / resolutionHours.length).toFixed(1) : '—';
    const openInPeriod = periodReports.filter(report => !['Resolved', 'Rejected'].includes(report.current_status)).length;
    const resolvedInPeriod = periodReports.filter(report => report.current_status === 'Resolved').length;
    const criticalInPeriod = periodReports.filter(report => report.priority === 'Critical').length;
    const resolutionRate = periodReports.length ? Math.round((resolvedInPeriod / periodReports.length) * 100) : 0;
    const workloadData = handlers.map(handler => ({ name: handler.name.split(' ')[0], corridor: handler.corridor, assigned: handler.current_workload, capacity: handler.max_capacity }));
    const corridorComparison = ['East', 'West', 'Central'].map(name => {
      const items = periodReports.filter(report => report.corridor === name);
      const open = items.filter(report => !['Resolved', 'Rejected'].includes(report.current_status)).length;
      const resolved = items.filter(report => report.current_status === 'Resolved').length;
      return { name, total: items.length, open, resolved, share: periodReports.length ? Math.round((items.length / periodReports.length) * 100) : 0 };
    });
    const statusComparison = ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved'].map(name => ({
      name,
      value: periodReports.filter(report => report.current_status === name).length
    }));
    const maxStatus = Math.max(...statusComparison.map(item => item.value), 1);
    const categoryComparison = Object.entries(periodReports.reduce((groups, report) => {
      const name = report.category || 'Review';
      groups[name] = (groups[name] || 0) + 1;
      return groups;
    }, {})).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);

    return <div className="page-stack"><PageHeader eyebrow="OPERATIONAL INTELLIGENCE" title="Network analytics" description="Compare incident patterns, corridor pressure and response performance across the network." action={<Button variant="secondary" onClick={() => print()}><Printer size={15} /> Print report</Button>} />
      <div className="analytics-filter sticky-filters"><span><SlidersHorizontal size={15} /> REPORT PERIOD</span><select aria-label="Analytics reporting period" value={analyticsPeriod} onChange={event => setAnalyticsPeriod(event.target.value)}><option value="14">Last 14 days</option><option value="30">Last 30 days</option><option value="all">All available data</option></select><Badge tone="teal">Live network data</Badge></div>
      <div className="analytics-kpi-grid">
        <Card className="analytics-kpi"><span className="analytics-kpi-icon"><FileCheck2 size={16} /></span><div><p>Period reports</p><strong>{periodReports.length}</strong><small>{openInPeriod} currently open</small></div></Card>
        <Card className="analytics-kpi"><span className="analytics-kpi-icon critical"><AlertOctagon size={16} /></span><div><p>Critical volume</p><strong>{criticalInPeriod}</strong><small>{activeEmergencies.length} active now</small></div></Card>
        <Card className="analytics-kpi"><span className="analytics-kpi-icon green"><CheckCircle2 size={16} /></span><div><p>Resolution rate</p><strong>{resolutionRate}%</strong><small>{resolvedInPeriod} resolved in period</small></div></Card>
        <Card className="analytics-kpi"><span className="analytics-kpi-icon cyan"><Clock3 size={16} /></span><div><p>Average resolution</p><strong>{avgResolution}</strong><small>{avgResolution === '—' ? 'No timing data' : 'hours per incident'}</small></div></Card>
      </div>
      <div className="analytics-lead-grid"><Card className="resolution-card"><div className="card-heading compact-heading"><div><p className="eyebrow">PERFORMANCE SIGNAL</p><h2>Resolution performance</h2></div><Gauge size={18} /></div><div className="resolution-number"><strong>{resolutionRate}%</strong><span>of period incidents resolved</span></div><div className="resolution-progress"><i style={{ width: `${resolutionRate}%` }} /></div><div className="resolution-trend"><span>{resolvedInPeriod} resolved</span><span>{openInPeriod} open</span></div></Card>
        <Card className="analytics-highlights"><div className="card-heading compact-heading"><div><p className="eyebrow">CURRENT NETWORK SIGNAL</p><h2>Live conditions</h2></div><Radio size={18} /></div><div className="highlight-row"><span><AlertOctagon size={15} />Critical incidents</span><strong>{activeEmergencies.length}</strong></div><div className="highlight-row"><span><Clock3 size={15} />Waiting queue</span><strong>{queue.filter(item => item.queue_status === 'Waiting').length}</strong></div><div className="highlight-row"><span><Users size={15} />Available responders</span><strong>{handlers.filter(handler => handler.availability === 'Available').length}</strong></div></Card></div>
      {renderCharts()}
      <div className="analytics-comparison-grid">
        <Card className="comparison-card"><div className="card-heading"><div><p className="eyebrow">CORRIDOR COMPARISON</p><h2>Network pressure</h2></div><Route size={18} /></div><div className="corridor-comparison">{corridorComparison.map(corridor => <div className="corridor-comparison-row" key={corridor.name}><div><strong>{corridor.name}</strong><span>{corridor.open} open · {corridor.resolved} resolved</span></div><div className="corridor-comparison-track"><i style={{ width: `${corridor.share}%` }} /></div><b>{corridor.share}%</b></div>)}</div></Card>
        <Card className="comparison-card"><div className="card-heading"><div><p className="eyebrow">STATUS FLOW</p><h2>Response funnel</h2></div><Activity size={18} /></div><div className="status-funnel">{statusComparison.map(item => <div className="status-funnel-row" key={item.name}><span>{item.name}</span><div><i style={{ width: `${Math.max(4, (item.value / maxStatus) * 100)}%` }} /></div><b>{item.value}</b></div>)}</div></Card>
        <Card className="comparison-card"><div className="card-heading"><div><p className="eyebrow">CATEGORY MIX</p><h2>Incident comparison</h2></div><Gauge size={18} /></div><div className="category-comparison">{categoryComparison.slice(0, 6).map((item, index) => <div className="category-comparison-row" key={item.name}><span><i style={{ '--category-index': index }} />{item.name}</span><div><b>{item.value}</b><small>{periodReports.length ? Math.round(item.value / periodReports.length * 100) : 0}%</small></div></div>)}</div></Card>
      </div>
      <Suspense fallback={<Card className="chart-card"><Skeleton className="skeleton-map" /></Card>}><WorkloadChart data={workloadData} onExport={exportChart} /></Suspense>
    </div>;
  }

  function renderExecutivePage() {
    const openReports = reports.filter(report => !['Resolved', 'Rejected'].includes(report.current_status));
    const resolvedReports = reports.filter(report => report.current_status === 'Resolved');
    const resolutionRate = reports.length ? Math.round(resolvedReports.length / reports.length * 100) : 0;
    const availableHandlers = handlers.filter(handler => handler.availability === 'Available').length;
    const capacityUsed = handlers.length
      ? Math.round(handlers.reduce((sum, handler) => sum + handler.current_workload, 0) / handlers.reduce((sum, handler) => sum + handler.max_capacity, 0) * 100)
      : 0;
    const corridorScores = ['East', 'West', 'Central'].map(name => {
      const corridorReports = reports.filter(report => report.corridor === name);
      const open = corridorReports.filter(report => !['Resolved', 'Rejected'].includes(report.current_status)).length;
      const resolved = corridorReports.filter(report => report.current_status === 'Resolved').length;
      const score = corridorReports.length ? Math.round(resolved / corridorReports.length * 100) : 100;
      return { name, total: corridorReports.length, open, resolved, score };
    }).sort((a, b) => b.score - a.score);
    const topCategory = [...categoryData].sort((a, b) => b.value - a.value)[0];

    return <div className="page-stack">
      <PageHeader eyebrow="EXECUTIVE CONTROL" title="Network executive summary" description="A decision-focused view of risk, throughput and network-wide capacity." action={<Button variant="secondary" onClick={() => print()}><Printer size={15} /> Print executive report</Button>} />
      <div className="executive-hero">
        <Card className="executive-health"><p className="eyebrow">NETWORK HEALTH</p><div className="health-gauge" style={{ '--health': `${resolutionRate * 3.6}deg` }}><div><strong>{resolutionRate}%</strong><span>resolution</span></div></div><div className="health-status"><span className={activeEmergencies.length ? 'risk-high' : 'risk-low'} /><strong>{activeEmergencies.length ? 'Attention required' : 'Operations stable'}</strong></div></Card>
        <Card className="executive-signal"><p className="eyebrow">THIS PERIOD</p><div className="executive-stat-row"><div><span>Total reports</span><strong>{reports.length}</strong><small>{openReports.length} open</small></div><div><span>Critical incidents</span><strong>{activeEmergencies.length}</strong><small>{criticalInPeriodFallback(reports)} all-time critical</small></div><div><span>Responder capacity</span><strong>{availableHandlers}/{handlers.length}</strong><small>{capacityUsed}% utilized</small></div></div><div className="executive-insights"><div><AlertTriangle size={15} /><span><strong>Primary risk</strong><small>{activeEmergencies.length ? `${activeEmergencies.length} critical reports require immediate review` : 'No active critical incidents'}</small></span></div><div><Activity size={15} /><span><strong>Leading category</strong><small>{topCategory?.name || 'No incidents'} · {topCategory?.value || 0} reports</small></span></div></div></Card>
      </div>
      <div className="executive-grid">
        <Card className="executive-card"><div className="card-heading"><div><p className="eyebrow">CORRIDOR RANKING</p><h2>Resolution performance</h2></div><Route size={18} /></div><div className="corridor-ranking">{corridorScores.map((corridor, index) => <div className="corridor-ranking-row" key={corridor.name}><span className="ranking-number">{index + 1}</span><div><strong>{corridor.name}</strong><small>{corridor.open} open · {corridor.resolved} resolved</small></div><div className="ranking-score"><i style={{ width: `${corridor.score}%` }} /></div><b>{corridor.score}%</b></div>)}</div></Card>
        <Card className="executive-card"><div className="card-heading"><div><p className="eyebrow">RISK REGISTER</p><h2>Operational watchlist</h2></div><ShieldCheck size={18} /></div><div className="watchlist">{categoryData.slice(0, 5).map((category, index) => { const openCount = reports.filter(report => report.category === category.name && !['Resolved', 'Rejected'].includes(report.current_status)).length; return <div className="watchlist-row" key={category.name}><span className={`watchlist-icon tone-${index % 3}`}><AlertOctagon size={13} /></span><div><strong>{category.name}</strong><small>{openCount} active cases</small></div><Badge tone={openCount > 5 ? 'critical' : openCount ? 'pending' : 'resolved'}>{openCount > 5 ? 'High' : openCount ? 'Monitor' : 'Stable'}</Badge></div>; })}</div></Card>
      </div>
    </div>;
  }

  function renderForecastPage() {
    const values = trendData.map(item => item.reports);
    const average = values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
    const latest = values.slice(-7);
    const movingAverage = latest.length ? latest.reduce((sum, value) => sum + value, 0) / latest.length : 0;
    const forecast = Array.from({ length: 7 }, (_, index) => {
      const weekday = new Date();
      weekday.setDate(weekday.getDate() + index + 1);
      return { day: new Intl.DateTimeFormat(getLocale(language), { weekday: 'short' }).format(weekday), value: Math.max(0, Math.round(movingAverage * (1 + ((index % 3) - 1) * 0.08))) };
    });
    const projectedTotal = forecast.reduce((sum, item) => sum + item.value, 0);
    const maxValue = Math.max(...trendData.map(item => item.reports), ...forecast.map(item => item.value), 1);
    const categoryForecast = [...categoryData].sort((a, b) => b.value - a.value).slice(0, 5).map(item => ({
      ...item,
      projected: Math.max(1, Math.round(item.value * 1.08))
    }));

    return <div className="page-stack">
      <PageHeader eyebrow="DEMAND PLANNING" title="Incident forecasting" description="Short-term demand projections based on recent network activity and category trends." action={<Badge tone="teal">7-day projection</Badge>} />
      <div className="forecast-kpi-grid">
        <Card className="analytics-kpi"><span className="analytics-kpi-icon"><ArrowUpRight size={16} /></span><div><p>Projected 7-day volume</p><strong>{projectedTotal}</strong><small>{movingAverage.toFixed(1)} average per day</small></div></Card>
        <Card className="analytics-kpi"><span className="analytics-kpi-icon cyan"><Activity size={16} /></span><div><p>14-day daily average</p><strong>{average.toFixed(1)}</strong><small>Historical baseline</small></div></Card>
        <Card className="analytics-kpi"><span className="analytics-kpi-icon critical"><AlertOctagon size={16} /></span><div><p>Peak projected day</p><strong>{forecast.reduce((peak, item) => item.value > peak.value ? item : peak, forecast[0]).day}</strong><small>{Math.max(...forecast.map(item => item.value))} estimated reports</small></div></Card>
      </div>
      <div className="forecast-grid">
        <Card className="forecast-card"><div className="card-heading"><div><p className="eyebrow">VOLUME FORECAST</p><h2>14-day actual vs 7-day projection</h2></div><Activity size={18} /></div><div className="forecast-chart">{trendData.map((item, index) => <div className="forecast-bar-wrap" key={`${item.day}-${index}`}><div className="forecast-bar actual" style={{ height: `${Math.max(4, item.reports / maxValue * 100)}%` }} title={`${item.reports} reports`} /><span>{item.day}</span></div>)}{forecast.map(item => <div className="forecast-bar-wrap projected" key={item.day}><div className="forecast-bar" style={{ height: `${Math.max(4, item.value / maxValue * 100)}%` }} title={`${item.value} projected reports`} /><span>{item.day}</span></div>)}</div><div className="chart-legend-chips"><span><i className="legend-teal" />Actual</span><span><i className="legend-cyan" />Projected</span></div></Card>
        <Card className="forecast-card"><div className="card-heading"><div><p className="eyebrow">CATEGORY OUTLOOK</p><h2>Projected category demand</h2></div><Gauge size={18} /></div><div className="forecast-categories">{categoryForecast.map(item => <div className="forecast-category-row" key={item.name}><div><strong>{item.name}</strong><span>{item.value} now</span></div><ArrowRight size={13} /><div><strong>{item.projected}</strong><span>projected</span></div></div>)}</div></Card>
      </div>
    </div>;
  }

  function renderBenchmarkPage() {
    const teamCapacity = handlers.reduce((sum, handler) => sum + handler.max_capacity, 0);
    const teamWorkload = handlers.reduce((sum, handler) => sum + handler.current_workload, 0);
    const utilization = teamCapacity ? Math.round(teamWorkload / teamCapacity * 100) : 0;
    const benchmarkRows = handlers.map(handler => {
      const assigned = reports.filter(report => report.assigned_handler_id === handler.id);
      const resolved = assigned.filter(report => report.current_status === 'Resolved').length;
      const resolutionRate = assigned.length ? Math.round(resolved / assigned.length * 100) : 0;
      const utilizationRate = handler.max_capacity ? Math.round(handler.current_workload / handler.max_capacity * 100) : 0;
      return { ...handler, assigned: assigned.length, resolved, resolutionRate, utilizationRate };
    }).sort((a, b) => b.resolutionRate - a.resolutionRate);

    return <div className="page-stack">
      <PageHeader eyebrow="TEAM PERFORMANCE" title="Response performance benchmark" description="Compare handler throughput, resolution rates and workload utilization." action={<Badge tone={utilization > 85 ? 'critical' : 'teal'}>{utilization}% network utilization</Badge>} />
      <div className="benchmark-lead-grid">
        <Card className="benchmark-score"><p className="eyebrow">NETWORK UTILIZATION</p><div><strong>{utilization}%</strong><span>{teamWorkload} active / {teamCapacity} capacity</span></div><div className="benchmark-meter"><i style={{ width: `${Math.min(utilization, 100)}%` }} /></div></Card>
        <Card className="benchmark-score"><p className="eyebrow">AVAILABLE HANDLERS</p><div><strong>{handlers.filter(handler => handler.availability === 'Available').length}</strong><span>of {handlers.length} responders</span></div><div className="benchmark-meter cyan"><i style={{ width: `${handlers.length ? handlers.filter(handler => handler.availability === 'Available').length / handlers.length * 100 : 0}%` }} /></div></Card>
        <Card className="benchmark-score"><p className="eyebrow">TEAM RESOLVED</p><div><strong>{benchmarkRows.reduce((sum, handler) => sum + handler.resolved, 0)}</strong><span>assigned incidents closed</span></div><div className="benchmark-meter green"><i style={{ width: `${reports.length ? benchmarkRows.reduce((sum, handler) => sum + handler.resolved, 0) / reports.length * 100 : 0}%` }} /></div></Card>
      </div>
      <Card className="benchmark-card"><div className="card-heading"><div><p className="eyebrow">RESPONDER COMPARISON</p><h2>Handler benchmark</h2></div><Users size={18} /></div><div className="benchmark-table"><div className="benchmark-table-head"><span>Responder</span><span>Availability</span><span>Assigned</span><span>Resolved</span><span>Resolution rate</span><span>Capacity load</span></div>{benchmarkRows.map((handler, index) => <div className="benchmark-table-row" key={handler.id}><div><span className="benchmark-rank">{index + 1}</span><strong>{handler.name}</strong><small>{handler.corridor}</small></div><div><Badge tone={handler.availability === 'Available' ? 'resolved' : handler.availability === 'Busy' ? 'pending' : 'neutral'}>{handler.availability}</Badge></div><b>{handler.assigned}</b><b>{handler.resolved}</b><div className="benchmark-bar"><i style={{ width: `${handler.resolutionRate}%` }} /><span>{handler.resolutionRate}%</span></div><div className="benchmark-bar capacity"><i style={{ width: `${Math.min(handler.utilizationRate, 100)}%` }} /><span>{handler.utilizationRate}%</span></div></div>)}</div></Card>
    </div>;
  }

  function criticalInPeriodFallback(items) {
    return items.filter(report => report.priority === 'Critical').length;
  }

  function renderValidationPage() {
    const station = validateCode(validationCode.station, 'station');
    const anomaly = validateCode(validationCode.anomaly, 'anomaly');
    const tests = testResults || [];
    return <div className="page-stack"><PageHeader eyebrow="FORMAL VALIDATION" title="Test validation" description="Inspect DFA state paths and compare deterministic and regex validation." action={<Button variant="primary" disabled={testRunning} onClick={runTests}>{testRunning ? <span className="button-spinner" /> : <Play size={14} />}{testRunning ? 'Running tests…' : 'Run tests'}</Button>} />
      <Card className="validator-card"><div className="card-heading"><div><p className="eyebrow">INTERACTIVE CODE TESTER</p><h2>Identifier validation</h2><p>Type an identifier to trace the DFA and compare the regular expression result.</p></div><Badge tone="teal">DFA + REGEX</Badge></div><div className="validator-inputs"><Input className="mono-field" label="Station identifier" placeholder="STAEZ123" maxLength={12} value={validationCode.station} onChange={event => setValidationCode(previous => ({ ...previous, station: event.target.value.toUpperCase() }))} /><Input className="mono-field" label="Anomaly identifier" placeholder="A01" maxLength={6} value={validationCode.anomaly} onChange={event => setValidationCode(previous => ({ ...previous, anomaly: event.target.value.toUpperCase() }))} /></div>
        <div className="dfa-grid"><DfaDiagram type="station" input={validationCode.station} validation={validationCode.station ? station : null} /><DfaDiagram type="anomaly" input={validationCode.anomaly} validation={validationCode.anomaly ? anomaly : null} /></div>
        <div className="validation-results"><ValidationResult name="Station code" validation={validationCode.station ? station : null} /><ValidationResult name="Anomaly code" validation={validationCode.anomaly ? anomaly : null} /></div>
      </Card>
      <Card className="test-runner-card"><div className="card-heading"><div><p className="eyebrow">REGRESSION CHECKS</p><h2>Validator test runner</h2><p>Local DFA and regex conformance scenarios.</p></div><Button variant="secondary" onClick={runTests} disabled={testRunning}><Play size={13} /> Run tests</Button></div>
        {testRunning && <div className="progress-wrap"><div className="progress-label"><span>Executing validation scenarios</span><span>{validationProgress}%</span></div><div className="progress-track"><span style={{ width: `${validationProgress}%` }} /></div></div>}
        {testResults && <><div className="test-summary"><SmallStat label="Total" value={tests.length} icon={FileCheck2} /><SmallStat label="Passed" value={tests.filter(([, passed]) => passed).length} icon={CheckCircle2} /><SmallStat label="Failed" value={tests.filter(([, passed]) => !passed).length} icon={AlertTriangle} /></div><div className="test-results-list">{tests.map(([description, passed], index) => <div key={description} className={`test-result-row ${passed ? 'test-passed' : 'test-failed'}`}><span>{passed ? <CheckCircle2 size={15} /> : <AlertTriangle size={15} />}</span><span><strong>{description}</strong><small>Validation test {String(index + 1).padStart(2, '0')}</small></span><Badge tone={passed ? 'resolved' : 'critical'}>{passed ? 'PASSED' : 'FAILED'}</Badge></div>)}</div></>}
        {!testResults && !testRunning && <EmptyState title="Ready to run validation checks" description="Six representative DFA and regex cases are ready." icon={ShieldCheck} action={<Button variant="primary" onClick={runTests}>Run test suite</Button>} />}
      </Card>
    </div>;
  }

  function renderSettings() {
    const tabs = ['Profile', 'Appearance', 'Notifications', 'Language', 'About'];
    return <div className="page-stack"><PageHeader eyebrow="CONTROL CENTER" title="Settings" description="Manage your demo profile, display preferences and notification behavior." />
      <div className="settings-layout"><nav className="settings-tabs" aria-label="Settings sections">{tabs.map(tab => <button className={settingsTab === tab ? 'selected' : ''} key={tab} onClick={() => setSettingsTab(tab)}>{tab === 'Profile' ? <Users size={15} /> : tab === 'Appearance' ? <SlidersHorizontal size={15} /> : tab === 'Notifications' ? <Bell size={15} /> : tab === 'Language' ? <Languages size={15} /> : <Activity size={15} />}{translate(tab, language)}</button>)}</nav>
      <Card className="settings-content"><div className="card-heading"><div><p className="eyebrow">{translate('Preferences', language).toUpperCase()}</p><h2>{translate(settingsTab, language)}</h2><p>{translate('Changes are stored on this device for your demo session.', language)}</p></div></div>
        {settingsTab === 'Language' && <div className="settings-section"><div className="language-intro"><Languages size={20} /><p>{translate('Select the language for workspace navigation and key page headings.', language)}</p></div><label className="language-field"><span>{translate('Language', language)}</span><select value={language} onChange={event => { localStorage.setItem('metroops-language', event.target.value); setLanguage(event.target.value); }}>{LANGUAGES.map(item => <option key={item.code} value={item.code}>{item.nativeName} · {translate(item.name, language)}</option>)}</select></label><div className="language-note">{LANGUAGES.map(item => <button className={language === item.code ? 'selected' : ''} key={item.code} onClick={() => { localStorage.setItem('metroops-language', item.code); setLanguage(item.code); }}>{item.nativeName}</button>)}</div></div>}
        {settingsTab === 'Profile' && <div className="settings-section"><div className="settings-profile"><span className="profile-avatar profile-avatar-large">{user.initials}</span><div><strong>{user.name}</strong><small>{user.email}</small></div><Badge tone="teal">{user.role} · Demo</Badge></div><div className="settings-value-row"><span>Workspace</span><strong>Metro Operations Network</strong></div><div className="settings-value-row"><span>Session type</span><strong>Local demo session (not authenticated)</strong></div><Button variant="danger" onClick={signOut}><LogOut size={14} /> Exit demo workspace</Button></div>}
        {settingsTab === 'Appearance' && <div className="settings-section"><div className="settings-value-row"><span><strong>Night Ops theme</strong><small>Deep navy control-room surfaces with crisp teal signals.</small></span><button className={`toggle-switch${theme === 'night' ? ' on' : ''}`} role="switch" aria-checked={theme === 'night'} aria-label="Night Ops theme" onClick={() => setTheme(value => value === 'light' ? 'night' : 'light')}><i /></button></div><div className="settings-value-row"><span><strong>Compact information density</strong><small>Use tighter spacing for large multi-column views.</small></span><button className={`toggle-switch${compactDensity ? ' on' : ''}`} role="switch" aria-checked={compactDensity} aria-label="Compact information density" onClick={() => setCompactDensity(value => !value)}><i /></button></div></div>}
        {settingsTab === 'Notifications' && <div className="settings-section"><div className="settings-value-row"><span><strong>In-app report notifications</strong><small>New and critical reports appear in the top-bar activity center.</small></span><Badge tone="resolved">Enabled</Badge></div><div className="settings-value-row"><span><strong>Emergency sound</strong><small>Soft alert tone is muted by default in this demo.</small></span><Badge tone="neutral">Muted</Badge></div><Button variant="secondary" onClick={() => { setNotificationsOpen(true); push('Notification preferences are local to this demo.', 'info'); }}>Review activity center</Button></div>}
        {settingsTab === 'About' && <div className="settings-section about-copy"><div className="about-brand"><span className="metro-mark"><i /><i /><i /></span><strong>MetroOps Control Center</strong></div><p>Metro Station Anomaly Reporter — a live operational interface for report classification, priority routing and responder dispatch.</p><div className="settings-value-row"><span>Build</span><strong className="mono">1.0.0 · LOCAL DEMO</strong></div>        <div className="settings-value-row"><span>Network</span><Badge tone={apiError ? 'pending' : 'resolved'}>{apiError ? 'Degraded' : 'Connected'}</Badge></div><Button variant="ghost" onClick={() => window.open('/ui-guide', '_blank', 'noopener')}>Open UI guide <ArrowRight size={14} /></Button></div>}
      </Card></div>
    </div>;
  }

  function renderContent() {
    switch (page) {
      case 'overview': return renderDashboard();
      case 'user': return renderUserDashboard();
      case 'reports': return renderReportsPage();
      case 'submit': return renderSubmitPage();
      case 'dispatch': return renderDispatchPage();
      case 'team': return renderTeamPage();
      case 'routing': return renderRoutingPage();
      case 'analytics': return renderAnalyticsPage();
      case 'executive': return renderExecutivePage();
      case 'forecast': return renderForecastPage();
      case 'benchmark': return renderBenchmarkPage();
      case 'corridors': return <CorridorPage reports={reports} language={language} />;
      case 'trends': return <IncidentTrendsPage reports={reports} language={language} />;
      case 'validation': return renderValidationPage();
      case 'settings': return renderSettings();
      default: return renderDashboard();
    }
  }

  const filteredCommands = [
    ...NAV_ITEMS.filter(item => item.roles.includes(user.role)).map(item => ({ label: item.label, type: 'PAGE', icon: item.icon, action: () => goTo(item.id) })),
    ...reports.filter(report => !searchText || `${report.report_id} ${report.station_code} ${report.description}`.toLowerCase().includes(searchText.toLowerCase())).slice(0, 8).map(report => ({ label: `${report.report_id} · ${report.station_code} · ${report.description}`, type: 'REPORT', icon: FileCheck2, action: () => { setSearchOpen(false); openReport(report); } })),
  ].filter(item => item.type !== 'PAGE' || !searchText || item.label.toLowerCase().includes(searchText.toLowerCase()));

  if (!isLoggedIn) return <LocalizedTree language={language}>{<>{renderLogin()}<ToastViewport toasts={toasts} onDismiss={dismiss} /></>}</LocalizedTree>;

  const footerEvents = reports.slice(0, 3);
  return <LocalizedTree language={language}><>
    <div className={`app-shell${collapsed ? ' shell-collapsed' : ''}`}>
      {renderSidebar()}
      <main className="main-area">
        {renderTopbar()}
        {apiError && <div className="api-error-strip"><AlertTriangle size={15} /><span>API connection unavailable. Some data may be out of date.</span><Button variant="ghost" size="sm" onClick={() => refresh()}>Retry</Button></div>}
        <div className="page-content">{loading && !reports.length ? <PageSkeleton /> : renderContent()}</div>
        {user.role === 'Admin' && <div className="ticker"><span className="ticker-label">{uiText('LATEST NETWORK EVENTS')}</span><div className="ticker-scroll">{footerEvents.length ? footerEvents.map(report => <span key={report.id}><i className={report.priority === 'Critical' ? 'ticker-critical' : ''} />{report.report_id} · {report.station_code} · {uiText(report.category || 'Review required')} · {uiText(report.current_status)}</span>) : <span>{uiText('Network standing by · No new events')}</span>}</div><span className="mono ticker-time">{clock.toLocaleTimeString(getLocale(language), { hour: '2-digit', minute: '2-digit' })}</span></div>}
        <footer className="app-footer"><span>METRO STATION ANOMALY REPORTER <i>·</i> CONTROL CENTER</span><span><span className="live-led" /> OPERATIONS {apiError ? 'DEGRADED' : 'CONNECTED'}</span></footer>
      </main>
      <nav className="mobile-tabs" aria-label="Quick navigation">
        {NAV_ITEMS.filter(item => {
          if (user.role === 'Admin') return ['overview', 'analytics', 'executive', 'forecast', 'benchmark', 'corridors', 'trends'].includes(item.id);
          if (user.role === 'Handler') return ['overview', 'reports', 'dispatch', 'analytics', 'benchmark', 'corridors', 'trends'].includes(item.id);
          return ['user', 'reports', 'submit', 'analytics', 'corridors', 'trends', 'settings'].includes(item.id);
        }).map(item => <button key={item.id} className={page === item.id ? 'active' : ''} onClick={() => goTo(item.id)}><item.icon size={18} /><span>{translate(item.label, language)}</span></button>)}
      </nav>
    </div>
    {demoCaption && <div className="demo-caption"><span className="live-led red-led" /><strong>DEMO SEQUENCE</strong><span>{demoCaption}</span><Button variant="icon" size="sm" aria-label="Dismiss demo caption" onClick={() => setDemoCaption('')}><X size={14} /></Button></div>}
    <ToastViewport toasts={toasts} onDismiss={dismiss} />
    <ReportDrawer report={drawerReport} tab={drawerTab} setTab={setDrawerTab} onClose={() => setDrawerReport(null)} onStatus={updateReportStatus} onResolve={openResolve} canAct={canAct} />
    <Modal open={modal === 'resolve'} onClose={() => setModal('')} title={`Resolve ${resolveReport?.report_id || 'report'}`}>
      <form className="resolve-form" onSubmit={submitResolution}><p>Document the outcome before closing this incident. Remarks are required.</p><label className="ui-input-wrap"><span className="ui-label">Resolution remarks *</span><textarea className="ui-input description-input" rows={4} required maxLength={500} value={resolveRemarks} onChange={event => setResolveRemarks(event.target.value)} placeholder="Describe the action taken and resolution…" /></label><div className="modal-actions"><Button variant="secondary" type="button" onClick={() => setModal('')}>Cancel</Button><Button variant="primary" type="submit" disabled={!resolveRemarks.trim()}><CheckCircle2 size={15} /> Mark resolved</Button></div></form>
    </Modal>
    <Modal open={modal === 'availability'} onClose={() => { setModal(''); setAvailabilityChange(null); }} title="Confirm availability change">
      <div className="resolve-form"><p>Set <strong>{availabilityChange?.handler.name}</strong> to <strong>{availabilityChange?.availability}</strong>? This affects which reports can be routed to this responder.</p><div className="modal-actions"><Button variant="secondary" onClick={() => { setModal(''); setAvailabilityChange(null); }}>Cancel</Button><Button variant="primary" onClick={confirmAvailabilityChange}>Confirm change <ArrowRight size={14} /></Button></div></div>
    </Modal>
    <Modal open={searchOpen} onClose={() => { setSearchOpen(false); setSearchText(''); }} title="Command palette" className="command-modal">
      <div className="palette-search"><Command size={16} /><input autoFocus placeholder="Jump to a page or find a report…" value={searchText} onChange={event => { setSearchText(event.target.value); setPaletteIndex(0); }} onKeyDown={event => { if (event.key === 'ArrowDown') { event.preventDefault(); setPaletteIndex(index => Math.min(index + 1, filteredCommands.length - 1)); } if (event.key === 'ArrowUp') { event.preventDefault(); setPaletteIndex(index => Math.max(index - 1, 0)); } if (event.key === 'Enter' && filteredCommands[paletteIndex]) filteredCommands[paletteIndex].action(); }} /><kbd>ESC</kbd></div><div className="palette-results">{filteredCommands.slice(0, 12).map((item, index) => <button className={`palette-item${index === paletteIndex ? ' selected' : ''}`} key={`${item.type}-${item.label}`} onMouseEnter={() => setPaletteIndex(index)} onClick={item.action}><span><item.icon size={15} />{item.label}</span><Badge tone="neutral">{item.type}</Badge>{index === paletteIndex && <kbd>↵</kbd>}</button>)}{!filteredCommands.length && <EmptyState title="No matching commands" description="Try a report ID, station code or page name." icon={Search} />}</div><div className="palette-foot"><span><kbd>↑</kbd><kbd>↓</kbd> Navigate</span><span><kbd>↵</kbd> Open</span><span><kbd>ESC</kbd> Close</span></div>
    </Modal>
  </></LocalizedTree>;

  function sortableLabel(label, key) {
    return <button className="sort-button" onClick={() => { setSortDirection(sortKey === key && sortDirection === 'asc' ? 'desc' : 'asc'); setSortKey(key); }}>{label}{sortKey === key && <span>{sortDirection === 'asc' ? ' ↑' : ' ↓'}</span>}</button>;
  }
}

function PageHeader({ eyebrow, title, description, action }) {
  const language = localStorage.getItem('metroops-language') || 'en';
  return <div className="page-title-row"><div><p className="eyebrow">{translate(eyebrow, language)}</p><h1>{translate(title, language)}</h1><p>{translate(description, language)}</p></div>{action && <div className="heading-actions">{action}</div>}</div>;
}

function SmallStat({ label, value, icon: Icon }) {
  return <Card className="small-stat"><span className="small-stat-icon"><Icon size={16} /></span><span className="small-stat-label">{label}</span><strong>{value}</strong></Card>;
}

function Sparkline({ color }) {
  return <svg className="sparkline" viewBox="0 0 72 26" aria-hidden="true"><path d="M1 22 C9 21 9 14 17 16 S24 18 30 12 S40 16 46 9 S54 14 59 7 S66 10 71 3" fill="none" stroke={color} strokeWidth="1.8" strokeLinecap="round" /><circle cx="71" cy="3" r="2" fill={color} /></svg>;
}

function timeSince(value) {
  if (!value) return '—';
  const minutes = Math.max(0, Math.floor((Date.now() - new Date(value).getTime()) / 60000));
  return minutes < 60 ? `${minutes}m open` : `${Math.floor(minutes / 60)}h ${minutes % 60}m open`;
}

function classifyPreview(anomaly) {
  const number = Number(String(anomaly || '').slice(1));
  if (number >= 1 && number <= 9) return 'Safety';
  if (number >= 10 && number <= 19) return 'Technical';
  if (number >= 20 && number <= 29) return 'Crowd';
  if (number >= 30 && number <= 39) return 'Cleanliness';
  if (number >= 40 && number <= 49) return 'Medical';
  return '';
}

function ValidationChip({ validation }) {
  if (!validation) return <div className="validation-chip neutral"><Circle size={12} /> {uiText('Enter code to validate')}</div>;
  return <div className={`validation-chip ${validation.valid ? 'valid' : 'invalid'}`}><span>{validation.valid ? <CheckCircle2 size={12} /> : <AlertTriangle size={12} />}</span><span>DFA {validation.dfaValid ? 'PASS' : 'FAIL'}</span><span>REGEX {validation.valid ? 'PASS' : 'FAIL'}</span><span>{uiText(validation.agreement ? 'AGREE' : 'CHECK')}</span></div>;
}

function SmartRoutingPipeline({ category, stage = 5 }) {
  const medical = category === 'Medical';
  const steps = ['Report', 'Validation', 'Classification', medical ? 'Medical override' : 'Routing table', medical ? 'Central emergency' : 'Handler', 'Status'];
  return <div className={`smart-pipeline${medical ? ' medical-pipeline' : ''}`} aria-label={`Report routing: ${steps.join(', ')}`}>
    {steps.map((step, index) => <React.Fragment key={step}><div className={`pipeline-node${index <= stage ? ' reached' : ''}${medical && index >= 3 && index <= 4 ? ' emergency-node' : ''}`}><span>{index < stage ? <Check size={11} /> : index + 1}</span><small>{uiText(step)}</small></div>{index < steps.length - 1 && <div className={`pipeline-track${index < stage ? ' complete' : ''}`}><i /></div>}</React.Fragment>)}
  </div>;
}

function SubmissionResult({ result, onView, onAnother }) {
  const report = result.report;
  const copyId = async () => {
    try { await navigator.clipboard.writeText(report.report_id); } catch { /* Clipboard may be unavailable in the local demo. */ }
  };
  return <div className="submission-result">
    <div className="result-success-mark"><CheckCircle2 size={24} /></div><p className="eyebrow">{uiText('VALIDATED & ROUTED')}</p><h2>{uiText('Report is in the response network.')}</h2><p className="result-message">{uiText('Identifier checks passed. The report was classified and sent to the appropriate operations team.')}</p>
    <div className="result-id-row"><span>{uiText('REPORT REFERENCE')}</span><strong className="mono">{report.report_id}</strong><Button size="sm" variant="secondary" aria-label={uiText('Copy report ID')} onClick={copyId}><Copy size={14} /> {uiText('Copy')}</Button></div>
    <SmartRoutingPipeline category={result.classification?.category || report.category} stage={5} />
    <div className="result-routing"><span><Route size={15} /> {uiText('Route decision')}</span><strong>{uiText(result.routing?.control_room || report.corridor || 'Operations review')}</strong><small>{uiText(result.routing?.routing_decision || report.routing_decision)}</small></div>
    <div className="result-actions"><Button variant="secondary" onClick={onAnother}>{uiText('Submit another')}</Button><Button variant="primary" onClick={onView}>{uiText('View report details')} <ArrowRight size={14} /></Button></div>
  </div>;
}

function ReportDrawer({ report, tab, setTab, onClose, onStatus, onResolve, canAct }) {
  const language = localStorage.getItem('metroops-language') || 'en';
  const [statusDraft, setStatusDraft] = React.useState('');
  React.useEffect(() => { setStatusDraft(report?.current_status || ''); }, [report?.id, report?.current_status]);
  if (!report) return null;
  const history = report.history || [];
  const routeSteps = ['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved'];
  return <LocalizedTree language={language}><Drawer open onClose={onClose}>
    <header className="drawer-header"><div><p className="eyebrow">INCIDENT DETAIL</p><h2 className="mono">{report.report_id || 'Loading report…'}</h2><span className="drawer-subhead mono">{report.station_code} · {formatDate(report.submitted_at)}</span></div><Button variant="icon" aria-label="Close report details" onClick={onClose}><X size={18} /></Button></header>
    {report.loading ? <div className="drawer-loading"><Skeleton /><Skeleton /><Skeleton /></div> : <>
      <div className="drawer-badges"><PriorityBadge priority={report.priority} /><StatusBadge status={report.current_status} />{report.needs_manual_review && <Badge tone="pending">Manual review</Badge>}<Button variant="ghost" size="sm" onClick={() => window.print()}><Printer size={14} /> Print</Button></div>
      <nav className="drawer-tabs" aria-label="Report detail sections">{['Overview', 'Validation', 'Routing', 'History'].map(label => <button className={tab === label ? 'active' : ''} key={label} onClick={() => setTab(label)}>{label}</button>)}</nav>
      <div className="drawer-content">
      {tab === 'Overview' && <><StatusTimeline status={report.current_status} history={history} /><div className="drawer-info-grid"><InfoItem label="CATEGORY" value={report.category || 'Needs review'} /><InfoItem label="URGENCY" value={report.urgency} /><InfoItem label="REPORTER" value={`${report.reporter_name} · ${report.employee_id}`} /><InfoItem label="CORRIDOR" value={`${report.corridor || 'Central'} corridor`} /></div><section className="drawer-section"><h3>{uiText('Incident description')}</h3><p className="description-copy">{report.description}</p></section><section className="drawer-section"><h3>{uiText('Classification')}</h3><p>{uiText(report.classification_result || 'Classification pending.')}</p>{report.matched_rule && <div className="matched-rule"><span>{uiText('Matched rule')}</span><strong>{report.matched_rule}</strong></div>}</section><section className="drawer-section"><h3>{uiText('Assigned responder')}</h3>{report.handler ? <div className="assigned-handler"><span className="handler-avatar">{report.handler.name.split(' ').map(part => part[0]).join('')}</span><span><strong>{report.handler.name}</strong><small>{uiText(report.handler.department)} · {uiText(report.handler.corridor)} {uiText('corridor')}</small></span><Badge tone="resolved">{uiText('Assigned')}</Badge></div> : <div className="unassigned-note"><Circle size={14} /> {uiText('No responder assigned')} · {uiText(report.dispatch_entries?.length ? 'Escalated to dispatch queue' : 'Awaiting assignment')}</div>}</section></>}
        {tab === 'Validation' && <><div className="drawer-validation-head"><ShieldCheck size={18} /><div><strong>{uiText('Identifier verification')}</strong><small>{uiText('Deterministic and regex validators run independently.')}</small></div><Badge tone={report.dfa_regex_agreement ? 'resolved' : 'critical'}>{uiText(report.dfa_regex_agreement ? 'AGREE' : 'MISMATCH')}</Badge></div><div className="validation-detail-grid"><ValidationDetail label="Station code" value={report.station_code} dfa={report.dfa_station_result} regex={report.regex_station_result} /><ValidationDetail label="Anomaly code" value={report.anomaly_code} dfa={report.dfa_anomaly_result} regex={report.regex_anomaly_result} /></div><div className="validation-explain"><strong>{uiText('Expected formats')}</strong><span className="mono">Station: ^STA[A-Z]{'{2}'}[0-9]{'{3}'}$</span><span className="mono">Anomaly: ^A[0-9]{'{2}'}$</span></div><DfaDiagram type="station" input={report.station_code} validation={validateCode(report.station_code, 'station')} /></>}
        {tab === 'Routing' && <><SmartRoutingPipeline category={report.category} stage={report.assigned_handler_id ? 5 : 4} /><div className="drawer-route-highlight"><Route size={17} /><div><span>{uiText('ROUTING DECISION')}</span><strong>{uiText(report.corridor || 'Central')} · {report.zone_prefix || zoneFromCode(report.station_code)}</strong><small>{uiText(report.routing_decision || 'Awaiting route selection.')}</small></div></div>{report.category === 'Medical' && <div className="medical-callout"><Siren size={16} /><span><strong>{uiText('Central Emergency Control')}</strong><small>{uiText('Medical override takes precedence over zone corridor routing.')}</small></span></div>}<div className="drawer-info-grid"><InfoItem label="ZONE PREFIX" value={report.zone_prefix || zoneFromCode(report.station_code)} /><InfoItem label="ROUTING STATUS" value={report.assigned_handler_id ? 'Handler assigned' : 'Queued for dispatch'} /></div></>}
        {tab === 'History' && <StatusTimeline status={report.current_status} history={history} expanded />}
      </div>
      {canAct && <div className="drawer-actions"><label className="drawer-status-select"><span>{uiText('UPDATE STATUS')}</span><select value={statusDraft} onChange={event => setStatusDraft(event.target.value)}>{['Submitted', 'Validated', 'Classified', 'Routed', 'Assigned', 'In Progress', 'Resolved', 'Rejected'].map(status => <option key={status} value={status}>{uiText(status)}</option>)}</select></label><div className="drawer-action-buttons"><Button variant="secondary" onClick={() => onStatus(report, statusDraft)} disabled={statusDraft === report.current_status}>{uiText('Save status')}</Button>{report.current_status !== 'Resolved' && <Button variant="primary" onClick={() => onResolve(report)}><CheckCircle2 size={14} /> {uiText('Resolve')}</Button>}</div></div>}
    </>}
  </Drawer></LocalizedTree>;
}

function InfoItem({ label, value }) {
  return <div className="info-item"><span>{uiText(label)}</span><strong>{uiText(value || '—')}</strong></div>;
}

function ValidationDetail({ label, value, dfa, regex }) {
  return <div className="validation-detail"><div><span>{uiText(label)}</span><code>{value}</code></div><div><Badge tone={dfa ? 'resolved' : 'critical'}>DFA {uiText(dfa ? 'PASS' : 'FAIL')}</Badge><Badge tone={regex ? 'resolved' : 'critical'}>REGEX {uiText(regex ? 'PASS' : 'FAIL')}</Badge></div></div>;
}

function ValidationResult({ name, validation }) {
  return <div className="validation-result"><strong>{uiText(name)}</strong>{validation ? <><Badge tone={validation.dfaValid ? 'resolved' : 'critical'}>DFA {uiText(validation.dfaValid ? 'PASS' : 'FAIL')}</Badge><Badge tone={validation.valid ? 'resolved' : 'critical'}>REGEX {uiText(validation.valid ? 'PASS' : 'FAIL')}</Badge><Badge tone={validation.agreement ? 'resolved' : 'pending'}>{uiText(validation.agreement ? 'AGREEMENT' : 'MISMATCH')}</Badge></> : <span className="subdued">{uiText('Enter an identifier')}</span>}</div>;
}

function StatusTimeline({ status, history = [], expanded = false }) {
  const completedIndex = Math.max(0, STATUS_STEPS.indexOf(status));
  const steps = STATUS_STEPS.slice(0, status === 'Resolved' ? 7 : 6);
  const statusSet = new Set(history.map(item => item.new_status));
  return <div className={`status-timeline${expanded ? ' timeline-expanded' : ''}`}><div className="timeline-route" />{steps.map((step, index) => {
    const done = statusSet.has(step) || index < completedIndex || status === 'Resolved' && step === 'Resolved';
    const current = step === status || status === 'Routed' && step === 'Routed' || status === 'Assigned' && step === 'Assigned';
    const item = [...history].reverse().find(entry => entry.new_status === step);
    return <div key={step} className={`timeline-stop${done ? ' done' : ''}${current ? ' current' : ''}`}><span className="timeline-dot">{done && !current ? <Check size={10} /> : <i />}</span><div><strong>{uiText(step)}</strong>{(expanded || current) && item && <small>{uiText(item.updated_by || 'System')} · {formatDate(item.updated_at)}</small>}</div></div>;
  })}{history.some(item => item.remarks?.toLowerCase().includes('queue') || item.remarks?.toLowerCase().includes('escalat')) && <div className="timeline-escalation"><span />{uiText('Escalated to dispatch queue')}</div>}</div>;
}

function MiniTimeline({ status }) {
  const activeIndex = Math.max(0, STATUS_STEPS.indexOf(status));
  const steps = ['Submitted', 'Routed', 'Assigned', 'Resolved'];
  return <div className="mini-timeline">{steps.map((step, index) => <React.Fragment key={step}><span className={`mini-stop${index <= activeIndex ? ' complete' : ''}`} title={uiText(step)}><i /></span>{index < steps.length - 1 && <span className={`mini-track${index < activeIndex ? ' complete' : ''}`} />}</React.Fragment>)}</div>;
}

function DfaDiagram({ type, input = '', validation }) {
  const station = type === 'station';
  const labels = station ? ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8'] : ['S0', 'S1', 'S2', 'S3'];
  const activeState = validation?.path?.at(-1);
  const coords = labels.map((_, index) => ({ x: 24 + index * (station ? 44 : 96), y: 64 }));
  const width = station ? 408 : 320;
  return <div className="dfa-card"><div className="dfa-card-heading"><div><span className="eyebrow">{uiText(station ? 'STATION IDENTIFIER' : 'ANOMALY IDENTIFIER')}</span><strong className="mono">{input || (station ? 'STA·····' : 'A···')}</strong></div><Badge tone={validation ? validation.valid ? 'resolved' : 'critical' : 'neutral'}>{uiText(validation ? validation.valid ? 'ACCEPT' : 'REJECT' : 'READY')}</Badge></div><div className="dfa-scroll"><svg className="dfa-svg" viewBox={`0 0 ${width} 126`} role="img" aria-label={`${uiText(station ? 'Station' : 'Anomaly')} ${uiText('code finite state machine')}`}>
      {labels.slice(0, -1).map((label, index) => <g key={`edge-${label}`}><path d={`M${coords[index].x + 15} ${coords[index].y} L${coords[index + 1].x - 15} ${coords[index + 1].y}`} className={`dfa-edge${activeState !== undefined && validation.path.includes(index + 1) ? ' edge-visited' : ''}`} /><text x={(coords[index].x + coords[index + 1].x) / 2} y="50" textAnchor="middle" className="dfa-edge-label">{station ? ['S', 'T', 'A', 'A–Z', 'A–Z', '0–9', '0–9', '0–9'][index] : ['A', '0–9', '0–9'][index]}</text></g>)}
      {labels.map((label, index) => <g key={label} className={`dfa-state${index === labels.length - 1 ? ' dfa-accept' : ''}${activeState === index ? validation.valid ? ' state-pass' : ' state-fail' : ''}${validation?.path?.includes(index) ? ' state-visited' : ''}`}><circle cx={coords[index].x} cy={coords[index].y} r="14" />{index === labels.length - 1 && <circle cx={coords[index].x} cy={coords[index].y} r="10" />}<text x={coords[index].x} y={coords[index].y + 3} textAnchor="middle">{label}</text></g>)}
      <path d={`M${coords.at(-1).x + 19} ${coords.at(-1).y} h13`} className="dfa-edge" /><text x={coords.at(-1).x + 32} y="67" className="dfa-final">✓</text>
    </svg></div><div className="dfa-legend"><span><i className="dfa-legend-start" />{uiText('Start')}</span><span><i className="dfa-legend-accept" />{uiText('Accept')}</span><span><i className="dfa-legend-dead" />{uiText('Dead state on invalid input')}</span></div></div>;
}

function HandlerCard({ handler, onAvailability, compact = false }) {
  const usage = handler.max_capacity ? Math.min(100, handler.current_workload / handler.max_capacity * 100) : 0;
  const initials = handler.name.split(' ').map(part => part[0]).slice(0, 2).join('');
  return <Card className={`handler-card${compact ? ' compact-handler-card' : ''}`}><div className="handler-card-top"><span className="handler-avatar">{initials}</span><div className="handler-name"><strong>{handler.name}</strong><small>{uiText(handler.department)} · {uiText(handler.corridor)} {uiText('corridor')}</small></div><Badge tone={handler.availability === 'Available' ? 'resolved' : handler.availability === 'Busy' ? 'pending' : 'neutral'}>{uiText(handler.availability)}</Badge></div><div className="handler-gauge-row"><div className="radial-gauge" style={{ '--gauge-angle': `${usage * 3.6}deg`, '--gauge-tone': usage >= 85 ? 'var(--critical)' : 'var(--teal)' }}><span>{handler.current_workload}<small>/{handler.max_capacity}</small></span></div><div><strong>{uiText('Active workload')}</strong><small>{handler.current_workload} {uiText('of')} {handler.max_capacity} {uiText('assignments')}</small></div></div><div className="capacity-track"><span style={{ width: `${usage}%`, background: usage >= 85 ? 'var(--critical)' : undefined }} /></div><div className="handler-card-foot"><span className="mono">{handler.email}</span><select aria-label={uiText(`Set availability for ${handler.name}`)} value={handler.availability} onChange={event => onAvailability(handler, event.target.value)}><option value="Available">{uiText('Available')}</option><option value="Busy">{uiText('Busy')}</option><option value="Unavailable">{uiText('Unavailable')}</option></select></div></Card>;
}

function MetroNetworkIllustration() {
  return <svg className="login-network" viewBox="0 0 720 300" role="img" aria-label="Animated metro route network illustration"><path className="login-route route-a" d="M44 76 C138 76 139 185 249 185 S385 75 489 75 S600 157 674 157" /><path className="login-route route-b" d="M43 213 C159 213 169 111 282 111 S404 218 512 218 S608 94 676 94" /><path className="login-route route-c" d="M91 270 C190 270 198 180 294 180 S416 42 514 42 S603 126 662 126" />{[[44,76],[141,112],[249,185],[365,133],[489,75],[580,115],[674,157],[43,213],[163,189],[282,111],[400,168],[512,218],[676,94],[91,270],[196,235],[294,180],[411,92],[514,42],[603,126],[662,126]].map(([x,y],index) => <circle key={`${x}-${y}`} className={`login-stop stop-${index % 7}`} cx={x} cy={y} r={index % 4 === 0 ? 5 : 3.5} />)}</svg>;
}

function PageSkeleton() {
  return <div className="page-stack"><div className="skeleton skeleton-heading" /><div className="stat-grid">{Array.from({ length: 6 }, (_, index) => <Card className="stat-card" key={index}><Skeleton className="stat-skeleton" /><Skeleton className="skeleton-line" /><Skeleton className="skeleton-line short" /></Card>)}</div><div className="hero-grid"><Card><Skeleton className="skeleton-map" /></Card><Card><Skeleton className="skeleton-map" /></Card></div><div className="chart-grid">{Array.from({ length: 4 }, (_, index) => <Card className="chart-card" key={index}><Skeleton className="skeleton-map" /></Card>)}</div></div>;
}

function exportChart(id, filename) {
  const svg = document.querySelector(`#${id} svg`);
  if (!svg) return;
  const source = new XMLSerializer().serializeToString(svg);
  const blob = new Blob([source], { type: 'image/svg+xml;charset=utf-8' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = `${filename}.svg`;
  link.click();
  URL.revokeObjectURL(link.href);
}

function downloadFile(content, filename, mimeType) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([content], { type: mimeType }));
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

export default App;
