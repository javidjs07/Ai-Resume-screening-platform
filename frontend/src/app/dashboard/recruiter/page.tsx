'use client';
import { useEffect, useState } from 'react';
import { dashboardApi, RecruiterDashboard } from '@/lib/api';
import { Users, Briefcase, FileText, TrendingUp, UserCheck, UserX, Award } from 'lucide-react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, Legend
} from 'recharts';

const COLORS = ['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#f97316', '#ec4899'];

const STATUS_LABELS: Record<string, string> = {
  applied: 'Applied', screening: 'Screening', shortlisted: 'Shortlisted',
  interview: 'Interview', offer: 'Offer', hired: 'Hired', rejected: 'Rejected', withdrawn: 'Withdrawn',
};

function StatCard({ icon: Icon, label, value, color = 'text-primary', trend }: {
  icon: any; label: string; value: string | number; color?: string; trend?: string;
}) {
  return (
    <div className="stat-card hover:border-primary/30 transition-colors">
      <div className="flex items-center justify-between">
        <div className={`w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center`}>
          <Icon className={`w-5 h-5 ${color}`} />
        </div>
        {trend && <span className="text-xs text-green-500 font-medium">{trend}</span>}
      </div>
      <div>
        <div className="text-2xl font-bold">{value}</div>
        <div className="text-sm text-muted-foreground">{label}</div>
      </div>
    </div>
  );
}

export default function RecruiterDashboardPage() {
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
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => <div key={i} className="h-28 bg-muted rounded-xl animate-pulse" />)}
      </div>
    </div>
  );

  if (!data) return null;

  const funnelData = Object.entries(data.hiring_funnel).map(([status, count]) => ({
    name: STATUS_LABELS[status] || status,
    value: count,
  })).filter(d => d.value > 0);

  const scoreDistData = Object.entries(data.ats_score_distribution).map(([range, count]) => ({
    range, count,
  }));

  const topSkillsData = data.top_skills.slice(0, 8).map(s => ({ name: s.skill, count: s.count }));

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div className="page-header">
        <div>
          <h1 className="text-2xl font-bold">Recruiter Dashboard</h1>
          <p className="text-muted-foreground mt-1">Overview of your hiring pipeline</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm text-muted-foreground">Live data</span>
          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
        </div>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Users} label="Total Applicants" value={data.total_applicants} trend="+12%" />
        <StatCard icon={Briefcase} label="Active Jobs" value={data.total_jobs} color="text-green-500" />
        <StatCard icon={FileText} label="Total Resumes" value={data.total_resumes} color="text-blue-400" />
        <StatCard icon={TrendingUp} label="Avg ATS Score" value={`${data.average_ats_score}%`} color="text-amber-500" />
      </div>
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
        <StatCard icon={UserCheck} label="Shortlisted" value={data.shortlisted} color="text-green-500" />
        <StatCard icon={Award} label="Hired" value={data.hired} color="text-purple-500" />
        <StatCard icon={UserX} label="Rejected" value={data.rejected} color="text-red-400" />
      </div>

      {/* Charts row */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* Hiring Funnel */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Hiring Funnel</h3>
          {funnelData.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={funnelData} cx="50%" cy="50%" outerRadius={90} dataKey="value" label={({ name, value }) => `${name}: ${value}`} labelLine={false}>
                  {funnelData.map((_, index) => (
                    <Cell key={index} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[250px] flex items-center justify-center text-muted-foreground text-sm">No application data yet</div>
          )}
        </div>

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
      </div>

      {/* Top Skills */}
      {topSkillsData.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Top Skills in Candidate Pool</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={topSkillsData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 12 }} stroke="hsl(var(--muted-foreground))" />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 12 }} width={100} stroke="hsl(var(--muted-foreground))" />
              <Tooltip contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: '8px' }} />
              <Bar dataKey="count" fill="hsl(var(--chart-2))" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Recent Applications */}
      {data.recent_applications.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Recent Applications</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left pb-3 font-medium text-muted-foreground">Candidate</th>
                  <th className="text-left pb-3 font-medium text-muted-foreground">Position</th>
                  <th className="text-left pb-3 font-medium text-muted-foreground">Status</th>
                  <th className="text-left pb-3 font-medium text-muted-foreground">Applied</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_applications.map((app) => (
                  <tr key={app.id} className="border-b border-border/50 hover:bg-muted/30 transition-colors">
                    <td className="py-3 font-medium">{app.candidate}</td>
                    <td className="py-3 text-muted-foreground">{app.job}</td>
                    <td className="py-3">
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${
                        app.status === 'hired' ? 'bg-green-500/10 text-green-500' :
                        app.status === 'rejected' ? 'bg-red-500/10 text-red-500' :
                        app.status === 'shortlisted' ? 'bg-blue-500/10 text-blue-500' :
                        'bg-muted text-muted-foreground'
                      }`}>
                        {app.status}
                      </span>
                    </td>
                    <td className="py-3 text-muted-foreground text-xs">
                      {new Date(app.applied_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
