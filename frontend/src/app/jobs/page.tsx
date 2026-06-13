'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { jobsApi, Job } from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import { Plus, MapPin, Briefcase, Clock, Users, Search, Filter, Globe } from 'lucide-react';
import toast from 'react-hot-toast';

const STATUS_COLORS: Record<string, string> = {
  active: 'bg-green-500/10 text-green-500',
  draft: 'bg-muted text-muted-foreground',
  closed: 'bg-red-500/10 text-red-500',
  archived: 'bg-muted text-muted-foreground',
};

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [search, setSearch] = useState('');
  const { user } = useAuthStore();
  const router = useRouter();

  const isRecruiter = user?.role === 'admin' || user?.role === 'recruiter';

  const fetchJobs = async () => {
    setLoading(true);
    try {
      const params: any = { page, page_size: 12 };
      if (statusFilter) params.status = statusFilter;
      const response = await jobsApi.list(params);
      setJobs(response.items);
      setTotal(response.total);
    } catch {
      toast.error('Failed to load jobs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchJobs(); }, [page, statusFilter]);

  const filteredJobs = search
    ? jobs.filter(j =>
        j.title.toLowerCase().includes(search.toLowerCase()) ||
        j.company?.toLowerCase().includes(search.toLowerCase()) ||
        j.location?.toLowerCase().includes(search.toLowerCase())
      )
    : jobs;

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="page-header">
        <div>
          <h1 className="text-2xl font-bold">Jobs</h1>
          <p className="text-muted-foreground mt-1">{total} job{total !== 1 ? 's' : ''} available</p>
        </div>
        {isRecruiter && (
          <Link
            href="/jobs/create"
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
          >
            <Plus className="w-4 h-4" /> Post a Job
          </Link>
        )}
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search jobs..."
            className="w-full pl-9 pr-4 py-2 bg-card border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
          />
        </div>
        <select
          value={statusFilter}
          onChange={e => { setStatusFilter(e.target.value); setPage(1); }}
          className="px-4 py-2 bg-card border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
        >
          <option value="">All Status</option>
          <option value="active">Active</option>
          <option value="draft">Draft</option>
          <option value="closed">Closed</option>
        </select>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[...Array(6)].map((_, i) => <div key={i} className="h-48 bg-muted rounded-xl animate-pulse" />)}
        </div>
      ) : filteredJobs.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          <Briefcase className="w-12 h-12 mx-auto mb-4 opacity-20" />
          <p className="font-medium">No jobs found</p>
          {isRecruiter && (
            <Link href="/jobs/create" className="mt-3 inline-block text-primary hover:underline text-sm">
              Post your first job
            </Link>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredJobs.map(job => (
            <div key={job.id} className="bg-card border border-border rounded-xl p-5 hover:border-primary/30 transition-all flex flex-col">
              <div className="flex items-start justify-between gap-3 mb-3">
                <div className="min-w-0">
                  <Link href={`/jobs/${job.id}`} className="font-semibold hover:text-primary transition-colors line-clamp-1">
                    {job.title}
                  </Link>
                  {job.company && <p className="text-sm text-muted-foreground mt-0.5">{job.company}</p>}
                </div>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium flex-shrink-0 capitalize ${STATUS_COLORS[job.status]}`}>
                  {job.status}
                </span>
              </div>

              <div className="flex flex-wrap gap-3 text-xs text-muted-foreground mb-3">
                {job.location && (
                  <span className="flex items-center gap-1">
                    <MapPin className="w-3 h-3" /> {job.location}
                  </span>
                )}
                {job.is_remote && (
                  <span className="flex items-center gap-1 text-green-500">
                    <Globe className="w-3 h-3" /> Remote
                  </span>
                )}
                {job.job_type && (
                  <span className="flex items-center gap-1">
                    <Briefcase className="w-3 h-3" /> {job.job_type}
                  </span>
                )}
                {job.experience_level && (
                  <span className="flex items-center gap-1">
                    <Users className="w-3 h-3" /> {job.experience_level}
                  </span>
                )}
              </div>

              {job.required_skills && job.required_skills.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {job.required_skills.slice(0, 4).map(skill => (
                    <span key={skill} className="px-2 py-0.5 bg-primary/10 text-primary rounded-full text-xs">{skill}</span>
                  ))}
                  {job.required_skills.length > 4 && (
                    <span className="px-2 py-0.5 bg-muted text-muted-foreground rounded-full text-xs">+{job.required_skills.length - 4}</span>
                  )}
                </div>
              )}

              <div className="flex items-center justify-between mt-auto pt-3 border-t border-border">
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  <Clock className="w-3 h-3" />
                  {new Date(job.created_at).toLocaleDateString()}
                </div>
                <div className="flex items-center gap-2">
                  {isRecruiter && (
                    <Link
                      href={`/jobs/${job.id}/candidates`}
                      className="px-3 py-1 text-xs bg-muted hover:bg-accent rounded-lg transition-colors"
                    >
                      Candidates
                    </Link>
                  )}
                  <Link
                    href={`/jobs/${job.id}`}
                    className="px-3 py-1 text-xs bg-primary text-primary-foreground hover:bg-primary/90 rounded-lg transition-colors"
                  >
                    {isRecruiter ? 'Manage' : 'View & Apply'}
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      {total > 12 && (
        <div className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-4 py-2 rounded-lg border border-border text-sm hover:bg-accent disabled:opacity-50 transition-colors"
          >
            Previous
          </button>
          <span className="text-sm text-muted-foreground">Page {page} of {Math.ceil(total / 12)}</span>
          <button
            onClick={() => setPage(p => p + 1)}
            disabled={page >= Math.ceil(total / 12)}
            className="px-4 py-2 rounded-lg border border-border text-sm hover:bg-accent disabled:opacity-50 transition-colors"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
