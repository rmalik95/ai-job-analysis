import { useEffect, useState } from 'react';
import {
  Briefcase,
  CheckCircle,
  Star,
  FileText,
  TrendingUp,
  Clock,
  Database,
  Zap,
} from 'lucide-react';
import { api, DashboardStats } from '../api/client';
import { formatNumber, formatDate, getRelativeTime } from '../lib/utils';

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardStats();
  }, []);

  const loadDashboardStats = async () => {
    try {
      setLoading(true);
      const data = await api.getDashboardStats();
      setStats(data);
    } catch (error) {
      console.error('Failed to load dashboard stats:', error);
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
        <p className="text-gray-400">Failed to load dashboard data</p>
      </div>
    );
  }

  const statCards = [
    {
      title: 'Total Jobs Scraped',
      value: formatNumber(stats.total_jobs_scraped),
      icon: Database,
      color: 'from-blue-500 to-cyan-500',
      bgColor: 'bg-blue-500/10',
    },
    {
      title: 'Applications Submitted',
      value: formatNumber(stats.total_applications),
      icon: CheckCircle,
      color: 'from-green-500 to-emerald-500',
      bgColor: 'bg-green-500/10',
    },
    {
      title: 'High Match Jobs (>75%)',
      value: formatNumber(stats.high_match_jobs),
      icon: Star,
      color: 'from-yellow-500 to-orange-500',
      bgColor: 'bg-yellow-500/10',
    },
    {
      title: 'Documents Generated',
      value: formatNumber(stats.documents_generated),
      icon: FileText,
      color: 'from-purple-500 to-pink-500',
      bgColor: 'bg-purple-500/10',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-4xl font-bold gradient-text mb-2">Dashboard</h1>
          <p className="text-gray-400">Overview of your job application automation</p>
        </div>
        <button onClick={loadDashboardStats} className="neon-button">
          <Zap className="w-5 h-5 inline mr-2" />
          Refresh
        </button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.title} className="stat-card group hover:scale-105 transition-transform">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-gray-400 text-sm mb-1">{card.title}</p>
                  <p className="text-3xl font-bold text-white">{card.value}</p>
                </div>
                <div className={`p-3 ${card.bgColor} rounded-xl`}>
                  <Icon className={`w-6 h-6 bg-gradient-to-r ${card.color} bg-clip-text text-transparent`} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Average Match Score */}
      <div className="glass-card p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-white">Average Match Score</h2>
          <TrendingUp className="w-5 h-5 text-neon-cyan" />
        </div>
        <div className="flex items-end gap-4">
          <div className="text-5xl font-bold gradient-text">
            {stats.avg_match_score.toFixed(1)}%
          </div>
          <div className="mb-2 text-gray-400">Overall quality of matches</div>
        </div>
        <div className="mt-4 h-2 bg-dark-700 rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-neon-blue via-neon-purple to-neon-pink"
            style={{ width: `${stats.avg_match_score}%` }}
          ></div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Scraper Stats */}
        <div className="glass-card p-6">
          <h2 className="text-xl font-bold text-white mb-4">Jobs by Source</h2>
          <div className="space-y-3">
            {Object.entries(stats.scraper_stats).map(([source, count]) => {
              const percentage = (count / stats.total_jobs_scraped) * 100;
              return (
                <div key={source}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-gray-300 capitalize">{source}</span>
                    <span className="text-white font-semibold">{formatNumber(count)}</span>
                  </div>
                  <div className="h-2 bg-dark-700 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-neon-blue to-neon-cyan"
                      style={{ width: `${percentage}%` }}
                    ></div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Recent Activity */}
        <div className="glass-card p-6">
          <div className="flex items-center gap-2 mb-4">
            <Clock className="w-5 h-5 text-neon-purple" />
            <h2 className="text-xl font-bold text-white">Recent Activity</h2>
          </div>
          <div className="space-y-3 max-h-64 overflow-y-auto custom-scrollbar">
            {stats.recent_activity.map((activity) => (
              <div
                key={activity.run_id}
                className="p-3 bg-dark-700/50 rounded-xl border border-white/5 hover:border-neon-blue/30 transition-colors"
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-semibold text-white">{activity.keywords}</span>
                  <span
                    className={`text-xs px-2 py-1 rounded-full ${
                      activity.status === 'completed'
                        ? 'bg-green-500/20 text-green-400'
                        : activity.status === 'running'
                        ? 'bg-yellow-500/20 text-yellow-400'
                        : 'bg-red-500/20 text-red-400'
                    }`}
                  >
                    {activity.status}
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs text-gray-400">
                  <span>{formatNumber(activity.jobs_scraped)} jobs found</span>
                  <span>{getRelativeTime(activity.started_at)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
