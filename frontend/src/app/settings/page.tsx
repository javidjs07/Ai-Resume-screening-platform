'use client';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { User, Shield, Bell, Palette, Save } from 'lucide-react';
import { useAuthStore } from '@/store/authStore';
import { usersApi, authApi } from '@/lib/api';
import { useTheme } from 'next-themes';
import DashboardLayout from '@/app/dashboard/layout';

const profileSchema = z.object({
  full_name: z.string().min(2),
  phone: z.string().optional(),
  bio: z.string().optional(),
});

const passwordSchema = z.object({
  current_password: z.string().min(1),
  new_password: z.string().min(8).regex(/[A-Z]/).regex(/[a-z]/).regex(/\d/),
  confirm_password: z.string(),
}).refine(d => d.new_password === d.confirm_password, {
  message: 'Passwords do not match',
  path: ['confirm_password'],
});

type ProfileForm = z.infer<typeof profileSchema>;
type PasswordForm = z.infer<typeof passwordSchema>;

function SettingsContent() {
  const { user, setUser } = useAuthStore();
  const { theme, setTheme } = useTheme();
  const [activeTab, setActiveTab] = useState('profile');
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  const { register: regProfile, handleSubmit: submitProfile, reset: resetProfile, formState: { errors: profileErrors } } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: { full_name: user?.full_name || '', phone: user?.phone || '', bio: user?.bio || '' },
  });

  const { register: regPassword, handleSubmit: submitPassword, reset: resetPassword, formState: { errors: passErrors } } = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
  });

  useEffect(() => {
    if (user) resetProfile({ full_name: user.full_name, phone: user.phone || '', bio: user.bio || '' });
  }, [user]);

  const onSaveProfile = async (data: ProfileForm) => {
    setSavingProfile(true);
    try {
      const updated = await usersApi.updateMe(data);
      setUser(updated);
      toast.success('Profile updated');
    } catch {
      toast.error('Failed to update profile');
    } finally {
      setSavingProfile(false);
    }
  };

  const onChangePassword = async (data: PasswordForm) => {
    setSavingPassword(true);
    try {
      await authApi.changePassword(data.current_password, data.new_password);
      toast.success('Password changed successfully');
      resetPassword();
    } catch (error: any) {
      toast.error(error?.response?.data?.detail || 'Failed to change password');
    } finally {
      setSavingPassword(false);
    }
  };

  const inputClass = "w-full px-4 py-2.5 bg-background border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 transition-all";
  const labelClass = "block text-sm font-medium mb-1.5";

  const tabs = [
    { id: 'profile', icon: User, label: 'Profile' },
    { id: 'security', icon: Shield, label: 'Security' },
    { id: 'appearance', icon: Palette, label: 'Appearance' },
  ];

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-muted-foreground mt-1">Manage your account and preferences</p>
      </div>

      <div className="flex gap-1 bg-muted/50 p-1 rounded-lg w-fit">
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-all ${
              activeTab === tab.id ? 'bg-card shadow-sm text-foreground' : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'profile' && (
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-4 mb-6 pb-6 border-b border-border">
            <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center text-2xl font-bold text-primary">
              {user?.full_name?.[0]?.toUpperCase()}
            </div>
            <div>
              <h2 className="font-semibold">{user?.full_name}</h2>
              <p className="text-muted-foreground text-sm">{user?.email}</p>
              <span className="px-2 py-0.5 rounded-full text-xs font-medium capitalize bg-primary/10 text-primary mt-1 inline-block">
                {user?.role}
              </span>
            </div>
          </div>

          <form onSubmit={submitProfile(onSaveProfile)} className="space-y-4">
            <div>
              <label className={labelClass}>Full Name</label>
              <input {...regProfile('full_name')} className={inputClass} />
              {profileErrors.full_name && <p className="text-destructive text-xs mt-1">{profileErrors.full_name.message}</p>}
            </div>
            <div>
              <label className={labelClass}>Phone</label>
              <input {...regProfile('phone')} placeholder="+1 (555) 000-0000" className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Bio</label>
              <textarea {...regProfile('bio')} rows={3} placeholder="Tell us a bit about yourself..." className={`${inputClass} resize-none`} />
            </div>
            <button
              type="submit"
              disabled={savingProfile}
              className="flex items-center gap-2 px-6 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
            >
              {savingProfile ? <div className="w-4 h-4 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin" /> : <Save className="w-4 h-4" />}
              Save Changes
            </button>
          </form>
        </div>
      )}

      {activeTab === 'security' && (
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Change Password</h3>
          <form onSubmit={submitPassword(onChangePassword)} className="space-y-4 max-w-sm">
            <div>
              <label className={labelClass}>Current Password</label>
              <input {...regPassword('current_password')} type="password" className={inputClass} />
              {passErrors.current_password && <p className="text-destructive text-xs mt-1">{passErrors.current_password.message}</p>}
            </div>
            <div>
              <label className={labelClass}>New Password</label>
              <input {...regPassword('new_password')} type="password" className={inputClass} />
              {passErrors.new_password && <p className="text-destructive text-xs mt-1">{passErrors.new_password.message}</p>}
            </div>
            <div>
              <label className={labelClass}>Confirm New Password</label>
              <input {...regPassword('confirm_password')} type="password" className={inputClass} />
              {passErrors.confirm_password && <p className="text-destructive text-xs mt-1">{passErrors.confirm_password.message}</p>}
            </div>
            <button
              type="submit"
              disabled={savingPassword}
              className="flex items-center gap-2 px-6 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
            >
              {savingPassword ? <div className="w-4 h-4 border-2 border-primary-foreground border-t-transparent rounded-full animate-spin" /> : <Shield className="w-4 h-4" />}
              Update Password
            </button>
          </form>
        </div>
      )}

      {activeTab === 'appearance' && (
        <div className="bg-card border border-border rounded-xl p-6">
          <h3 className="font-semibold mb-4">Theme</h3>
          <div className="grid grid-cols-3 gap-3">
            {(['light', 'dark', 'system'] as const).map(t => (
              <button
                key={t}
                onClick={() => setTheme(t)}
                className={`p-4 rounded-xl border-2 text-sm font-medium capitalize transition-all ${
                  theme === t ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function SettingsPage() {
  return <DashboardLayout><SettingsContent /></DashboardLayout>;
}
