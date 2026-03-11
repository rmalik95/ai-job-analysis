import { useEffect, useState } from 'react';
import {
  Briefcase,
  ExternalLink,
  CheckCircle,
  Star,
  FileText,
  Filter,
  Search,
  MapPin,
  Building2,
  DollarSign,
  Calendar,
  StickyNote,
  Award,
  Clock,
  XCircle,
  Target,
  TrendingUp,
  Sparkles,
} from 'lucide-react';
import { api, JobApplication } from '../api/client';
import {
  formatDate,
  getMatchScoreColor,
  getMatchScoreBadgeColor,
} from '../lib/utils';

const APPLICATION_STATUSES = [
  { value: 'new', label: 'New', icon: Target, color: 'slate', gradient: 'from-slate-500 to-slate-600' },
  { value: 'applied', label: 'Applied', icon: CheckCircle, color: 'blue', gradient: 'from-blue-500 to-blue-600' },
  { value: 'interviewing', label: 'Interviewing', icon: Calendar, color: 'purple', gradient: 'from-purple-500 to-purple-600' },
  { value: 'offer', label: 'Offer', icon: Award, color: 'amber', gradient: 'from-amber-500 to-amber-600' },
  { value: 'rejected', label: 'Rejected', icon: XCircle, color: 'red', gradient: 'from-red-500 to-red-600' },
  { value: 'accepted', label: 'Accepted', icon: Star, color: 'emerald', gradient: 'from-emerald-500 to-emerald-600' },
];

const formatSalary = (job: JobApplication): string => {
  if (job.salary_raw && job.salary_raw !== 'Not listed') {
    return job.salary_raw;
  }
  
  if (job.salary_min || job.salary_max) {
    const currency = job.salary_currency === 'GBP' ? '£' : job.salary_currency === 'USD' ? '$' : job.salary_currency + ' ';
    
    if (job.salary_min && job.salary_max && job.salary_min !== job.salary_max) {
      return `${currency}${job.salary_min.toLocaleString()} - ${currency}${job.salary_max.toLocaleString()}`;
    } else if (job.salary_min) {
      return `${currency}${job.salary_min.toLocaleString()}`;
    } else if (job.salary_max) {
      return `${currency}${job.salary_max.toLocaleString()}`;
    }
  }
  
  return 'Not listed';
};

export default function Applications() {
  const [jobs, setJobs] = useState<JobApplication[]>([]);
  const [filteredJobs, setFilteredJobs] = useState<JobApplication[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedJob, setSelectedJob] = useState<JobApplication | null>(null);
  
  // Filters
  const [statusFilter] = useState<string>('all');
  const [applicationStatusFilter, setApplicationStatusFilter] = useState<string>('all');
  const [minScoreFilter, setMinScoreFilter] = useState<number>(0);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [minSalaryFilter, setMinSalaryFilter] = useState<number>(0);

  // Edit modes
  const [editingNotes, setEditingNotes] = useState(false);
  const [notesText, setNotesText] = useState('');
  const [editingInterview, setEditingInterview] = useState(false);
  const [interviewDate, setInterviewDate] = useState('');

  useEffect(() => {
    loadJobs();
  }, []);

  useEffect(() => {
    applyFilters();
  }, [jobs, statusFilter, applicationStatusFilter, minScoreFilter, searchQuery, minSalaryFilter]);

  useEffect(() => {
    if (selectedJob) {
      setNotesText(selectedJob.notes || '');
      setInterviewDate(selectedJob.interview_date || '');
    }
  }, [selectedJob]);

  const loadJobs = async () => {
    try {
      setLoading(true);
      const data = await api.listJobs(200);
      setJobs(data);
    } catch (error) {
      console.error('Failed to load jobs:', error);
    } finally {
      setLoading(false);
    }
  };

  const applyFilters = () => {
    let filtered = [...jobs];

    if (statusFilter !== 'all') {
      filtered = filtered.filter(job => job.status === statusFilter);
    }

    if (applicationStatusFilter !== 'all') {
      filtered = filtered.filter(job => job.application_status === applicationStatusFilter);
    }

    if (minScoreFilter > 0) {
      filtered = filtered.filter(job => (job.match_score || 0) >= minScoreFilter);
    }

    if (minSalaryFilter > 0) {
      filtered = filtered.filter(job => 
        (job.salary_min && job.salary_min >= minSalaryFilter) ||
        (job.salary_max && job.salary_max >= minSalaryFilter)
      );
    }

    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        job =>
          job.title.toLowerCase().includes(query) ||
          job.company.toLowerCase().includes(query) ||
          job.location.toLowerCase().includes(query)
      );
    }

    setFilteredJobs(filtered);
  };



  const handleApplicationStatusChange = async (jobId: number, newStatus: string) => {
    try {
      await api.updateApplicationStatus(jobId, newStatus);
      setJobs(jobs.map(job => 
        job.id === jobId ? { 
          ...job, 
          application_status: newStatus,
          applied: newStatus === 'applied' || job.applied
        } : job
      ));
      if (selectedJob?.id === jobId) {
        setSelectedJob({ 
          ...selectedJob, 
          application_status: newStatus,
          applied: newStatus === 'applied' || selectedJob.applied
        });
      }
    } catch (error) {
      console.error('Failed to update application status:', error);
    }
  };

  const handleNotesUpdate = async () => {
    if (!selectedJob) return;
    
    try {
      await api.updateJobNotes(selectedJob.id!, notesText);
      const updatedJob = { ...selectedJob, notes: notesText };
      setJobs(jobs.map(job => job.id === selectedJob.id ? updatedJob : job));
      setSelectedJob(updatedJob);
      setEditingNotes(false);
    } catch (error) {
      console.error('Failed to update notes:', error);
    }
  };

  const handleInterviewUpdate = async () => {
    if (!selectedJob) return;
    
    try {
      await api.updateJobInterview(selectedJob.id!, interviewDate || undefined);
      const updatedJob = { ...selectedJob, interview_date: interviewDate };
      setJobs(jobs.map(job => job.id === selectedJob.id ? updatedJob : job));
      setSelectedJob(updatedJob);
      setEditingInterview(false);
    } catch (error) {
      console.error('Failed to update interview date:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="loading-spinner w-12 h-12 animate-pulse-glow"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-slide-up">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-5xl font-bold gradient-text mb-3 flex items-center gap-3">
            <Sparkles className="w-10 h-10" />
            Applications
          </h1>
          <p className="text-gray-400 text-lg">Manage your job applications with powerful CRM features</p>
        </div>
        <button onClick={loadJobs} className="neon-button">
          <TrendingUp className="w-5 h-5 inline mr-2" />
          Refresh
        </button>
      </div>

      {/* Stats Overview -Enhanced */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {[
          { label: 'Total', count: jobs.length, icon: Briefcase, gradient: 'from-violet-500 to-fuchsia-500' },
          { label: 'Applied', count: jobs.filter(j => j.application_status === 'applied').length, icon: CheckCircle, gradient: 'from-blue-500 to-cyan-500' },
          { label: 'Interviewing', count: jobs.filter(j => j.application_status === 'interviewing').length, icon: Calendar, gradient: 'from-purple-500 to-pink-500' },
          { label: 'Offers', count: jobs.filter(j => j.application_status === 'offer').length, icon: Award, gradient: 'from-amber-500 to-orange-500' },
          { label: 'Accepted', count: jobs.filter(j => j.application_status === 'accepted').length, icon: Star, gradient: 'from-emerald-500 to-teal-500' },
          { label: 'High Match', count: jobs.filter(j => (j.match_score || 0) >= 75).length, icon: TrendingUp, gradient: 'from-cyan-500 to-blue-500' },
        ].map((stat, idx) => (
          <div key={stat.label} className="stat-card group animate-slide-up z-10" style={{ animationDelay: `${idx * 50}ms` }}>
            <div className="flex items-center justify-between mb-2 relative z-10">
              <stat.icon className={`w-6 h-6 bg-gradient-to-r ${stat.gradient} text-transparent`} style={{ WebkitMaskImage: 'linear-gradient(black, black)', maskImage: 'linear-gradient(black, black)' }} />
              <p className={`text-3xl font-bold bg-gradient-to-r ${stat.gradient} bg-clip-text text-transparent`}>
                {stat.count}
              </p>
            </div>
            <p className="text-gray-400 text-sm font-medium relative z-10">{stat.label}</p>
          </div>
        ))}
      </div>

      {/* Enhanced Filters */}
      <div className="glass-card p-6">
        <div className="flex items-center gap-2 mb-4">
          <Filter className="w-5 h-5 text-violet-400" />
          <h3 className="text-lg font-semibold text-white">Filters</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="relative group">
            <Search className="absolute left-3 top-3.5 w-5 h-5 text-gray-400 group-focus-within:text-violet-400 transition-colors" />
            <input
              type="text"
              placeholder="Search jobs..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="cyber-input pl-10"
            />
          </div>

          <select
            value={applicationStatusFilter}
            onChange={(e) => setApplicationStatusFilter(e.target.value)}
            className="cyber-input"
          >
            <option value="all">All Pipeline Stages</option>
            {APPLICATION_STATUSES.map(status => (
              <option key={status.value} value={status.value}>{status.label}</option>
            ))}
          </select>

          <select
            value={minScoreFilter}
            onChange={(e) => setMinScoreFilter(Number(e.target.value))}
            className="cyber-input"
          >
            <option value="0">All Match Scores</option>
            <option value="60">60%+ Match</option>
            <option value="75">75%+ Match</option>
            <option value="85">85%+ Match</option>
          </select>

          <select
            value={minSalaryFilter}
            onChange={(e) => setMinSalaryFilter(Number(e.target.value))}
            className="cyber-input"
          >
            <option value="0">All Salaries</option>
            <option value="30000">£30k+</option>
            <option value="50000">£50k+</option>
            <option value="70000">£70k+</option>
            <option value="100000">£100k+</option>
          </select>

          <div className="flex items-center justify-center glass-card px-4 py-2 border-violet-500/20">
            <span className="text-violet-300 font-semibold">
              {filteredJobs.length} results
            </span>
          </div>
        </div>
      </div>

      {/* Jobs Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Jobs List */}
        <div className="space-y-4 max-h-[800px] overflow-y-auto custom-scrollbar">
          {filteredJobs.map((job, idx) => {
            const statusConfig = APPLICATION_STATUSES.find(s => s.value === job.application_status) || APPLICATION_STATUSES[0];
            const StatusIcon = statusConfig.icon;
            
            return (
              <div
                key={job.id}
                onClick={() => setSelectedJob(job)}
                className={`glass-card-hover p-5 cursor-pointer animate-slide-up ${
                  selectedJob?.id === job.id
                    ? 'border-violet-500 bg-violet-500/10 shadow-xl shadow-violet-500/20'
                    : ''
                }`}
                style={{ animationDelay: `${idx * 30}ms` }}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1">
                    <h3 className="font-bold text-white text-lg mb-1 line-clamp-2">{job.title}</h3>
                    <p className="text-gray-300 flex items-center gap-2 mb-1">
                      <Building2 className="w-4 h-4 flex-shrink-0" />
                      {job.company}
                    </p>
                  </div>
                  {job.match_score !== null && job.match_score !== undefined && (
                    <div className="ml-3">
                      <div className={`px-3 py-1.5 rounded-full text-sm font-bold border-2 ${getMatchScoreBadgeColor(job.match_score)}`}>
                        {job.match_score.toFixed(0)}%
                      </div>
                    </div>
                  )}
                </div>

                <div className="space-y-2 mb-3">
                  <p className="text-gray-400 text-sm flex items-center gap-2">
                    <MapPin className="w-4 h-4 flex-shrink-0" />
                    {job.location}
                  </p>
                  <p className="text-emerald-400 text-sm font-semibold flex items-center gap-2">
                    <DollarSign className="w-4 h-4 flex-shrink-0" />
                    {formatSalary(job)}
                  </p>
                </div>

                <div className="flex items-center gap-2 flex-wrap">
                  <span className={`badge badge-${statusConfig.color} flex items-center gap-1.5`}>
                    <StatusIcon className="w-3.5 h-3.5" />
                    {statusConfig.label}
                  </span>
                  <span className="px-2.5 py-1 rounded-full text-xs bg-slate-600/20 text-slate-300 border border-slate-500/30">
                    {job.source}
                  </span>
                  {job.cover_letter_path && (
                    <span title="Documents generated">
                      <FileText className="w-4 h-4 text-cyan-400 animate-float" />
                    </span>
                  )}
                  {job.interview_date && (
                    <span title="Interview scheduled">
                      <Calendar className="w-4 h-4 text-purple-400 animate-pulse" />
                    </span>
                  )}
                  {job.notes && (
                    <span title="Has notes">
                      <StickyNote className="w-4 h-4 text-amber-400" />
                    </span>
                  )}
                </div>

                <p className="text-gray-500 text-xs mt-3">
                  <Clock className="w-3 h-3 inline mr-1" />
                  {formatDate(job.scraped_at)}
                </p>
              </div>
            );
          })}

          {filteredJobs.length === 0 && (
            <div className="glass-card p-12 text-center">
              <Briefcase className="w-16 h-16 text-gray-600 mx-auto mb-4 opacity-50" />
              <p className="text-gray-400">No jobs found matching your filters</p>
            </div>
          )}
        </div>

        {/* Job Details Panel */}
        <div className="sticky top-6">
          {selectedJob ? (
            <div className="glass-card p-6 space-y-5 max-h-[800px] overflow-y-auto custom-scrollbar animate-slide-up">
              {/* Title Section */}
              <div className="pb-4 border-b border-white/10">
                <h2 className="text-3xl font-bold text-white mb-2">{selectedJob.title}</h2>
                <p className="text-xl text-gray-300 mb-1 flex items-center gap-2">
                  <Building2 className="w-5 h-5" />
                  {selectedJob.company}
                </p>
                <p className="text-gray-400 flex items-center gap-2">
                  <MapPin className="w-4 h-4" />
                  {selectedJob.location}
                </p>
              </div>

              {/* Salary Card */}
              <div className="p-4 rounded-xl bg-gradient-to-br from-emerald-500/10 to-teal-500/10 border border-emerald-500/20 hover:border-emerald-500/40 transition-all">
                <div className="flex items-center gap-2 mb-2">
                  <DollarSign className="w-6 h-6 text-emerald-400" />
                  <span className="text-gray-300 font-semibold">Salary Range</span>
                </div>
                <p className="text-2xl font-bold bg-gradient-to-r from-emerald-400 to-teal-400 bg-clip-text text-transparent">
                  {formatSalary(selectedJob)}
                </p>
              </div>

              {/* Match Score */}
              {selectedJob.match_score !== null && selectedJob.match_score !== undefined && (
                <div className="p-4 rounded-xl bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 border border-violet-500/20">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-gray-300 font-semibold">AI Match Score</span>
                    <span className={`text-3xl font-bold ${getMatchScoreColor(selectedJob.match_score)}`}>
                      {selectedJob.match_score.toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-3 bg-slate-700/50 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-violet-500 via-fuchsia-500 to-cyan-500 transition-all duration-500"
                      style={{ width: `${selectedJob.match_score}%` }}
                    ></div>
                  </div>
                </div>
              )}

              {/* Application Pipeline */}
              <div>
                <h3 className="text-sm font-semibold text-gray-300 mb-3 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4" />
                  Application Pipeline
                </h3>
                <div className="grid grid-cols-2 gap-2">
                  {APPLICATION_STATUSES.map((status) => {
                    const Icon = status.icon;
                    const isActive = selectedJob.application_status === status.value;
                    return (
                      <button
                        key={status.value}
                        onClick={() => handleApplicationStatusChange(selectedJob.id!, status.value)}
                        className={`p-3 rounded-xl border-2 transition-all duration-300 ${
                          isActive
                            ? `bg-gradient-to-r ${status.gradient} text-white border-transparent shadow-lg`
                            : 'bg-white/5 text-gray-400 border-white/10 hover:border-white/20 hover:bg-white/10'
                        }`}
                      >
                        <Icon className="w-4 h-4 inline mr-2" />
                        <span className="font-semibold text-sm">{status.label}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Interview Date */}
              <div>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-semibold text-gray-300 flex items-center gap-2">
                    <Calendar className="w-4 h-4" />
                    Interview Date
                  </h3>
                  {!editingInterview && (
                    <button
                      onClick={() => setEditingInterview(true)}
                      className="text-xs text-violet-400 hover:text-violet-300 transition-colors"
                    >
                      {selectedJob.interview_date ? 'Edit' : 'Set Date'}
                    </button>
                  )}
                </div>
                {editingInterview ? (
                  <div className="space-y-2">
                    <input
                      type="datetime-local"
                      value={interviewDate}
                      onChange={(e) => setInterviewDate(e.target.value)}
                      className="cyber-input"
                    />
                    <div className="flex gap-2">
                      <button
                        onClick={handleInterviewUpdate}
                        className="neon-button-secondary flex-1"
                      >
                        Save
                      </button>
                      <button
                        onClick={() => setEditingInterview(false)}
                        className="px-4 py-2 bg-red-500/20 text-red-300 rounded-xl hover:bg-red-500/30 border border-red-500/30 transition-all"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="p-3 bg-white/5 rounded-xl border border-white/10">
                    {selectedJob.interview_date ? (
                      <p className="text-purple-400 font-semibold flex items-center gap-2">
                        <Calendar className="w-4 h-4" />
                        {formatDate(selectedJob.interview_date)}
                      </p>
                    ) : (
                      <p className="text-gray-500 text-sm">No interview scheduled</p>
                    )}
                  </div>
                )}
              </div>

              {/* Notes */}
              <div>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-semibold text-gray-300 flex items-center gap-2">
                    <StickyNote className="w-4 h-4" />
                    Notes
                  </h3>
                  {!editingNotes && (
                    <button
                      onClick={() => setEditingNotes(true)}
                      className="text-xs text-violet-400 hover:text-violet-300 transition-colors"
                    >
                      {selectedJob.notes ? 'Edit' : 'Add Notes'}
                    </button>
                  )}
                </div>
                {editingNotes ? (
                  <div className="space-y-2">
                    <textarea
                      value={notesText}
                      onChange={(e) => setNotesText(e.target.value)}
                      className="cyber-input h-32 resize-none"
                      placeholder="Add your notes about this application..."
                    />
                    <div className="flex gap-2">
                      <button
                        onClick={handleNotesUpdate}
                        className="neon-button-secondary flex-1"
                      >
                        Save Notes
                      </button>
                      <button
                        onClick={() => setEditingNotes(false)}
                        className="px-4 py-2 bg-red-500/20 text-red-300 rounded-xl hover:bg-red-500/30 border border-red-500/30 transition-all"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="p-3 bg-white/5 rounded-xl border border-white/10 max-h-32 overflow-y-auto custom-scrollbar">
                    {selectedJob.notes ? (
                      <p className="text-gray-300 text-sm whitespace-pre-wrap">{selectedJob.notes}</p>
                    ) : (
                      <p className="text-gray-500 text-sm">No notes yet</p>
                    )}
                  </div>
                )}
              </div>

              {/* Actions */}
              <div className="space-y-3 pt-4 border-t border-white/10">
                <a
                  href={selectedJob.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="neon-button w-full flex items-center justify-center gap-2"
                >
                  View Job Posting
                  <ExternalLink className="w-4 h-4" />
                </a>

                {selectedJob.cover_letter_path && (
                  <button className="w-full px-4 py-3 bg-gradient-to-r from-cyan-600/20 to-blue-600/20 text-cyan-300 border border-cyan-500/30 rounded-xl hover:from-cyan-600/30 hover:to-blue-600/30 transition-all flex items-center justify-center gap-2">
                    <FileText className="w-4 h-4" />
                    View Generated Documents
                  </button>
                )}
              </div>

              {/* Description */}
              <div>
                <h3 className="text-lg font-bold text-white mb-3">Job Description</h3>
                <div className="max-h-48 overflow-y-auto custom-scrollbar p-4 bg-white/5 rounded-xl border border-white/10">
                  <p className="text-gray-300 text-sm whitespace-pre-wrap leading-relaxed">
                    {selectedJob.description || 'No description available'}
                  </p>
                </div>
              </div>

              {/* Metadata */}
              <div className="text-xs text-gray-500 space-y-1 pt-4 border-t border-white/10">
                <p className="flex items-center gap-2">
                  <span className="text-gray-400">Source:</span>
                  <span className="text-white/60">{selectedJob.source}</span>
                </p>
                <p className="flex items-center gap-2">
                  <span className="text-gray-400">Scraped:</span>
                  <span className="text-white/60">{formatDate(selectedJob.scraped_at)}</span>
                </p>
                {selectedJob.applied_at && (
                  <p className="flex items-center gap-2">
                    <span className="text-gray-400">Applied:</span>
                    <span className="text-white/60">{formatDate(selectedJob.applied_at)}</span>
                  </p>
                )}
                {selectedJob.last_updated && (
                  <p className="flex items-center gap-2">
                    <span className="text-gray-400">Last Updated:</span>
                    <span className="text-white/60">{formatDate(selectedJob.last_updated)}</span>
                  </p>
                )}
              </div>
            </div>
          ) : (
            <div className="glass-card p-16 text-center animate-float">
              <Briefcase className="w-20 h-20 text-violet-500/30 mx-auto mb-4" />
              <p className="text-gray-400 text-lg">Select a job to view details</p>
              <p className="text-gray-500 text-sm mt-2">Click on any job card to get started</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
