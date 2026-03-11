/**
 * API client for AutoApply AI Agent backend
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Types
export interface JobSearchRequest {
  keywords: string;
  location: string;
  cv_path?: string;
  generate_documents?: boolean;
  send_email?: boolean;
}

export interface AgentRunResponse {
  run_id: string;
  status: string;
  message: string;
  started_at: string;
}

export interface JobApplication {
  id: number;
  title: string;
  company: string;
  location: string;
  source: string;
  url: string;
  description: string;
  match_score?: number;
  cover_letter_path?: string;
  cv_path?: string;
  applied: boolean;
  applied_at?: string;
  scraped_at: string;
  status: string;
  
  // Salary Intelligence fields
  salary_min?: number;
  salary_max?: number;
  salary_currency?: string;
  salary_raw?: string;
  
  // Application Tracking CRM fields
  application_status?: string;
  interview_date?: string;
  notes?: string;
  last_updated?: string;
}

export interface DashboardStats {
  total_jobs_scraped: number;
  total_applications: number;
  high_match_jobs: number;
  documents_generated: number;
  avg_match_score: number;
  scraper_stats: Record<string, number>;
  recent_activity: Array<{
    run_id: string;
    status: string;
    keywords: string;
    started_at: string;
    completed_at?: string;
    jobs_scraped: number;
  }>;
}

export interface AgentStats {
  total_runs: number;
  successful_runs: number;
  failed_runs: number;
  total_runtime_seconds: number;
  avg_runtime_seconds: number;
  total_api_calls: number;
  total_tokens_used: number;
  last_run_at?: string;
  tools_usage: Record<string, number>;
  api_costs: Record<string, number>;
}

export interface AgentRun {
  run_id: string;
  status: string;
  keywords: string;
  location: string;
  started_at: string;
  completed_at?: string;
  runtime_seconds?: number;
  jobs_scraped: number;
  jobs_matched: number;
  documents_generated: number;
}

// API Functions
export const api = {
  // Job Search
  startJobSearch: async (request: JobSearchRequest): Promise<AgentRunResponse> => {
    const response = await apiClient.post<AgentRunResponse>('/api/jobs/search', request);
    return response.data;
  },

  // Runs
  getRunStatus: async (runId: string): Promise<AgentRun> => {
    const response = await apiClient.get<AgentRun>(`/api/runs/${runId}`);
    return response.data;
  },

  listRuns: async (limit = 50, status?: string): Promise<AgentRun[]> => {
    const response = await apiClient.get<AgentRun[]>('/api/runs', {
      params: { limit, status },
    });
    return response.data;
  },

  // Jobs
  listJobs: async (
    limit = 100,
    status?: string,
    minMatchScore?: number
  ): Promise<JobApplication[]> => {
    const response = await apiClient.get<JobApplication[]>('/api/jobs', {
      params: { limit, status, min_match_score: minMatchScore },
    });
    return response.data;
  },

  markJobApplied: async (jobId: number): Promise<void> => {
    await apiClient.post(`/api/jobs/${jobId}/apply`);
  },

  updateJobStatus: async (jobId: number, status: string): Promise<void> => {
    await apiClient.post(`/api/jobs/${jobId}/status`, null, {
      params: { status },
    });
  },

  getJobDocuments: async (jobId: number): Promise<{
    job_id: number;
    cover_letter_path?: string;
    cv_path?: string;
    has_documents: boolean;
  }> => {
    const response = await apiClient.get(`/api/jobs/${jobId}/documents`);
    return response.data;
  },

  // Salary Intelligence & Application Tracking CRM
  updateJobSalary: async (jobId: number, salaryData: {
    salary_min?: number;
    salary_max?: number;
    salary_currency?: string;
    salary_raw?: string;
  }): Promise<void> => {
    await apiClient.patch(`/api/jobs/${jobId}/salary`, salaryData);
  },

  updateJobInterview: async (jobId: number, interviewDate?: string): Promise<void> => {
    await apiClient.patch(`/api/jobs/${jobId}/interview`, {
      interview_date: interviewDate,
    });
  },

  updateJobNotes: async (jobId: number, notes: string): Promise<void> => {
    await apiClient.patch(`/api/jobs/${jobId}/notes`, { notes });
  },

  updateApplicationStatus: async (jobId: number, applicationStatus: string): Promise<void> => {
    await apiClient.patch(`/api/jobs/${jobId}/application-status`, {
      application_status: applicationStatus,
    });
  },

  filterJobs: async (filters: {
    status?: string;
    application_status?: string;
    min_salary?: number;
    max_salary?: number;
    min_match_score?: number;
    source?: string;
    location?: string;
    limit?: number;
  }): Promise<JobApplication[]> => {
    const response = await apiClient.get<JobApplication[]>('/api/jobs/filter', {
      params: filters,
    });
    return response.data;
  },

  // Dashboard
  getDashboardStats: async (): Promise<DashboardStats> => {
    const response = await apiClient.get<DashboardStats>('/api/dashboard/stats');
    return response.data;
  },

  // Agent Stats
  getAgentStats: async (): Promise<AgentStats> => {
    const response = await apiClient.get<AgentStats>('/api/agent/stats');
    return response.data;
  },

  // Health
  healthCheck: async (): Promise<{ status: string; timestamp: string; active_runs: number }> => {
    const response = await apiClient.get('/health');
    return response.data;
  },
};

// WebSocket connection for real-time updates
export const createWebSocketConnection = (
  onMessage: (data: any) => void,
  onError?: (error: Event) => void
) => {
  const wsUrl = API_BASE_URL.replace('http', 'ws') + '/ws';
  const ws = new WebSocket(wsUrl);

  ws.onopen = () => {
    console.log('WebSocket connected');
  };

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage(data);
    } catch (error) {
      console.error('Failed to parse WebSocket message:', error);
    }
  };

  ws.onerror = (error) => {
    console.error('WebSocket error:', error);
    if (onError) onError(error);
  };

  ws.onclose = () => {
    console.log('WebSocket disconnected');
  };

  return ws;
};

export default api;
