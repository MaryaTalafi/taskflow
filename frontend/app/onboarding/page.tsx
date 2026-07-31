'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useWorkspaceStore } from '@/store/workspace-store';
import { useWorkspaces } from '@/hooks/useWorkspaces';
import { toast } from 'sonner';
import { LayoutGrid, Loader2 } from 'lucide-react';

export default function OnboardingPage() {
  const router = useRouter();
  const { setActiveWorkspaceId } = useWorkspaceStore();
  const { createWorkspace, isCreatingWorkspace } = useWorkspaces();
  const [workspaceName, setWorkspaceName] = useState('');
  const [description, setDescription] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!workspaceName.trim()) return;

    try {
      const workspace = await createWorkspace({
        name: workspaceName,
        description: description || undefined,
      });
      setActiveWorkspaceId(workspace.id);
      toast.success('Workspace created successfully!');
      router.push('/dashboard');
    } catch {
      toast.error('Failed to create workspace. Please try again.');
    }
  };

  return (
    <div className="min-h-screen bg-neutral-950 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-neutral-900 border border-neutral-800 rounded-2xl p-8 shadow-2xl space-y-6">
        <div className="flex flex-col items-center space-y-2 text-center">
          <div className="w-12 h-12 rounded-xl bg-primary flex items-center justify-center shadow-lg shadow-primary/20">
            <LayoutGrid className="w-6 h-6 text-primary-foreground" />
          </div>
          <h1 className="text-2xl font-bold text-white mt-4">Welcome to TaskFlow</h1>
          <p className="text-neutral-400 text-sm">
            Let&apos;s start by setting up your first team workspace.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <label className="text-sm font-medium text-neutral-300" htmlFor="workspaceName">
              Workspace Name
            </label>
            <input
              id="workspaceName"
              type="text"
              required
              value={workspaceName}
              onChange={(e) => setWorkspaceName(e.target.value)}
              placeholder="Acme Corp, Product Team, etc."
              className="w-full bg-neutral-950 border border-neutral-800 rounded-lg px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-ring text-sm placeholder:text-neutral-600"
            />
          </div>

          <div className="space-y-1">
            <label className="text-sm font-medium text-neutral-300" htmlFor="description">
              Description (Optional)
            </label>
            <textarea
              id="description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="What does your team focus on?"
              className="w-full bg-neutral-950 border border-neutral-800 rounded-lg px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-ring text-sm min-h-[100px] placeholder:text-neutral-600"
            />
          </div>

          <button
            type="submit"
            disabled={isCreatingWorkspace || !workspaceName.trim()}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-primary text-primary-foreground font-medium text-sm hover:bg-primary/90 transition-colors disabled:opacity-60"
          >
            {isCreatingWorkspace ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
            Create Workspace & Continue
          </button>
        </form>
      </div>
    </div>
  );
}
