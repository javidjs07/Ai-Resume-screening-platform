'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { jobsApi, CreateJobData } from '@/lib/api';
import { ArrowLeft, Briefcase } from 'lucide-react';

const schema = z.object({
  title: z.string().min(3, 'Title must be at least 3 characters'),
  company: z.string().optional(),
  department: z.string().optional(),
  location: z.string().optional(),
  job_type: z.string().optional(),
  experience_level: z.string().optional(),
  salary_min: z.number().optional(),
  salary_max: z.number().optional(),
  salary_currency: z.string().default('USD'),
  description: z.string().min(50, 'Description must be at least 50 characters'),
  requirements: z.string().optional(),
  benefits: z.string().optional(),
  is_remote: z.boolean().default(false),
});

type FormData = z.infer<typeof schema>;

export default function CreateJobPage() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);

  const { register, handleSubmit, formState: { errors }, watch } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { salary_currency: 'USD', is_remote: false },
  });

  const onSubmit = async (data: FormData) => {
    setIsLoading(true);
    try {
      const job = await jobsApi.create(data as CreateJobData);
      toast.success('Job posted successfully! AI is analyzing requirements...');
      router.push(`/jobs/${job.id}`);
    } catch (error: any) {
      toast.error(error?.response?.data?.detail || 'Failed to create job');
    } finally {
      setIsLoading(false);
    }
  };

  const inputClass = "w-full px-4 py-2.5 bg-card border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all";
  const labelClass = "block text-sm font-medium mb-1.5";
  const errorClass = "text-destructive text-xs mt-1";

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => router.back()} className="p-2 hover:bg-accent rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="text-2xl font-bold">Post a New Job</h1>
          <p className="text-muted-foreground text-sm mt-0.5">AI will automatically extract required skills and keywords</p>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Basic Info */}
        <div className="bg-card border border-border rounded-xl p-6 space-y-4">
          <div className="flex items-center gap-2 mb-2">
            <Briefcase className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Basic Information</h3>
          </div>

          <div>
            <label className={labelClass}>Job Title *</label>
            <input {...register('title')} placeholder="Senior Software Engineer" className={inputClass} />
            {errors.title && <p className={errorClass}>{errors.title.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelClass}>Company</label>
              <input {...register('company')} placeholder="Acme Corp" className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Department</label>
              <input {...register('department')} placeholder="Engineering" className={inputClass} />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelClass}>Location</label>
              <input {...register('location')} placeholder="San Francisco, CA" className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Job Type</label>
              <select {...register('job_type')} className={inputClass}>
                <option value="">Select type</option>
                <option value="Full-time">Full-time</option>
                <option value="Part-time">Part-time</option>
                <option value="Contract">Contract</option>
                <option value="Internship">Internship</option>
                <option value="Freelance">Freelance</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelClass}>Experience Level</label>
              <select {...register('experience_level')} className={inputClass}>
                <option value="">Select level</option>
                <option value="entry">Entry Level</option>
                <option value="junior">Junior</option>
                <option value="mid">Mid Level</option>
                <option value="senior">Senior</option>
                <option value="lead">Lead</option>
                <option value="principal">Principal</option>
              </select>
            </div>
            <div className="flex items-center gap-3 pt-6">
              <label className="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" {...register('is_remote')} className="sr-only peer" />
                <div className="w-10 h-5 bg-muted rounded-full peer-checked:bg-primary transition-colors relative">
                  <div className="absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full transition-transform peer-checked:translate-x-5" />
                </div>
              </label>
              <span className="text-sm font-medium">Remote Position</span>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className={labelClass}>Min Salary</label>
              <input {...register('salary_min', { valueAsNumber: true })} type="number" placeholder="80000" className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Max Salary</label>
              <input {...register('salary_max', { valueAsNumber: true })} type="number" placeholder="120000" className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Currency</label>
              <select {...register('salary_currency')} className={inputClass}>
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
                <option value="GBP">GBP</option>
                <option value="INR">INR</option>
                <option value="CAD">CAD</option>
              </select>
            </div>
          </div>
        </div>

        {/* Description */}
        <div className="bg-card border border-border rounded-xl p-6 space-y-4">
          <h3 className="font-semibold">Job Description</h3>

          <div>
            <label className={labelClass}>Description *</label>
            <textarea
              {...register('description')}
              rows={8}
              placeholder="Describe the role, responsibilities, and what makes this opportunity exciting..."
              className={`${inputClass} resize-none`}
            />
            {errors.description && <p className={errorClass}>{errors.description.message}</p>}
          </div>

          <div>
            <label className={labelClass}>Requirements</label>
            <textarea
              {...register('requirements')}
              rows={6}
              placeholder="• 5+ years of experience with Python&#10;• Strong understanding of distributed systems&#10;• Experience with cloud platforms (AWS, GCP, Azure)..."
              className={`${inputClass} resize-none`}
            />
          </div>

          <div>
            <label className={labelClass}>Benefits</label>
            <textarea
              {...register('benefits')}
              rows={4}
              placeholder="• Competitive salary and equity&#10;• Health, dental, vision insurance&#10;• Remote-first culture..."
              className={`${inputClass} resize-none`}
            />
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={isLoading}
            className="flex-1 bg-primary text-primary-foreground py-2.5 rounded-lg font-medium hover:bg-primary/90 transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {isLoading ? (
              <>
                <div className="w-4 h-4 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin" />
                Posting & Analyzing...
              </>
            ) : 'Post Job'}
          </button>
          <button
            type="button"
            onClick={() => router.back()}
            className="px-6 py-2.5 border border-border rounded-lg text-sm hover:bg-accent transition-colors"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
