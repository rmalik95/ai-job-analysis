import { useEffect, useState } from 'react';
import {
  Activity,
  Cpu,
  DollarSign,
  Clock,
  CheckCircle,
  XCircle,
  Zap,
  BarChart3,
} from 'lucide-react';
import { api, AgentStats, AgentRun } from '../api/client';
import {
  formatNumber,
  formatCurrency,
  formatDuration,
  formatDateTime,
  getStatusBadgeColor,
} from '../lib/utils';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
} from 'recharts';

export default function AgentAnalytics() {
  const [stats, setStats] = useState<AgentStats | null>(null);
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      setLoading(true);
      const [statsData, runsData] = await Promise.all([
        api.getAgentStats(),
        api.listRuns(20),
      ]);
      setStats(statsData);
      setRuns(runsData);
    } catch (error) {
      console.error('Failed to load analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="loading-spinner w-12 h-12"></div>
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="text-center py-20">
        <p className="text-gray-400">Failed to load analytics data</p>
      </div>
    );
  }

  // Prepare chart data
  const toolsData = Object.entries(stats.tools_usage).map(([name, count]) => ({
    name,
    count,
  }));

  const costsData = Object.entries(stats.api_costs).map(([name, cost]) => ({
    name,
    cost,
  }));

  const statusData = [
    { name: 'Successful', value: stats.successful_runs, color: '#22c55e' },
    { name: 'Failed', value: stats.failed_runs, color: '#ef4444' },
  ];

  const successRate = stats.total_runs > 0
    ? ((stats.successful_runs / stats.total_runs) * 100).toFixed(1)
    : 0;

  const totalCost = Object.values(stats.api_costs).reduce((sum, cost) => sum + cost, 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold gradient-text mb-2">Agent Analytics</h1>
          <p className="text-gray-400">Monitor agent performance and resource usage</p>
        </div>
        <button onClick={loadAnalytics} className="neon-button">
          <Zap className="w-5 h-5 inline mr-2" />
          Refresh
        </button>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="stat-card">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Total Runs</p>
              <p className="text-3xl font-bold text-white">{formatNumber(stats.total_runs)}</p>
              <p className="text-xs text-gray-500 mt-1">All time executions</p>
            </div>
            <div className="p-3 bg-blue-500/10 rounded-xl">
              <Activity className="w-6 h-6 text-blue-400" />
            </div>
          </div>
        </div>

        <div className="stat-card">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Success Rate</p>
              <p className="text-3xl font-bold text-white">{successRate}%</p>
              <p className="text-xs text-green-400 mt-1">
                {formatNumber(stats.successful_runs)} / {formatNumber(stats.total_runs)}
              </p>
            </div>
            <div className="p-3 bg-green-500/10 rounded-xl">
              <CheckCircle className="w-6 h-6 text-green-400" />
            </div>
          </div>
        </div>

        <div className="stat-card">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Avg Runtime</p>
              <p className="text-3xl font-bold text-white">
                {formatDuration(stats.avg_runtime_seconds)}
              </p>
              <p className="text-xs text-gray-500 mt-1">Per execution</p>
            </div>
            <div className="p-3 bg-purple-500/10 rounded-xl">
              <Clock className="w-6 h-6 text-purple-400" />
            </div>
          </div>
        </div>

        <div className="stat-card">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Total API Cost</p>
              <p className="text-3xl font-bold text-white">{formatCurrency(totalCost)}</p>
              <p className="text-xs text-gray-500 mt-1">All time usage</p>
            </div>
            <div className="p-3 bg-yellow-500/10 rounded-xl">
              <DollarSign className="w-6 h-6 text-yellow-400" />
            </div>
          </div>
        </div>
      </div>

      {/* Additional Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="glass-card p-6">
          <div className="flex items-center gap-2 mb-2">
            <Cpu className="w-5 h-5 text-neon-cyan" />
            <h3 className="text-lg font-bold text-white">API Calls</h3>
          </div>
          <p className="text-3xl font-bold gradient-text">{formatNumber(stats.total_api_calls)}</p>
          <p className="text-sm text-gray-400 mt-1">Total API requests</p>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center gap-2 mb-2">
            <BarChart3 className="w-5 h-5 text-neon-purple" />
            <h3 className="text-lg font-bold text-white">Tokens Used</h3>
          </div>
          <p className="text-3xl font-bold gradient-text">{formatNumber(stats.total_tokens_used)}</p>
          <p className="text-sm text-gray-400 mt-1">Total tokens consumed</p>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center gap-2 mb-2">
            <Clock className="w-5 h-5 text-neon-blue" />
            <h3 className="text-lg font-bold text-white">Total Runtime</h3>
          </div>
          <p className="text-3xl font-bold gradient-text">
            {formatDuration(stats.total_runtime_seconds)}
          </p>
          <p className="text-sm text-gray-400 mt-1">Cumulative execution time</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Success Rate Pie Chart */}
        <div className="glass-card p-6">
          <h2 className="text-xl font-bold text-white mb-4">Run Status Distribution</h2>
          {statusData.some(d => d.value > 0) ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={statusData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {statusData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400">
              No data available
            </div>
          )}
        </div>

        {/* Tools Usage Bar Chart */}
        <div className="glass-card p-6">
          <h2 className="text-xl font-bold text-white mb-4">Tools Usage</h2>
          {toolsData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={toolsData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d2d3f" />
                <XAxis dataKey="name" stroke="#9ca3af" fontSize={12} />
                <YAxis stroke="#9ca3af" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1a1a24',
                    border: '1px solid #2d2d3f',
                    borderRadius: '8px',
                  }}
                />
                <Bar dataKey="count" fill="url(#colorGradient)" radius={[8, 8, 0, 0]} />
                <defs>
                  <linearGradient id="colorGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#3a86ff" />
                    <stop offset="100%" stopColor="#8338ec" />
                  </linearGradient>
                </defs>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400">
              No data available
            </div>
          )}
        </div>

        {/* API Costs */}
        <div className="glass-card p-6">
          <h2 className="text-xl font-bold text-white mb-4">API Costs Breakdown</h2>
          {costsData.length > 0 ? (
            <div className="space-y-3">
              {costsData.map((item) => (
                <div key={item.name}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-gray-300">{item.name}</span>
                    <span className="text-white font-semibold">{formatCurrency(item.cost)}</span>
                  </div>
                  <div className="h-2 bg-dark-700 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-yellow-500 to-orange-500"
                      style={{ width: `${(item.cost / totalCost) * 100}%` }}
                    ></div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400">
              No cost data available
            </div>
          )}
        </div>

        {/* Recent Runs */}
        <div className="glass-card p-6">
          <h2 className="text-xl font-bold text-white mb-4">Recent Runs</h2>
          <div className="space-y-2 max-h-64 overflow-y-auto custom-scrollbar">
            {runs.map((run) => (
              <div
                key={run.run_id}
                className="p-3 bg-dark-700/50 rounded-xl border border-white/5 hover:border-neon-blue/30 transition-colors"
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-semibold text-white">
                    {run.keywords} • {run.location}
                  </span>
                  <span className={`text-xs px-2 py-1 rounded-full border ${getStatusBadgeColor(run.status)}`}>
                    {run.status}
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span>{run.jobs_scraped} jobs • {run.documents_generated} docs</span>
                  {run.runtime_seconds && (
                    <span>{formatDuration(run.runtime_seconds)}</span>
                  )}
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {formatDateTime(run.started_at)}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
