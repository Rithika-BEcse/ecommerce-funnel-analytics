import React, { useState, useEffect } from 'react';
import { 
  Users, 
  Percent, 
  DollarSign, 
  ShoppingBag, 
  TrendingUp, 
  Filter, 
  AlertTriangle, 
  Lightbulb, 
  Layers, 
  RefreshCw,
  Sparkles
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend 
} from 'recharts';

function App() {
  // State for core dashboard data
  const [summaryMetrics, setSummaryMetrics] = useState(null);
  const [funnelSteps, setFunnelSteps] = useState([]);
  const [trends, setTrends] = useState([]);
  const [insights, setInsights] = useState([]);
  const [filterOptions, setFilterOptions] = useState({ devices: [], marketing_channels: [] });
  
  // State for selected filters
  const [selectedDevice, setSelectedDevice] = useState('All');
  const [selectedChannel, setSelectedChannel] = useState('All');
  
  // Loading & error states
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Fetch filter dropdown options and summary metrics on mount
  useEffect(() => {
    const fetchInitialData = async () => {
      try {
        setLoading(true);
        
        // 1. Fetch Summary Metrics
        const summaryRes = await fetch('http://127.0.0.1:8000/api/metrics/summary');
        const summaryData = await summaryRes.json();
        setSummaryMetrics(summaryData);
        
        // 2. Fetch Trends
        const trendsRes = await fetch('http://127.0.0.1:8000/api/trends');
        const trendsData = await trendsRes.json();
        setTrends(trendsData);
        
        // 3. Fetch Insights
        const insightsRes = await fetch('http://127.0.0.1:8000/api/insights');
        const insightsData = await insightsRes.json();
        setInsights(insightsData);
        
        // 4. Fetch Filters Lookups
        const filtersRes = await fetch('http://127.0.0.1:8000/api/filters');
        const filtersData = await filtersRes.json();
        setFilterOptions({
          devices: filtersData.devices || [],
          marketing_channels: filtersData.marketing_channels || []
        });
        
        setError(null);
      } catch (err) {
        console.error("Error fetching initial dashboard data:", err);
        setError("Failed to connect to the analytics backend. Please make sure the FastAPI server is running on http://127.0.0.1:8000");
      } finally {
        setLoading(false);
      }
    };

    fetchInitialData();
  }, []);

  // Fetch funnel steps whenever filters change
  useEffect(() => {
    const fetchFunnelData = async () => {
      try {
        let url = 'http://127.0.0.1:8000/api/funnel';
        const params = [];
        
        if (selectedDevice !== 'All') {
          params.push(`device_type=${selectedDevice}`);
        }
        if (selectedChannel !== 'All') {
          params.push(`marketing_channel=${selectedChannel}`);
        }
        
        if (params.length > 0) {
          url += `?${params.join('&')}`;
        }

        const res = await fetch(url);
        const data = await res.json();
        setFunnelSteps(data);
      } catch (err) {
        console.error("Error fetching funnel step data:", err);
      }
    };

    fetchFunnelData();
  }, [selectedDevice, selectedChannel]);

  // Force reload data
  const handleRefresh = async () => {
    setLoading(true);
    try {
      const summaryRes = await fetch('http://127.0.0.1:8000/api/metrics/summary');
      const summaryData = await summaryRes.json();
      setSummaryMetrics(summaryData);
      
      const trendsRes = await fetch('http://127.0.0.1:8000/api/trends');
      const trendsData = await trendsRes.json();
      setTrends(trendsData);

      const insightsRes = await fetch('http://127.0.0.1:8000/api/insights');
      const insightsData = await insightsRes.json();
      setInsights(insightsData);
      
      setError(null);
    } catch (err) {
      setError("Failed to refresh data. Backend appears offline.");
    } finally {
      setLoading(false);
    }
  };

  // Helper formatting values
  const formatCurrency = (val) => {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(val);
  };

  const formatNumber = (val) => {
    return new Intl.NumberFormat('en-US').format(val);
  };

  const formatPercent = (val) => {
    return `${(val * 100).toFixed(2)}%`;
  };

  // Calculate funnel max width width percentages based on Landing Page session count
  const baseSessions = funnelSteps[0]?.sessions_entered || 1;

  if (error) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '80vh', padding: '2rem', textAlign: 'center' }}>
        <AlertTriangle size={64} color="#ef4444" style={{ marginBottom: '1.5rem' }} />
        <h2 style={{ fontSize: '1.75rem', fontWeight: 700, marginBottom: '1rem', color: '#f3f4f6' }}>Connection Error</h2>
        <p style={{ color: '#9ca3af', maxWidth: '500px', marginBottom: '2rem', lineHeight: 1.5 }}>{error}</p>
        <button 
          onClick={handleRefresh}
          style={{ background: '#6366f1', color: '#fff', border: 'none', padding: '0.75rem 1.5rem', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 600 }}
        >
          <RefreshCw size={18} /> Retry Connection
        </button>
      </div>
    );
  }

  return (
    <div className="dashboard-container">
      {/* Header */}
      <header className="dashboard-header">
        <div className="brand-section">
          <h1>FunnelCraft Analytics</h1>
          <p>End-to-End E-Commerce Funnel Performance & Diagnostic Dashboard</p>
        </div>
        <div className="header-meta">
          <button 
            className="filter-dropdown" 
            style={{ backgroundImage: 'none', paddingRight: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(255,255,255,0.03)' }}
            onClick={handleRefresh}
          >
            <RefreshCw size={14} className={loading ? "spin-animation" : ""} />
            Sync Data
          </button>
          <div className="live-badge">
            <span className="live-indicator-dot"></span>
            Live Data Warehouse
          </div>
        </div>
      </header>

      {/* Summary Cards */}
      {summaryMetrics && (
        <section className="summary-grid">
          <div className="summary-card">
            <div className="card-icon-container sessions">
              <Users size={24} />
            </div>
            <div className="card-details">
              <p>Total Traffic</p>
              <h3>{formatNumber(summaryMetrics.total_sessions)}</h3>
            </div>
          </div>

          <div className="summary-card">
            <div className="card-icon-container conversion">
              <Percent size={24} />
            </div>
            <div className="card-details">
              <p>Conversion Rate</p>
              <h3>{formatPercent(summaryMetrics.overall_conversion_rate)}</h3>
            </div>
          </div>

          <div className="summary-card">
            <div className="card-icon-container revenue">
              <DollarSign size={24} />
            </div>
            <div className="card-details">
              <p>Total Revenue</p>
              <h3>{formatCurrency(summaryMetrics.total_revenue)}</h3>
            </div>
          </div>

          <div className="summary-card">
            <div className="card-icon-container">
              <ShoppingBag size={24} />
            </div>
            <div className="card-details">
              <p>Avg Order Value (AOV)</p>
              <h3>{formatCurrency(summaryMetrics.average_order_value)}</h3>
            </div>
          </div>
        </section>
      )}

      {/* Core Grid */}
      <div className="dashboard-grid">
        
        {/* Funnel Visualizer Card */}
        <section className="analytics-panel">
          <div className="panel-header">
            <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Layers size={20} color="#6366f1" />
              Conversion Funnel Flow
            </h2>
            <div className="panel-controls">
              {/* Device Selector */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Device</span>
                <select 
                  className="filter-dropdown"
                  value={selectedDevice}
                  onChange={(e) => setSelectedDevice(e.target.value)}
                >
                  <option value="All">All Devices</option>
                  {filterOptions.devices.map(dev => (
                    <option key={dev} value={dev}>{dev}</option>
                  ))}
                </select>
              </div>

              {/* Marketing Channel Selector */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Channel</span>
                <select 
                  className="filter-dropdown"
                  value={selectedChannel}
                  onChange={(e) => setSelectedChannel(e.target.value)}
                >
                  <option value="All">All Channels</option>
                  {filterOptions.marketing_channels.map(chan => (
                    <option key={chan} value={chan}>{chan}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div className="funnel-visualizer">
            {funnelSteps.map((step) => {
              // Calculate width percentage relative to landing page
              const progressWidth = step.stage_order === 1 
                ? '100%' 
                : `${((step.sessions_entered / baseSessions) * 100).toFixed(1)}%`;

              return (
                <div className="funnel-row" key={step.stage_order}>
                  <div className="funnel-step-num">{step.stage_order}</div>
                  <div className="funnel-step-name">{step.stage_name}</div>
                  
                  <div className="funnel-progress-bg">
                    <div 
                      className="funnel-progress-fill"
                      style={{ width: progressWidth }}
                    ></div>
                  </div>

                  <div className="funnel-step-metrics">
                    <div className="metric-group">
                      <span className="label">Entered</span>
                      <span className="value">{formatNumber(step.sessions_entered)}</span>
                    </div>
                    <div className="metric-group">
                      <span className="label">Conv. Rate</span>
                      <span className="value conversion">{formatPercent(step.conversion_rate)}</span>
                    </div>
                    <div className="metric-group">
                      <span className="label">Drop-off</span>
                      <span className="value dropoff">
                        {step.drop_off_count > 0 ? `-${formatNumber(step.drop_off_count)} (${(step.drop_off_rate * 100).toFixed(1)}%)` : '0%'}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Diagnostic Insights Panel */}
        <section className="analytics-panel">
          <div className="panel-header">
            <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Sparkles size={20} color="#a855f7" />
              AI Automated Diagnostic Insights
            </h2>
          </div>

          <div className="insights-container">
            {insights.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--text-secondary)' }}>
                <span style={{ fontSize: '0.9rem' }}>No bottlenecks or anomalies detected in current filters. Pipeline is operating optimally.</span>
              </div>
            ) : (
              insights.map((insight) => (
                <div 
                  className={`insight-card severity-${insight.severity.toLowerCase()}`} 
                  key={insight.id}
                >
                  <div className="insight-header">
                    <div className="insight-title-block">
                      <AlertTriangle size={18} color={
                        insight.severity === 'CRITICAL' ? 'var(--critical)' :
                        insight.severity === 'HIGH' ? 'var(--warning)' : 'var(--info)'
                      } />
                      <h3>{insight.title}</h3>
                    </div>
                    <span className={`severity-badge ${insight.severity.toLowerCase()}`}>
                      {insight.severity}
                    </span>
                  </div>

                  <span className="insight-metric">{insight.metric}</span>
                  
                  <p className="insight-desc">{insight.description}</p>

                  <div className="insight-rec-box">
                    <h4>
                      <Lightbulb size={14} color="#f59e0b" />
                      Analyst Recommendation
                    </h4>
                    <p>{insight.recommendation}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        {/* Daily Performance Trends Chart (Full Width) */}
        <section className="analytics-panel full-width">
          <div className="panel-header">
            <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <TrendingUp size={20} color="#06b6d4" />
              Daily Trends (Conversion Rate & Revenue)
            </h2>
          </div>

          <div style={{ width: '100%', height: 350, marginTop: '1rem' }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={trends}
                margin={{ top: 10, right: 30, left: 20, bottom: 0 }}
              >
                <defs>
                  <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.1}/>
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0.01}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.03)" vertical={false} />
                <XAxis 
                  dataKey="date" 
                  stroke="var(--text-secondary)" 
                  fontSize={11}
                  tickLine={false}
                  dy={10}
                />
                <YAxis 
                  yAxisId="left"
                  stroke="var(--text-secondary)" 
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(val) => `${(val * 100).toFixed(0)}%`}
                />
                <YAxis 
                  yAxisId="right"
                  orientation="right"
                  stroke="var(--text-secondary)" 
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(val) => `$${formatNumber(val)}`}
                />
                <Tooltip 
                  content={({ active, payload, label }) => {
                    if (active && payload && payload.length) {
                      return (
                        <div className="custom-recharts-tooltip">
                          <p className="label">{label}</p>
                          <p className="item">
                            Conversion Rate: <span className="val" style={{ color: '#6366f1' }}>{formatPercent(payload[0].value)}</span>
                          </p>
                          <p className="item">
                            Revenue: <span className="val" style={{ color: '#10b981' }}>{formatCurrency(payload[1].value)}</span>
                          </p>
                          <p className="item">
                            Sessions: <span className="val">{formatNumber(payload[0].payload.sessions)}</span>
                          </p>
                        </div>
                      );
                    }
                    return null;
                  }}
                />
                <Legend 
                  verticalAlign="top" 
                  height={36} 
                  iconType="circle"
                  iconSize={8}
                  formatter={(value) => <span style={{ color: 'var(--text-primary)', fontSize: 12 }}>{value}</span>}
                />
                <Line 
                  yAxisId="left"
                  type="monotone" 
                  dataKey="conversion_rate" 
                  name="Conversion Rate" 
                  stroke="#6366f1" 
                  strokeWidth={2.5}
                  dot={false}
                  activeDot={{ r: 6, strokeWidth: 0, fill: '#6366f1' }}
                />
                <Line 
                  yAxisId="right"
                  type="monotone" 
                  dataKey="revenue" 
                  name="Revenue" 
                  stroke="#10b981" 
                  strokeWidth={2.5}
                  dot={false}
                  activeDot={{ r: 6, strokeWidth: 0, fill: '#10b981' }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
        
      </div>
    </div>
  );
}

export default App;
