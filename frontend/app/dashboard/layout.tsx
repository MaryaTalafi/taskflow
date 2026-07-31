'use client';

import React, { useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/store/auth-store';
import { useWorkspaceStore } from '@/store/workspace-store';
import { useTimerStore } from '@/store/timer-store';
import { useLogout } from '@/hooks/useAuth';
import { useWorkspaces } from '@/hooks/useWorkspaces';
import { useProjects } from '@/hooks/useProjects';
import { formatDuration } from '@/lib/utils';
import { LayoutGrid, Folder, LogOut, Clock, Settings, User as UserIcon, Plus } from 'lucide-react';
import { toast } from 'sonner';
import { Workspace } from '@/types';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { user } = useAuthStore();
  const logout = useLogout();
  const { activeWorkspaceId, setActiveWorkspaceId } = useWorkspaceStore();
  const { activeTimer, elapsedSeconds, stopTimer, tick } = useTimerStore();

  const { workspaces, createWorkspace } = useWorkspaces();
  const { data: projects = [] } = useProjects(activeWorkspaceId);

  // Tick the timer
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (activeTimer) {
      interval = setInterval(() => {
        tick();
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [activeTimer, tick]);

  // Set default workspace if none selected
  useEffect(() => {
    if (workspaces.length > 0 && !activeWorkspaceId) {
      setActiveWorkspaceId(workspaces[0].id);
    }
  }, [workspaces, activeWorkspaceId, setActiveWorkspaceId]);

  const currentWorkspace = workspaces.find((w: Workspace) => w.id === activeWorkspaceId);

  const handleLogout = async () => {
    try {
      await logout.mutateAsync();
      toast.success('Logged out successfully');
      router.push('/login');
    } catch {
      toast.error('Logout failed');
    }
  };

  const handleCreateWorkspace = async () => {
    const name = prompt('Enter workspace name:');
    if (!name) return;
    try {
      await createWorkspace({ name });
      toast.success('Workspace created!');
    } catch {
      toast.error('Failed to create workspace');
    }
  };

  return (
    <div className="flex h-screen bg-neutral-950 text-neutral-100 font-sans overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 border-r border-neutral-800 bg-neutral-900/50 flex flex-col backdrop-blur-xl">
        <div className="p-4 border-b border-neutral-800 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <LayoutGrid className="w-5 h-5 text-indigo-400" />
            <select
              value={activeWorkspaceId || ''}
              onChange={(e) => setActiveWorkspaceId(e.target.value || null)}
              className="bg-transparent border-none text-sm font-semibold focus:ring-0 focus:outline-none max-w-[150px] cursor-pointer"
            >
              <option value="" disabled>Select Workspace</option>
              {workspaces.map((w: Workspace) => (
                <option key={w.id} value={w.id} className="bg-neutral-900 text-white">
                  {w.name}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={handleCreateWorkspace}
            className="p-1 rounded hover:bg-neutral-800 text-neutral-400 hover:text-white transition-colors"
            title="Create Workspace"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>

        <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
          <Link
            href="/dashboard"
            className="flex items-center space-x-2 px-3 py-2 rounded-md hover:bg-neutral-800 text-neutral-300 hover:text-white transition-colors text-sm font-medium"
          >
            <LayoutGrid className="w-4 h-4" />
            <span>Dashboard</span>
          </Link>

          {activeWorkspaceId && (
            <Link
              href={`/dashboard/workspaces/${activeWorkspaceId}/settings`}
              className="flex items-center space-x-2 px-3 py-2 rounded-md hover:bg-neutral-800 text-neutral-300 hover:text-white transition-colors text-sm font-medium"
            >
              <Settings className="w-4 h-4" />
              <span>Workspace Settings</span>
            </Link>
          )}

          <div className="text-xs font-semibold text-neutral-500 uppercase tracking-wider pt-6 pb-2 px-3">
            Projects
          </div>
          <div className="space-y-1">
            {projects.map((project) => (
              <Link
                key={project.id}
                href={`/dashboard/projects/${project.id}`}
                className="flex items-center space-x-2 px-3 py-2 rounded-md hover:bg-neutral-800 text-neutral-300 hover:text-white transition-colors text-sm"
              >
                <Folder className="w-4 h-4 text-indigo-400" />
                <span className="truncate">{project.name}</span>
              </Link>
            ))}
            {projects.length === 0 && (
              <div className="text-xs text-neutral-600 px-3 py-2">No projects yet</div>
            )}
          </div>
        </nav>

        <div className="p-4 border-t border-neutral-800 bg-neutral-900/20">
          <div className="flex items-center space-x-3 mb-4">
            <div className="w-8 h-8 rounded-full bg-indigo-500 flex items-center justify-center text-sm font-bold text-white shadow-md">
              {user?.full_name?.[0] || 'U'}
            </div>
            <div className="flex-1 truncate">
              <div className="text-sm font-medium truncate text-white">{user?.full_name}</div>
              <div className="text-xs text-neutral-500 truncate">{user?.email}</div>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center space-x-2 px-3 py-2 text-sm text-neutral-400 hover:text-white hover:bg-neutral-800 rounded-md transition-colors"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="h-16 border-b border-neutral-800 bg-neutral-900/50 flex items-center justify-between px-6 backdrop-blur-xl">
          <div className="flex items-center space-x-4">
            <span className="text-sm font-medium text-neutral-300">
              {currentWorkspace ? `${currentWorkspace.name} / Dashboard` : 'Dashboard'}
            </span>
          </div>

          {/* Global Timer Bar */}
          {activeTimer && (
            <div className="flex items-center space-x-3 bg-neutral-900 border border-neutral-800 rounded-full px-4 py-1.5 shadow-lg max-w-sm truncate animate-pulse">
              <Clock className="w-4 h-4 text-emerald-400" />
              <span className="text-sm font-mono font-medium text-emerald-400">
                {formatDuration(elapsedSeconds)}
              </span>
              <span className="text-xs text-neutral-400 truncate max-w-[120px]">
                {activeTimer.taskTitle}
              </span>
              <button
                onClick={() => stopTimer()}
                className="w-6 h-6 rounded-full bg-red-500/20 text-red-500 hover:bg-red-500/30 flex items-center justify-center transition-colors text-xs font-bold"
              >
                ■
              </button>
            </div>
          )}
        </header>

        {/* Page Content */}
        <main className="flex-1 overflow-auto bg-neutral-950 p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
