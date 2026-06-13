'use client';
import { useEffect, useState } from 'react';
import { dashboardApi, RecruiterDashboard } from '@/lib/api';
import DashboardLayout from '@/app/dashboard/layout';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend, RadarChart,
  Radar, PolarGrid, PolarAngleAxis
} from 'recharts';

const COLORS = ['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#f97316'];

function AnalyticsContent() {
  const [data, setData] = useState<RecruiterDashboard | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardApi.recruiter()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="space-y-6">
      <div className="h-8 w-48 bg-muted rounded animate-pulse" />
      <div className="grid grid-cols-2 gap-6">
        {[...Array(4)].map((_, i) => <div key={i} className="h-64 bg-muted rounded-xl animate-pulse" />)}
      </div>
    </div>
  );

  if (!data) return null;

  const funnelData = Object.entries(data.hiring_funnel)
    .filter(([, v]) => v > 0)
    .map(([status, count]) => ({
      name: status.charAt(0).toUpperCase() + status.slice(1),
      value: count,
    }));

  const scoreDistData = Object.entries(data.ats_score_distribution).map(([range, count]) => ({
    range, count,
  }));

  const topSkillsData = data.top_skills.slice(0, 10);

  const radarData = [
    { subject: 'Applied', value: data.hiring_funnel.applied || 0, fullMark: data.total_applicants || 1 },
    { subject: 'Screened', value: data.hiring_funnel.screening || 0, fullMark: data.total_applicants || 1 },
    { subject: 'Shortlisted', value: data.hiring_funnel.shortlisted || 0, fullMark: data.total_applicants || 1 },
    { subject: 'Interview', value: data.hiring_funnel.interview || 0, fullMark: data.total_applicants || 1 },
    { subject: 'Hired', value: data.hiring_funnel.hired || 0, fullMark: data.total_applicants || 1 },
  ];

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold">Analytics</h1>
        <p className="text-muted-foreground mt-1">Comprehensive hiring pipeline insights</p>
      </div>

      {/* Summary KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Conversion Rate', value: data.total_applicants > 0 ? `${((data.hired / data.total_applicants) * 100).toFixed(1)}%` : '0%', desc: 'Applied → Hired' },
          { label: 'Avg ATS Score', value: `${data.average_ats_score}%`, desc: 'Across all candidates' },
          { label: 'Active Jobs', value: data.total_jobs, desc: 'Currently open positions' },
          { label: 'Pipeline', value: data.total_applicants, desc: 'Total applicants' },
        ].map(({ label, value, desc }) => (
          <div key={label} className="bg-card border border-border rounded-xl p-5">
            <p className="text-3xl font-bold mb-1">{value}</p>
            <p className="font-medium text-sm">{label}</p>
            <p className="text-xs text-muted-foreground">{desc}</p>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* ATS Score Distribution */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">ATS Score Distribution</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={scoreDistData}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis dataKey="range" tick={{ fontSize: 12 }} stroke="hsl(var(--muted-foreground))" />
              <YAxis tick={{ fontSize: 12 }} stroke="hsl(var(--muted-foreground))" />
              <Tooltip contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: '8px' }} />
              <Bar dataKey="count" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Hiring Funnel Pie */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Pipeline Breakdown</h3>
          {funnelData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={funnelData} cx="50%" cy="50%" outerRadius={85} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                  {funnelData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[250px] flex items-center justify-center text-muted-foreground text-sm">No data yet</div>
          )}
        </div>
      </div>

      {/* Hiring Funnel Radar */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Hiring Funnel Radar</h3>
          <ResponsiveContainer width="100%" height={280}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="hsl(var(--border))" />
              <PolarAngleAxis dataKey="subject" tick={{ fontSize: 12 }} />
              <Radar name="Candidates" dataKey="value" stroke="hsl(var(--primary))" fill="hsl(var(--primary))" fillOpacity={0.2} />
              <Tooltip />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Top Skills */}
        {topSkillsData.length > 0 && (
          <div className="bg-card border border-border rounded-xl p-6">
            <h3 className="font-semibold mb-4">Top Skills in Talent Pool</h3>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={topSkillsData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" />
                <YAxis type="category" dataKey="skill" tick={{ fontSize: 11 }} width={90} stroke="hsl(var(--muted-foreground))" />
                <Tooltip contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: '8px' }} />
                <Bar dataKey="count" fill="hsl(var(--chart-2))" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}

export default function AnalyticsPage() {
  return <DashboardLayout><AnalyticsContent /></DashboardLayout>;
}
