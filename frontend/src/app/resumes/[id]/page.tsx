'use client';
import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { resumesApi, ResumeDetail } from '@/lib/api';
import {
  ArrowLeft, User, Mail, Phone, MapPin, Linkedin, Github, Globe,
  Briefcase, GraduationCap, Award, Code, Star, Calendar
} from 'lucide-react';
import toast from 'react-hot-toast';

function Badge({ children, color = 'bg-primary/10 text-primary' }: { children: React.ReactNode; color?: string }) {
  return <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>{children}</span>;
}

export default function ResumeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [resume, setResume] = useState<ResumeDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    resumesApi.get(id)
      .then(setResume)
      .catch(() => toast.error('Failed to load resume'))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return (
    <div className="max-w-4xl mx-auto space-y-4">
      {[...Array(5)].map((_, i) => <div key={i} className="h-24 bg-muted rounded-xl animate-pulse" />)}
    </div>
  );

  if (!resume) return (
    <div className="text-center py-20">
      <p className="text-muted-foreground">Resume not found</p>
      <button onClick={() => router.back()} className="mt-4 text-primary hover:underline">Go back</button>
    </div>
  );

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return '';
    return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  };

  const skillsByCategory = resume.skills.reduce((acc: Record<string, string[]>, skill) => {
    const cat = skill.category || 'Other';
    if (!acc[cat]) acc[cat] = [];
    acc[cat].push(skill.name);
    return acc;
  }, {});

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => router.back()} className="p-2 hover:bg-accent rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="text-xl font-bold">{resume.full_name || resume.file_name}</h1>
          <p className="text-muted-foreground text-sm">{resume.file_name} • {resume.status}</p>
        </div>
      </div>

      {/* Contact Info */}
      <div className="bg-card border border-border rounded-xl p-6">
        <div className="flex items-start gap-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center text-2xl font-bold text-primary flex-shrink-0">
            {(resume.full_name || resume.email || '?')[0].toUpperCase()}
          </div>
          <div className="flex-1 min-w-0">
            {resume.full_name && <h2 className="text-xl font-bold">{resume.full_name}</h2>}
            {resume.total_experience_years !== undefined && (
              <p className="text-muted-foreground text-sm">{resume.total_experience_years} years of experience</p>
            )}
            <div className="flex flex-wrap gap-3 mt-3">
              {resume.email && (
                <a href={`mailto:${resume.email}`} className="flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors">
                  <Mail className="w-4 h-4" /> {resume.email}
                </a>
              )}
              {resume.phone && (
                <span className="flex items-center gap-1.5 text-sm text-muted-foreground">
                  <Phone className="w-4 h-4" /> {resume.phone}
                </span>
              )}
              {resume.location && (
                <span className="flex items-center gap-1.5 text-sm text-muted-foreground">
                  <MapPin className="w-4 h-4" /> {resume.location}
                </span>
              )}
              {resume.linkedin_url && (
                <a href={resume.linkedin_url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1.5 text-sm text-blue-500 hover:underline">
                  <Linkedin className="w-4 h-4" /> LinkedIn
                </a>
              )}
              {resume.github_url && (
                <a href={resume.github_url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors">
                  <Github className="w-4 h-4" /> GitHub
                </a>
              )}
            </div>
          </div>
        </div>
        {resume.summary && (
          <div className="mt-4 pt-4 border-t border-border">
            <p className="text-sm text-muted-foreground leading-relaxed">{resume.summary}</p>
          </div>
        )}
      </div>

      {/* Skills */}
      {resume.skills.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <Star className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Skills</h3>
            <span className="text-xs text-muted-foreground">({resume.skills.length} total)</span>
          </div>
          <div className="space-y-3">
            {Object.entries(skillsByCategory).map(([category, skills]) => (
              <div key={category}>
                <p className="text-xs font-medium text-muted-foreground mb-2">{category}</p>
                <div className="flex flex-wrap gap-2">
                  {skills.map(skill => (
                    <Badge key={skill}>{skill}</Badge>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Experience */}
      {resume.experiences.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <Briefcase className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Experience</h3>
          </div>
          <div className="space-y-5">
            {resume.experiences.map((exp, i) => (
              <div key={exp.id} className={`${i > 0 ? 'pt-5 border-t border-border' : ''}`}>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h4 className="font-semibold">{exp.title}</h4>
                    <p className="text-muted-foreground text-sm">{exp.company}{exp.location ? ` • ${exp.location}` : ''}</p>
                  </div>
                  <div className="text-right flex-shrink-0">
                    <div className="flex items-center gap-1 text-xs text-muted-foreground">
                      <Calendar className="w-3 h-3" />
                      {formatDate(exp.start_date)} — {exp.is_current ? 'Present' : formatDate(exp.end_date)}
                    </div>
                    {exp.duration_months && (
                      <p className="text-xs text-muted-foreground mt-0.5">
                        {exp.duration_months >= 12 ? `${(exp.duration_months / 12).toFixed(1)} yrs` : `${exp.duration_months} mo`}
                      </p>
                    )}
                  </div>
                </div>
                {exp.description && (
                  <p className="text-sm text-muted-foreground mt-2 leading-relaxed">{exp.description}</p>
                )}
                {exp.is_current && <Badge color="bg-green-500/10 text-green-500">Current</Badge>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Education */}
      {resume.educations.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <GraduationCap className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Education</h3>
          </div>
          <div className="space-y-4">
            {resume.educations.map((edu, i) => (
              <div key={edu.id} className={`${i > 0 ? 'pt-4 border-t border-border' : ''}`}>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h4 className="font-semibold">{edu.institution}</h4>
                    <p className="text-sm text-muted-foreground">
                      {[edu.degree, edu.field_of_study].filter(Boolean).join(' in ')}
                    </p>
                    {edu.gpa && <p className="text-xs text-muted-foreground mt-0.5">GPA: {edu.gpa}</p>}
                  </div>
                  {(edu.start_date || edu.end_date) && (
                    <div className="text-xs text-muted-foreground flex items-center gap-1 flex-shrink-0">
                      <Calendar className="w-3 h-3" />
                      {formatDate(edu.start_date)}{edu.end_date ? ` — ${formatDate(edu.end_date)}` : ''}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Certifications */}
      {resume.certifications.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <Award className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Certifications</h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {resume.certifications.map((cert) => (
              <div key={cert.id} className="p-3 bg-muted/30 rounded-lg">
                <p className="font-medium text-sm">{cert.name}</p>
                {cert.issuing_organization && <p className="text-xs text-muted-foreground">{cert.issuing_organization}</p>}
                {cert.issue_date && <p className="text-xs text-muted-foreground">{formatDate(cert.issue_date)}</p>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Projects */}
      {resume.projects.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <Code className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Projects</h3>
          </div>
          <div className="space-y-4">
            {resume.projects.map((proj, i) => (
              <div key={proj.id} className={`${i > 0 ? 'pt-4 border-t border-border' : ''}`}>
                <div className="flex items-start justify-between gap-4">
                  <h4 className="font-semibold">{proj.name}</h4>
                  <div className="flex items-center gap-2">
                    {proj.github_url && (
                      <a href={proj.github_url} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-foreground">
                        <Github className="w-4 h-4" />
                      </a>
                    )}
                    {proj.url && (
                      <a href={proj.url} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-foreground">
                        <Globe className="w-4 h-4" />
                      </a>
                    )}
                  </div>
                </div>
                {proj.description && <p className="text-sm text-muted-foreground mt-1">{proj.description}</p>}
                {proj.technologies && proj.technologies.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {proj.technologies.map(tech => (
                      <Badge key={tech} color="bg-muted text-muted-foreground">{tech}</Badge>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
