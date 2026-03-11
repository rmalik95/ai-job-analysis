import { useState } from 'react';
import { Search, MapPin, FileText, Mail, Loader2, CheckCircle } from 'lucide-react';
import { api, JobSearchRequest, AgentRunResponse, createWebSocketConnection } from '../api/client';

export default function JobSearch() {
  const [formData, setFormData] = useState<JobSearchRequest>({
    keywords: 'Data Scientist',
    location: 'Remote',
    cv_path: 'sample_cv.txt',
    generate_documents: true,
    send_email: false,
  });

  const [isSearching, setIsSearching] = useState(false);
  const [currentRun, setCurrentRun] = useState<AgentRunResponse | null>(null);
  const [progress, setProgress] = useState<{
    message: string;
    progress: number;
    status: string;
  } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    try {
      setIsSearching(true);
      setProgress({ message: 'Initializing job search...', progress: 0, status: 'running' });
      
      // Start the search
      const run = await api.startJobSearch(formData);
      setCurrentRun(run);
      
      // Connect to WebSocket for real-time updates
      const ws = createWebSocketConnection((data) => {
        if (data.run_id === run.run_id) {
          setProgress({
            message: data.message || 'Processing...',
            progress: data.progress || 0,
            status: data.status || 'running',
          });
          
          if (data.type === 'run_complete' || data.type === 'run_error') {
            setIsSearching(false);
            setTimeout(() => {
              ws.close();
            }, 2000);
          }
        }
      });
      
      // Fallback: Poll for status if WebSocket fails
      const pollInterval = setInterval(async () => {
        try {
          const status = await api.getRunStatus(run.run_id);
          if (status.status !== 'running') {
            clearInterval(pollInterval);
            setIsSearching(false);
            setProgress({
              message: status.status === 'completed' 
                ? 'Job search completed successfully!' 
                : 'Job search failed',
              progress: 100,
              status: status.status,
            });
          }
        } catch (error) {
          console.error('Failed to poll status:', error);
        }
      }, 3000);
      
    } catch (error) {
      console.error('Failed to start job search:', error);
      setIsSearching(false);
      setProgress({ message: 'Failed to start job search', progress: 0, status: 'failed' });
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-4xl font-bold gradient-text mb-2">Job Search</h1>
        <p className="text-gray-400">Start a new AI-powered job search</p>
      </div>

      {/* Search Form */}
      <div className="glass-card p-8">
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Keywords */}
          <div>
            <label className="block text-sm font-semibold text-gray-300 mb-2">
              <Search className="w-4 h-4 inline mr-2" />
              Job Keywords
            </label>
            <input
              type="text"
              value={formData.keywords}
              onChange={(e) => setFormData({ ...formData, keywords: e.target.value })}
              className="cyber-input"
              placeholder="e.g., Data Scientist, Software Engineer, Product Manager"
              required
            />
            <p className="text-xs text-gray-500 mt-1">Enter job titles or keywords to search for</p>
          </div>

          {/* Location */}
          <div>
            <label className="block text-sm font-semibold text-gray-300 mb-2">
              <MapPin className="w-4 h-4 inline mr-2" />
              Location
            </label>
            <input
              type="text"
              value={formData.location}
              onChange={(e) => setFormData({ ...formData, location: e.target.value })}
              className="cyber-input"
              placeholder="e.g., Remote, London, Manchester"
              required
            />
            <p className="text-xs text-gray-500 mt-1">Preferred job location or "Remote"</p>
          </div>

          {/* CV Path */}
          <div>
            <label className="block text-sm font-semibold text-gray-300 mb-2">
              <FileText className="w-4 h-4 inline mr-2" />
              CV File Path
            </label>
            <input
              type="text"
              value={formData.cv_path}
              onChange={(e) => setFormData({ ...formData, cv_path: e.target.value })}
              className="cyber-input"
              placeholder="sample_cv.txt"
              required
            />
            <p className="text-xs text-gray-500 mt-1">Path to your CV file (relative to project root)</p>
          </div>

          {/* Options */}
          <div className="space-y-3">
            <label className="flex items-center gap-3 p-4 bg-dark-700/30 rounded-xl border border-white/5 hover:border-neon-blue/30 transition-colors cursor-pointer">
              <input
                type="checkbox"
                checked={formData.generate_documents}
                onChange={(e) => setFormData({ ...formData, generate_documents: e.target.checked })}
                className="w-5 h-5 rounded bg-dark-700 border-white/20 text-neon-blue focus:ring-neon-blue"
              />
              <div>
                <div className="text-white font-semibold">Generate Documents</div>
                <div className="text-xs text-gray-400">
                  Auto-generate cover letters and tailored CVs for high-match jobs (&gt;75%)
                </div>
              </div>
            </label>

            <label className="flex items-center gap-3 p-4 bg-dark-700/30 rounded-xl border border-white/5 hover:border-neon-blue/30 transition-colors cursor-pointer">
              <input
                type="checkbox"
                checked={formData.send_email}
                onChange={(e) => setFormData({ ...formData, send_email: e.target.checked })}
                className="w-5 h-5 rounded bg-dark-700 border-white/20 text-neon-blue focus:ring-neon-blue"
              />
              <div>
                <div className="text-white font-semibold flex items-center gap-2">
                  <Mail className="w-4 h-4" />
                  Send Email Digest
                </div>
                <div className="text-xs text-gray-400">
                  Email summary of results after completion
                </div>
              </div>
            </label>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={isSearching}
            className="w-full neon-button disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSearching ? (
              <>
                <Loader2 className="w-5 h-5 inline mr-2 animate-spin" />
                Searching Jobs...
              </>
            ) : (
              <>
                <Search className="w-5 h-5 inline mr-2" />
                Start Job Search
              </>
            )}
          </button>
        </form>
      </div>

      {/* Progress Display */}
      {progress && (
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-bold text-white">Search Progress</h3>
            {progress.status === 'completed' ? (
              <CheckCircle className="w-6 h-6 text-green-400" />
            ) : progress.status === 'running' ? (
              <Loader2 className="w-6 h-6 text-neon-blue animate-spin" />
            ) : (
              <div className="w-6 h-6 text-red-400">✕</div>
            )}
          </div>
          
          <p className="text-gray-300 mb-4">{progress.message}</p>
          
          {/* Progress Bar */}
          <div className="h-3 bg-dark-700 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all duration-500 ${
                progress.status === 'completed'
                  ? 'bg-gradient-to-r from-green-500 to-emerald-500'
                  : progress.status === 'failed'
                  ? 'bg-gradient-to-r from-red-500 to-pink-500'
                  : 'bg-gradient-to-r from-neon-blue to-neon-purple'
              }`}
              style={{ width: `${progress.progress}%` }}
            ></div>
          </div>
          
          <div className="text-right text-sm text-gray-400 mt-2">
            {progress.progress}%
          </div>

          {currentRun && (
            <div className="mt-4 p-3 bg-dark-700/30 rounded-xl">
              <p className="text-xs text-gray-400">Run ID: {currentRun.run_id}</p>
              <p className="text-xs text-gray-400 mt-1">
                Started: {new Date(currentRun.started_at).toLocaleString()}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Info Box */}
      <div className="glass-card p-6 border-l-4 border-neon-blue">
        <h3 className="text-lg font-bold text-white mb-3">How it Works</h3>
        <ol className="space-y-2 text-gray-300 text-sm">
          <li className="flex gap-2">
            <span className="text-neon-blue font-bold">1.</span>
            <span>The AI agent scrapes jobs from Reed, LinkedIn, Indeed, and Totaljobs</span>
          </li>
          <li className="flex gap-2">
            <span className="text-neon-purple font-bold">2.</span>
            <span>Deduplicates and filters out previously seen jobs</span>
          </li>
          <li className="flex gap-2">
            <span className="text-neon-cyan font-bold">3.</span>
            <span>Analyzes each job against your CV using AI embeddings (match score 0-100)</span>
          </li>
          <li className="flex gap-2">
            <span className="text-neon-pink font-bold">4.</span>
            <span>Generates tailored cover letters and CVs for high-confidence matches (&gt;75%)</span>
          </li>
          <li className="flex gap-2">
            <span className="text-neon-yellow font-bold">5.</span>
            <span>Creates an Excel report and optionally sends an email digest</span>
          </li>
        </ol>
      </div>
    </div>
  );
}
