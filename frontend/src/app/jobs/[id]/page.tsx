'use client';
import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { jobsApi, resumesApi, scoringApi, Job, Resume, CandidateScore } from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import toast from 'react-hot-toast';
import {
  ArrowLeft, MapPin, Briefcase, Users, DollarSign, Globe, Clock,
  CheckCircle, Target, ChevronRight, Star, AlertCircle, Lightbulb
} from 'lucide-react';

function ScoreBar({ label, score, color = 'bg-primary' }: { label: string; score: number; color?: string }) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-sm">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-medium">{score.toFixed(0)}%</span>
      </div>
      <div className="h-2 bg-muted rounded-full overflow-hidden">
        <div
          className={`h-full ${color} rounded-full transition-all duration-700`}
          style={{ width: `${score}%` }}
        />
      </div>
    </div>
  );
}

export default function JobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { user } = useAuthStore();
  const [job, setJob] = useState<Job | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedResume, setSelectedResume] = useState('');
  const [coverLetter, setCoverLetter] = useState('');
  const [score, setScore] = useState<CandidateScore | null>(null);
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);
  const [scoring, setScoring] = useState(false);

  const isApplicant = user?.role === 'applicant';
  const isRecruiter = user?.role === 'admin' || user?.role === 'recruiter';

  useEffect(() => {
    const fetchData = async () => {
      try {
        const jobData = await jobsApi.get(id);
        setJob(jobData);
        if (isApplicant) {
          const resumeData = await resumesApi.listMy({ page_size: 50 });
          const parsed = resumeData.items.filter(r => r.status === 'parsed');
          setResumes(parsed);
          if (parsed.length > 0) setSelectedResume(parsed[0].id);
        }
      } catch {
        toast.error('Failed to load job');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [id, isApplicant]);

  const handleCheckScore = async () => {
    if (!selectedResume) return toast.error('Select a resume first');
    setScoring(true);
    try {
      const result = await scoringApi.score(selectedResume, id);
      setScore(result);
      toast.success('ATS score calculated!');
    } catch {
      toast.error('Failed to calculate score');
    } finally {
      setScoring(false);
    }
  };

  const handleApply = async () => {
    if (!selectedResume) return toast.error('Select a resume first');
    setApplying(true);
    try {
      await jobsApi.applyToJob({ job_id: id, resume_id: selectedResume, cover_letter: coverLetter });
      toast.success('Application submitted successfully!');
      router.push('/jobs');
    } catch (error: any) {
      toast.error(error?.response?.data?.detail || 'Failed to apply');
    } finally {
      setApplying(false);
    }
  };

  if (loading) return (
    <div className="max-w-4xl mx-auto space-y-4">
      {[...Array(4)].map((_, i) => <div key={i} className="h-32 bg-muted rounded-xl animate-pulse" />)}
    </div>
  );

  if (!job) return <div className="text-center py-20 text-muted-foreground">Job not found</div>;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => router.back()} className="p-2 hover:bg-accent rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold truncate">{job.title}</h1>
          <p className="text-muted-foreground text-sm">{job.company || 'Company'}</p>
        </div>
        {isRecruiter && (
          <button
            onClick={() => router.push(`/jobs/${id}/candidates`)}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm hover:bg-primary/90 transition-colors"
          >
            <Users className="w-4 h-4" /> View Candidates
          </button>
        )}
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Main content */}
        <div className="lg:col-span-2 space-y-5">
          {/* Job Info Card */}
          <div className="bg-card border border-border rounded-xl p-6">
            <div className="flex flex-wrap gap-4 mb-5">
              {job.location && (
                <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                  <MapPin className="w-4 h-4" /> {job.location}
                </div>
              )}
              {job.is_remote && (
                <div className="flex items-center gap-1.5 text-sm text-green-500">
                  <Globe className="w-4 h-4" /> Remote
                </div>
              )}
              {job.job_type && (
                <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                  <Briefcase className="w-4 h-4" /> {job.job_type}
                </div>
              )}
              {job.experience_level && (
                <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                  <Users className="w-4 h-4" /> {job.experience_level}
                </div>
              )}
              {(job.salary_min || job.salary_max) && (
                <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                  <DollarSign className="w-4 h-4" />
                  {job.salary_min && job.salary_max
                    ? `${job.salary_currency} ${job.salary_min.toLocaleString()} - ${job.salary_max.toLocaleString()}`
                    : job.salary_min ? `From ${job.salary_currency} ${job.salary_min.toLocaleString()}` : `Up to ${job.salary_currency} ${job.salary_max?.toLocaleString()}`
                  }
                </div>
              )}
              <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                <Clock className="w-4 h-4" /> Posted {new Date(job.created_at).toLocaleDateString()}
              </div>
            </div>

            <div className="prose prose-sm max-w-none">
              <h3 className="font-semibold mb-2">About this role</h3>
              <p className="text-sm text-muted-foreground leading-relaxed whitespace-pre-line">{job.description}</p>
            </div>

            {job.requirements && (
              <div className="mt-5 pt-5 border-t border-border">
                <h3 className="font-semibold mb-2">Requirements</h3>
                <p className="text-sm text-muted-foreground leading-relaxed whitespace-pre-line">{job.requirements}</p>
              </div>
            )}

            {job.benefits && (
              <div className="mt-5 pt-5 border-t border-border">
                <h3 className="font-semibold mb-2">Benefits</h3>
                <p className="text-sm text-muted-foreground leading-relaxed whitespace-pre-line">{job.benefits}</p>
              </div>
            )}
          </div>

          {/* Required Skills */}
          {job.required_skills && job.required_skills.length > 0 && (
            <div className="bg-card border border-border rounded-xl p-6">
              <h3 className="font-semibold mb-3">Required Skills</h3>
              <div className="flex flex-wrap gap-2">
                {job.required_skills.map(skill => (
                  <span key={skill} className="px-3 py-1 bg-primary/10 text-primary rounded-full text-sm">{skill}</span>
                ))}
              </div>
              {job.preferred_skills && job.preferred_skills.length > 0 && (
                <div className="mt-4">
                  <h4 className="text-sm font-medium text-muted-foreground mb-2">Nice to Have</h4>
                  <div className="flex flex-wrap gap-2">
                    {job.preferred_skills.map(skill => (
                      <span key={skill} className="px-3 py-1 bg-muted text-muted-foreground rounded-full text-sm">{skill}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar */}
        {isApplicant && (
          <div className="space-y-4">
            {/* Apply Card */}
            <div className="bg-card border border-border rounded-xl p-5 sticky top-20">
              <h3 className="font-semibold mb-4">Apply to this Job</h3>

              {resumes.length === 0 ? (
                <div className="text-center py-4">
                  <p className="text-sm text-muted-foreground mb-3">Upload a parsed resume to apply</p>
                  <button
                    onClick={() => router.push('/resumes')}
                    className="w-full px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm hover:bg-primary/90 transition-colors"
                  >
                    Upload Resume
                  </button>
                </div>
              ) : (
                <>
                  <div className="space-y-3 mb-4">
                    <label className="block text-sm font-medium">Select Resume</label>
                    <select
                      value={selectedResume}
                      onChange={e => { setSelectedResume(e.target.value); setScore(null); }}
                      className="w-full px-3 py-2 bg-background border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                    >
                      {resumes.map(r => (
                        <option key={r.id} value={r.id}>{r.full_name || r.file_name}</option>
                      ))}
                    </select>
                  </div>

                  <button
                    onClick={handleCheckScore}
                    disabled={scoring || !selectedResume}
                    className="w-full flex items-center justify-center gap-2 px-4 py-2 border border-primary text-primary rounded-lg text-sm hover:bg-primary/10 transition-colors disabled:opacity-50 mb-3"
                  >
                    {scoring ? (
                      <><div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" /> Calculating...</>
                    ) : (
                      <><Target className="w-4 h-4" /> Check ATS Score</>
                    )}
                  </button>

                  {/* Score Result */}
                  {score && (
                    <div className="mb-4 p-4 bg-muted/30 rounded-lg space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">ATS Score</span>
                        <span className={`text-2xl font-bold ${score.ats_score >= 75 ? 'text-green-500' : score.ats_score >= 50 ? 'text-amber-500' : 'text-red-500'}`}>
                          {score.ats_score.toFixed(0)}%
                        </span>
                      </div>
                      <ScoreBar label="Skills Match" score={score.skill_match_score} />
                      <ScoreBar label="Experience" score={score.experience_match_score} color="bg-green-500" />
                      <ScoreBar label="Keywords" score={score.keyword_match_score} color="bg-amber-500" />

                      {score.missing_skills && score.missing_skills.length > 0 && (
                        <div>
                          <p className="text-xs font-medium text-muted-foreground mb-1">Missing Skills</p>
                          <div className="flex flex-wrap gap-1">
                            {score.missing_skills.slice(0, 3).map(s => (
                              <span key={s} className="px-1.5 py-0.5 bg-red-500/10 text-red-500 rounded text-xs">{s}</span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="mb-3">
                    <label className="block text-sm font-medium mb-1.5">Cover Letter (optional)</label>
                    <textarea
                      value={coverLetter}
                      onChange={e => setCoverLetter(e.target.value)}
                      rows={4}
                      placeholder="Tell the hiring team why you're a great fit..."
                      className="w-full px-3 py-2 bg-background border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 resize-none"
                    />
                  </div>

                  <button
                    onClick={handleApply}
                    disabled={applying || !selectedResume}
                    className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
                  >
                    {applying ? (
                      <><div className="w-4 h-4 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin" /> Submitting...</>
                    ) : (
                      <><CheckCircle className="w-4 h-4" /> Apply Now</>
                    )}
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
