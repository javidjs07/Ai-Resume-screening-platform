'use client';
import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { jobsApi, scoringApi, RankedCandidate, Job } from '@/lib/api';
import toast from 'react-hot-toast';
import { ArrowLeft, Trophy, ChevronUp, ChevronDown, RefreshCw, Target, CheckCircle, XCircle, Users } from 'lucide-react';

const STATUS_CONFIG: Record<string, { color: string; bg: string }> = {
  applied: { color: 'text-blue-500', bg: 'bg-blue-500/10' },
  screening: { color: 'text-amber-500', bg: 'bg-amber-500/10' },
  shortlisted: { color: 'text-green-500', bg: 'bg-green-500/10' },
  interview: { color: 'text-purple-500', bg: 'bg-purple-500/10' },
  offer: { color: 'text-indigo-500', bg: 'bg-indigo-500/10' },
  hired: { color: 'text-green-600', bg: 'bg-green-600/10' },
  rejected: { color: 'text-red-500', bg: 'bg-red-500/10' },
  withdrawn: { color: 'text-muted-foreground', bg: 'bg-muted' },
};

function RankBadge({ rank }: { rank: number }) {
  if (rank === 1) return <span className="text-2xl">🥇</span>;
  if (rank === 2) return <span className="text-2xl">🥈</span>;
  if (rank === 3) return <span className="text-2xl">🥉</span>;
  return <span className="w-8 h-8 flex items-center justify-center bg-muted rounded-full text-sm font-bold text-muted-foreground">#{rank}</span>;
}

function ScoreCircle({ score }: { score: number }) {
  const color = score >= 75 ? '#22c55e' : score >= 50 ? '#f59e0b' : '#ef4444';
  return (
    <div className="relative w-14 h-14 flex-shrink-0">
      <svg className="w-14 h-14 -rotate-90" viewBox="0 0 56 56">
        <circle cx="28" cy="28" r="22" fill="none" stroke="hsl(var(--muted))" strokeWidth="6" />
        <circle
          cx="28" cy="28" r="22" fill="none" stroke={color}
          strokeWidth="6" strokeLinecap="round"
          strokeDasharray={`${2 * Math.PI * 22}`}
          strokeDashoffset={`${2 * Math.PI * 22 * (1 - score / 100)}`}
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center text-sm font-bold">
        {score.toFixed(0)}
      </div>
    </div>
  );
}

export default function CandidatesPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [job, setJob] = useState<Job | null>(null);
  const [candidates, setCandidates] = useState<RankedCandidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [ranking, setRanking] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [jobData, rankData] = await Promise.all([
        jobsApi.get(id),
        jobsApi.rankings(id),
      ]);
      setJob(jobData);
      setCandidates(rankData);
    } catch {
      toast.error('Failed to load candidates');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, [id]);

  const handleRerank = async () => {
    setRanking(true);
    try {
      const ranked = await scoringApi.rankCandidates(id);
      setCandidates(ranked);
      toast.success('Rankings updated!');
    } catch {
      toast.error('Failed to re-rank');
    } finally {
      setRanking(false);
    }
  };

  if (loading) return (
    <div className="max-w-5xl mx-auto space-y-4">
      <div className="h-10 w-48 bg-muted rounded animate-pulse" />
      {[...Array(5)].map((_, i) => <div key={i} className="h-24 bg-muted rounded-xl animate-pulse" />)}
    </div>
  );

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => router.back()} className="p-2 hover:bg-accent rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div className="flex-1">
          <h1 className="text-xl font-bold">Candidate Rankings</h1>
          <p className="text-muted-foreground text-sm">{job?.title} · {candidates.length} candidate{candidates.length !== 1 ? 's' : ''} ranked</p>
        </div>
        <button
          onClick={handleRerank}
          disabled={ranking}
          className="flex items-center gap-2 px-4 py-2 bg-card border border-border rounded-lg text-sm hover:bg-accent transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${ranking ? 'animate-spin' : ''}`} />
          Re-rank
        </button>
      </div>

      {candidates.length === 0 ? (
        <div className="text-center py-20">
          <Users className="w-12 h-12 mx-auto mb-4 text-muted-foreground/30" />
          <p className="font-medium text-muted-foreground">No candidates ranked yet</p>
          <p className="text-sm text-muted-foreground mt-1">Candidates will appear here after they apply and are scored</p>
        </div>
      ) : (
        <div className="space-y-3">
          {candidates.map((candidate) => {
            const isExpanded = expanded === candidate.resume_id;
            const statusConfig = candidate.application_status
              ? STATUS_CONFIG[candidate.application_status] || STATUS_CONFIG.applied
              : null;

            return (
              <div
                key={candidate.resume_id}
                className={`bg-card border rounded-xl transition-all ${
                  isExpanded ? 'border-primary/50 shadow-sm shadow-primary/10' : 'border-border hover:border-primary/30'
                }`}
              >
                <div
                  className="p-5 flex items-center gap-4 cursor-pointer"
                  onClick={() => setExpanded(isExpanded ? null : candidate.resume_id)}
                >
                  <RankBadge rank={candidate.rank} />
                  <ScoreCircle score={candidate.ats_score} />

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-semibold">{candidate.candidate_name || 'Unknown'}</span>
                      {statusConfig && (
                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${statusConfig.bg} ${statusConfig.color}`}>
                          {candidate.application_status}
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-muted-foreground truncate">{candidate.candidate_email}</p>
                    <div className="flex items-center gap-4 mt-1.5 text-xs text-muted-foreground">
                      <span>Skills: <span className="font-medium text-foreground">{candidate.skill_match_score.toFixed(0)}%</span></span>
                      <span>Experience: <span className="font-medium text-foreground">{candidate.experience_match_score.toFixed(0)}%</span></span>
                      <span>Education: <span className="font-medium text-foreground">{candidate.education_match_score.toFixed(0)}%</span></span>
                    </div>
                  </div>

                  {isExpanded ? <ChevronUp className="w-5 h-5 text-muted-foreground" /> : <ChevronDown className="w-5 h-5 text-muted-foreground" />}
                </div>

                {isExpanded && (
                  <div className="px-5 pb-5 pt-0 border-t border-border space-y-4">
                    <div className="grid grid-cols-2 gap-4 pt-4">
                      {candidate.matched_skills && candidate.matched_skills.length > 0 && (
                        <div>
                          <div className="flex items-center gap-1.5 mb-2">
                            <CheckCircle className="w-4 h-4 text-green-500" />
                            <span className="text-sm font-medium">Matched Skills ({candidate.matched_skills.length})</span>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {candidate.matched_skills.map(s => (
                              <span key={s} className="px-2 py-0.5 bg-green-500/10 text-green-500 rounded-full text-xs">{s}</span>
                            ))}
                          </div>
                        </div>
                      )}
                      {candidate.missing_skills && candidate.missing_skills.length > 0 && (
                        <div>
                          <div className="flex items-center gap-1.5 mb-2">
                            <XCircle className="w-4 h-4 text-red-500" />
                            <span className="text-sm font-medium">Missing Skills ({candidate.missing_skills.length})</span>
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {candidate.missing_skills.slice(0, 6).map(s => (
                              <span key={s} className="px-2 py-0.5 bg-red-500/10 text-red-500 rounded-full text-xs">{s}</span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                    <div className="flex items-center gap-3 pt-2">
                      <button
                        onClick={() => router.push(`/resumes/${candidate.resume_id}`)}
                        className="px-4 py-2 bg-muted hover:bg-accent rounded-lg text-sm transition-colors"
                      >
                        View Resume
                      </button>
                      <button
                        onClick={async () => {
                          try {
                            await scoringApi.generateFeedback(candidate.resume_id, id);
                            toast.success('Recruiter report generated!');
                          } catch {
                            toast.error('Failed to generate report');
                          }
                        }}
                        className="px-4 py-2 bg-primary/10 text-primary hover:bg-primary/20 rounded-lg text-sm transition-colors"
                      >
                        Generate Report
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
