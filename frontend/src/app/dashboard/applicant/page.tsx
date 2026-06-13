'use client';
import { useEffect, useState } from 'react';
import { dashboardApi, ApplicantDashboard } from '@/lib/api';
import { FileText, Briefcase, TrendingUp, Target, CheckCircle, AlertCircle, Lightbulb } from 'lucide-react';
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip
} from 'recharts';

function ScoreRing({ score, size = 120 }: { score: number; size?: number }) {
  const radius = (size - 20) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;
  const color = score >= 75 ? '#22c55e' : score >= 50 ? '#f59e0b' : '#ef4444';

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="hsl(var(--muted))" strokeWidth="10" />
        <circle
          cx={size / 2} cy={size / 2} r={radius} fill="none"
          stroke={color} strokeWidth="10" strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={strokeDashoffset}
          className="transition-all duration-1000"
        />
      </svg>
      <div className="absolute text-center">
        <div className="text-2xl font-bold">{score.toFixed(0)}</div>
        <div className="text-xs text-muted-foreground">ATS Score</div>
      </div>
    </div>
  );
}

export default function ApplicantDashboardPage() {
  const [data, setData] = useState<ApplicantDashboard | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardApi.applicant()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="space-y-6">
      <div className="h-8 w-48 bg-muted rounded animate-pulse" />
      <div className="grid grid-cols-2 gap-4">
        {[...Array(4)].map((_, i) => <div key={i} className="h-28 bg-muted rounded-xl animate-pulse" />)}
      </div>
    </div>
  );

  if (!data) return null;

  const statusData = Object.entries(data.applications_by_status).map(([status, count]) => ({
    name: status.charAt(0).toUpperCase() + status.slice(1),
    count,
  }));

  const recentScoreData = data.recent_scores.map(s => ({
    job: s.job_title.length > 15 ? s.job_title.slice(0, 15) + '…' : s.job_title,
    ats: Math.round(s.ats_score),
    skills: Math.round(s.skill_match),
  }));

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="page-header">
        <div>
          <h1 className="text-2xl font-bold">My Dashboard</h1>
          <p className="text-muted-foreground mt-1">Track your job applications and improve your profile</p>
        </div>
      </div>

      {/* Top stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { icon: FileText, label: 'Resumes', value: data.resume_count, color: 'text-blue-400' },
          { icon: Briefcase, label: 'Applications', value: data.application_count, color: 'text-primary' },
          { icon: TrendingUp, label: 'Avg ATS Score', value: data.average_ats_score ? `${data.average_ats_score}%` : 'N/A', color: 'text-amber-500' },
          { icon: Target, label: 'Latest Score', value: data.latest_ats_score ? `${data.latest_ats_score.toFixed(0)}%` : 'N/A', color: 'text-green-500' },
        ].map(({ icon: Icon, label, value, color }) => (
          <div key={label} className="stat-card">
            <div className={`w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center`}>
              <Icon className={`w-5 h-5 ${color}`} />
            </div>
            <div>
              <div className="text-2xl font-bold">{value}</div>
              <div className="text-sm text-muted-foreground">{label}</div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* ATS Score Ring */}
        <div className="bg-card border border-border rounded-xl p-6 flex flex-col items-center gap-4">
          <h3 className="font-semibold self-start">Latest ATS Score</h3>
          {data.latest_ats_score ? (
            <>
              <ScoreRing score={data.latest_ats_score} size={160} />
              <div className="w-full grid grid-cols-3 gap-3 text-center">
                {[
                  { label: 'Good', range: '75-100', color: 'text-green-500' },
                  { label: 'Average', range: '50-74', color: 'text-amber-500' },
                  { label: 'Needs Work', range: '0-49', color: 'text-red-500' },
                ].map(({ label, range, color }) => (
                  <div key={label} className="bg-muted/30 rounded-lg p-2">
                    <div className={`text-xs font-medium ${color}`}>{label}</div>
                    <div className="text-xs text-muted-foreground">{range}</div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center gap-3 py-8 text-center">
              <Target className="w-12 h-12 text-muted-foreground/30" />
              <p className="text-muted-foreground text-sm">Apply to jobs to see your ATS score</p>
            </div>
          )}
        </div>

        {/* Application Status */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Application Status</h3>
          {statusData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={statusData}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
                <YAxis tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
                <Tooltip contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: '8px' }} />
                <Bar dataKey="count" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-muted-foreground text-sm">
              No applications yet
            </div>
          )}
        </div>
      </div>

      {/* Recent Scores */}
      {recentScoreData.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Recent ATS Scores by Job</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={recentScoreData}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis dataKey="job" tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
              <Tooltip contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: '8px' }} />
              <Bar dataKey="ats" name="ATS Score" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
              <Bar dataKey="skills" name="Skill Match" fill="hsl(var(--chart-2))" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Improvement Suggestions */}
      {data.improvement_suggestions.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <Lightbulb className="w-5 h-5 text-amber-500" />
            <h3 className="font-semibold">Improvement Suggestions</h3>
          </div>
          <div className="space-y-3">
            {data.improvement_suggestions.map((suggestion, i) => (
              <div key={i} className="flex items-start gap-3 p-3 bg-amber-500/5 border border-amber-500/20 rounded-lg">
                <AlertCircle className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
                <p className="text-sm">{suggestion}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
