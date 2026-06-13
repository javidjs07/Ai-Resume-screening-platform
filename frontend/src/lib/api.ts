import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_BASE_URL}/api/v1`,
      headers: { 'Content-Type': 'application/json' },
      timeout: 30000,
    });

    this.client.interceptors.request.use((config) => {
      if (typeof window !== 'undefined') {
        const token = localStorage.getItem('access_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
      }
      return config;
    });

    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const original = error.config;
        if (error.response?.status === 401 && !original._retry) {
          original._retry = true;
          try {
            const refreshToken = localStorage.getItem('refresh_token');
            if (refreshToken) {
              const response = await this.client.post('/auth/refresh', { refresh_token: refreshToken });
              const { access_token, refresh_token } = response.data;
              localStorage.setItem('access_token', access_token);
              localStorage.setItem('refresh_token', refresh_token);
              original.headers.Authorization = `Bearer ${access_token}`;
              return this.client(original);
            }
          } catch {
            if (typeof window !== 'undefined') {
              localStorage.removeItem('access_token');
              localStorage.removeItem('refresh_token');
              window.location.href = '/auth/login';
            }
          }
        }
        return Promise.reject(error);
      }
    );
  }

  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.get(url, config);
    return response.data;
  }

  async post<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.post(url, data, config);
    return response.data;
  }

  async put<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.put(url, data, config);
    return response.data;
  }

  async patch<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.patch(url, data, config);
    return response.data;
  }

  async delete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.delete(url, config);
    return response.data;
  }

  async uploadFile<T>(url: string, formData: FormData, onProgress?: (progress: number) => void): Promise<T> {
    const response: AxiosResponse<T> = await this.client.post(url, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(percentCompleted);
        }
      },
    });
    return response.data;
  }
}

export const apiClient = new ApiClient();

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    apiClient.post<{ access_token: string; refresh_token: string; token_type: string; expires_in: number }>(
      '/auth/login', { email, password }
    ),
  register: (data: { email: string; password: string; full_name: string; role?: string }) =>
    apiClient.post('/auth/register', data),
  logout: () => apiClient.post('/auth/logout'),
  me: () => apiClient.get<User>('/auth/me'),
  changePassword: (current_password: string, new_password: string) =>
    apiClient.post('/auth/change-password', { current_password, new_password }),
  forgotPassword: (email: string) => apiClient.post('/auth/forgot-password', { email }),
  resetPassword: (token: string, new_password: string) =>
    apiClient.post('/auth/reset-password', { token, new_password }),
};

// Resumes API
export const resumesApi = {
  list: (params?: { page?: number; page_size?: number; status?: string }) =>
    apiClient.get<PaginatedResponse<Resume>>('/resumes/', { params }),
  listMy: (params?: { page?: number; page_size?: number }) =>
    apiClient.get<PaginatedResponse<Resume>>('/resumes/my', { params }),
  get: (id: string) => apiClient.get<ResumeDetail>(`/resumes/${id}`),
  upload: (formData: FormData, onProgress?: (p: number) => void) =>
    apiClient.uploadFile<ResumeDetail>('/resumes/upload', formData, onProgress),
  uploadBatch: (formData: FormData) => apiClient.uploadFile<ResumeDetail[]>('/resumes/upload/batch', formData),
  delete: (id: string) => apiClient.delete(`/resumes/${id}`),
  parse: (id: string) => apiClient.post<ResumeDetail>(`/resumes/${id}/parse`),
  stats: () => apiClient.get('/resumes/stats/overview'),
};

// Jobs API
export const jobsApi = {
  list: (params?: { page?: number; page_size?: number; status?: string }) =>
    apiClient.get<PaginatedResponse<Job>>('/jobs/', { params }),
  get: (id: string) => apiClient.get<Job>(`/jobs/${id}`),
  create: (data: CreateJobData) => apiClient.post<Job>('/jobs/', data),
  update: (id: string, data: Partial<CreateJobData>) => apiClient.put<Job>(`/jobs/${id}`, data),
  delete: (id: string) => apiClient.delete(`/jobs/${id}`),
  applications: (id: string, params?: { page?: number; status?: string }) =>
    apiClient.get<PaginatedResponse<Application>>(`/jobs/${id}/applications`, { params }),
  rankings: (id: string) => apiClient.get<RankedCandidate[]>(`/jobs/${id}/rankings`),
  applyToJob: (data: { job_id: string; resume_id: string; cover_letter?: string }) =>
    apiClient.post<Application>('/jobs/applications', data),
  myApplications: (params?: { page?: number }) =>
    apiClient.get<PaginatedResponse<Application>>('/jobs/applications/my', { params }),
  updateApplication: (id: string, data: { status?: string; recruiter_notes?: string }) =>
    apiClient.put<Application>(`/jobs/applications/${id}`, data),
};

// Scoring API
export const scoringApi = {
  score: (resume_id: string, job_id: string) =>
    apiClient.post<CandidateScore>('/scoring/score', { resume_id, job_id }),
  getScore: (resume_id: string, job_id: string) =>
    apiClient.get<CandidateScore>(`/scoring/score/${resume_id}/${job_id}`),
  rankCandidates: (job_id: string) =>
    apiClient.get<RankedCandidate[]>(`/scoring/rank/${job_id}`),
  generateFeedback: (resume_id: string, job_id: string) =>
    apiClient.post(`/scoring/feedback/${resume_id}/${job_id}`),
  bulkScore: (job_id: string, resume_ids: string[]) =>
    apiClient.post('/scoring/score/bulk', { job_id, resume_ids }),
};

// Dashboard API
export const dashboardApi = {
  recruiter: () => apiClient.get<RecruiterDashboard>('/dashboard/recruiter'),
  applicant: () => apiClient.get<ApplicantDashboard>('/dashboard/applicant'),
  admin: () => apiClient.get('/dashboard/admin/overview'),
};

// Users API
export const usersApi = {
  list: (params?: { page?: number; role?: string }) =>
    apiClient.get<PaginatedResponse<User>>('/users/', { params }),
  get: (id: string) => apiClient.get<User>(`/users/${id}`),
  update: (id: string, data: Partial<User>) => apiClient.put<User>(`/users/${id}`, data),
  delete: (id: string) => apiClient.delete(`/users/${id}`),
  updateMe: (data: Partial<User>) => apiClient.put<User>('/users/me', data),
  stats: () => apiClient.get('/users/stats'),
};

// Types
export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'admin' | 'recruiter' | 'applicant';
  is_active: boolean;
  is_verified: boolean;
  phone?: string;
  bio?: string;
  profile_picture?: string;
  last_login?: string;
  created_at: string;
  updated_at: string;
}

export interface Resume {
  id: string;
  user_id: string;
  file_name: string;
  file_size: number;
  file_type: string;
  status: 'uploaded' | 'parsing' | 'parsed' | 'failed';
  full_name?: string;
  email?: string;
  total_experience_years?: number;
  is_primary: boolean;
  created_at: string;
}

export interface ResumeDetail extends Resume {
  phone?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  website_url?: string;
  summary?: string;
  skills: Skill[];
  experiences: Experience[];
  educations: Education[];
  certifications: Certification[];
  projects: Project[];
}

export interface Skill {
  id: string;
  name: string;
  category?: string;
  proficiency_level?: string;
  years_of_experience?: number;
}

export interface Experience {
  id: string;
  company: string;
  title: string;
  location?: string;
  start_date?: string;
  end_date?: string;
  is_current: boolean;
  description?: string;
  duration_months?: number;
}

export interface Education {
  id: string;
  institution: string;
  degree?: string;
  field_of_study?: string;
  start_date?: string;
  end_date?: string;
  gpa?: number;
}

export interface Certification {
  id: string;
  name: string;
  issuing_organization?: string;
  issue_date?: string;
  expiry_date?: string;
}

export interface Project {
  id: string;
  name: string;
  description?: string;
  technologies?: string[];
  url?: string;
  github_url?: string;
}

export interface Job {
  id: string;
  title: string;
  company?: string;
  department?: string;
  location?: string;
  job_type?: string;
  experience_level?: string;
  salary_min?: number;
  salary_max?: number;
  salary_currency: string;
  description: string;
  requirements?: string;
  benefits?: string;
  status: 'draft' | 'active' | 'closed' | 'archived';
  required_skills?: string[];
  preferred_skills?: string[];
  required_experience_years?: number;
  required_education_level?: string;
  keywords?: string[];
  deadline?: string;
  is_remote: boolean;
  is_published: boolean;
  created_at: string;
  updated_at: string;
  application_count?: number;
}

export interface CreateJobData {
  title: string;
  company?: string;
  department?: string;
  location?: string;
  job_type?: string;
  experience_level?: string;
  salary_min?: number;
  salary_max?: number;
  salary_currency?: string;
  description: string;
  requirements?: string;
  benefits?: string;
  deadline?: string;
  is_remote?: boolean;
}

export interface Application {
  id: string;
  applicant_id: string;
  job_id: string;
  resume_id?: string;
  score_id?: string;
  status: 'applied' | 'screening' | 'shortlisted' | 'interview' | 'offer' | 'hired' | 'rejected' | 'withdrawn';
  cover_letter?: string;
  recruiter_notes?: string;
  rejection_reason?: string;
  applied_at: string;
  updated_at: string;
}

export interface CandidateScore {
  id: string;
  resume_id: string;
  job_id: string;
  ats_score: number;
  skill_match_score: number;
  experience_match_score: number;
  education_match_score: number;
  keyword_match_score: number;
  semantic_similarity_score: number;
  matched_skills?: string[];
  missing_skills?: string[];
  matched_keywords?: string[];
  missing_keywords?: string[];
  improvement_suggestions?: string[];
  rank?: number;
  created_at: string;
  updated_at: string;
}

export interface RankedCandidate {
  rank: number;
  resume_id: string;
  candidate_name?: string;
  candidate_email?: string;
  ats_score: number;
  skill_match_score: number;
  experience_match_score: number;
  education_match_score: number;
  keyword_match_score: number;
  matched_skills?: string[];
  missing_skills?: string[];
  application_status?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface RecruiterDashboard {
  total_applicants: number;
  total_jobs: number;
  total_resumes: number;
  shortlisted: number;
  rejected: number;
  hired: number;
  average_ats_score: number;
  top_skills: { skill: string; count: number }[];
  hiring_funnel: Record<string, number>;
  ats_score_distribution: Record<string, number>;
  recent_applications: { id: string; candidate: string; job: string; status: string; applied_at: string }[];
}

export interface ApplicantDashboard {
  resume_count: number;
  application_count: number;
  latest_ats_score?: number;
  average_ats_score?: number;
  applications_by_status: Record<string, number>;
  recent_scores: { job_title: string; ats_score: number; skill_match: number; created_at: string }[];
  improvement_suggestions: string[];
  skill_gap_analysis: unknown[];
}
