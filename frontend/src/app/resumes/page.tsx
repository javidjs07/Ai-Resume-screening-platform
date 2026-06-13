'use client';
import { useCallback, useEffect, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import toast from 'react-hot-toast';
import { Upload, FileText, Trash2, RefreshCw, CheckCircle, Clock, XCircle, Eye } from 'lucide-react';
import { resumesApi, Resume } from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import Link from 'next/link';

const STATUS_CONFIG = {
  uploaded: { icon: Clock, color: 'text-amber-500', bg: 'bg-amber-500/10', label: 'Uploaded' },
  parsing: { icon: RefreshCw, color: 'text-blue-500', bg: 'bg-blue-500/10', label: 'Parsing...' },
  parsed: { icon: CheckCircle, color: 'text-green-500', bg: 'bg-green-500/10', label: 'Parsed' },
  failed: { icon: XCircle, color: 'text-red-500', bg: 'bg-red-500/10', label: 'Failed' },
};

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function ResumesPage() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const { user } = useAuthStore();

  const fetchResumes = async () => {
    setLoading(true);
    try {
      const response = await resumesApi.listMy({ page, page_size: 12 });
      setResumes(response.items);
      setTotal(response.total);
    } catch (err) {
      toast.error('Failed to load resumes');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchResumes(); }, [page]);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (acceptedFiles.length === 0) return;
    const file = acceptedFiles[0];
    setUploading(true);
    setUploadProgress(0);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const resume = await resumesApi.upload(formData, setUploadProgress);
      toast.success('Resume uploaded and parsing started!');
      setResumes(prev => [resume, ...prev]);
      setTotal(prev => prev + 1);
    } catch (error: any) {
      toast.error(error?.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'] },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
  });

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this resume?')) return;
    try {
      await resumesApi.delete(id);
      toast.success('Resume deleted');
      setResumes(prev => prev.filter(r => r.id !== id));
      setTotal(prev => prev - 1);
    } catch {
      toast.error('Failed to delete resume');
    }
  };

  const handleReparse = async (id: string) => {
    try {
      await resumesApi.parse(id);
      toast.success('Parsing triggered');
      fetchResumes();
    } catch {
      toast.error('Failed to trigger parsing');
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="page-header">
        <div>
          <h1 className="text-2xl font-bold">Resumes</h1>
          <p className="text-muted-foreground mt-1">{total} resume{total !== 1 ? 's' : ''} uploaded</p>
        </div>
      </div>

      {/* Upload dropzone */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all ${
          isDragActive ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50 hover:bg-muted/30'
        }`}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <div className="space-y-3">
            <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto" />
            <p className="font-medium">Uploading... {uploadProgress}%</p>
            <div className="w-48 h-2 bg-muted rounded-full mx-auto overflow-hidden">
              <div className="h-full bg-primary rounded-full transition-all duration-300" style={{ width: `${uploadProgress}%` }} />
            </div>
          </div>
        ) : (
          <>
            <Upload className={`w-10 h-10 mx-auto mb-3 ${isDragActive ? 'text-primary' : 'text-muted-foreground'}`} />
            <p className="font-medium mb-1">{isDragActive ? 'Drop your resume here' : 'Upload your resume'}</p>
            <p className="text-sm text-muted-foreground">Drag & drop or click to browse • PDF, DOCX up to 10MB</p>
          </>
        )}
      </div>

      {/* Resume list */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => <div key={i} className="h-40 bg-muted rounded-xl animate-pulse" />)}
        </div>
      ) : resumes.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          <FileText className="w-12 h-12 mx-auto mb-4 opacity-20" />
          <p className="font-medium">No resumes yet</p>
          <p className="text-sm">Upload your first resume to get started</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {resumes.map((resume) => {
            const statusConfig = STATUS_CONFIG[resume.status];
            const StatusIcon = statusConfig.icon;
            return (
              <div key={resume.id} className="bg-card border border-border rounded-xl p-5 hover:border-primary/30 transition-all group">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0">
                      <FileText className="w-5 h-5 text-primary" />
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium text-sm truncate">{resume.file_name}</p>
                      <p className="text-xs text-muted-foreground">{formatBytes(resume.file_size)}</p>
                    </div>
                  </div>
                  <div className={`flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${statusConfig.bg} ${statusConfig.color} flex-shrink-0`}>
                    <StatusIcon className={`w-3 h-3 ${resume.status === 'parsing' ? 'animate-spin' : ''}`} />
                    {statusConfig.label}
                  </div>
                </div>

                {resume.full_name && (
                  <div className="mb-3">
                    <p className="font-semibold">{resume.full_name}</p>
                    {resume.email && <p className="text-xs text-muted-foreground">{resume.email}</p>}
                    {resume.total_experience_years !== undefined && (
                      <p className="text-xs text-muted-foreground">{resume.total_experience_years} yrs experience</p>
                    )}
                  </div>
                )}

                <div className="flex items-center gap-2 mt-4">
                  <Link
                    href={`/resumes/${resume.id}`}
                    className="flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 bg-muted hover:bg-accent rounded-lg text-xs font-medium transition-colors"
                  >
                    <Eye className="w-3.5 h-3.5" /> View
                  </Link>
                  {resume.status === 'failed' && (
                    <button
                      onClick={() => handleReparse(resume.id)}
                      className="flex items-center gap-1.5 px-3 py-1.5 bg-amber-500/10 hover:bg-amber-500/20 text-amber-500 rounded-lg text-xs font-medium transition-colors"
                    >
                      <RefreshCw className="w-3.5 h-3.5" /> Retry
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(resume.id)}
                    className="p-1.5 text-muted-foreground hover:text-destructive hover:bg-destructive/10 rounded-lg transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Pagination */}
      {total > 12 && (
        <div className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-4 py-2 rounded-lg border border-border text-sm hover:bg-accent disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Previous
          </button>
          <span className="text-sm text-muted-foreground">Page {page} of {Math.ceil(total / 12)}</span>
          <button
            onClick={() => setPage(p => p + 1)}
            disabled={page >= Math.ceil(total / 12)}
            className="px-4 py-2 rounded-lg border border-border text-sm hover:bg-accent disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
