'use client';

import React from 'react';
import { useWorkspaceStore } from '@/store/workspace-store';
import { useWorkspaces } from '@/hooks/useWorkspaces';
import { useProjects, useCreateProject } from '@/hooks/useProjects';
import { useMyTasks } from '@/hooks/useTasks';
import { Folder, Clock, CheckCircle2, ChevronRight, Plus } from 'lucide-react';
import Link from 'next/link';
import { Workspace } from '@/types';

export default function DashboardPage() {
  const { activeWorkspaceId } = useWorkspaceStore();
  const { workspaces } = useWorkspaces();
  const { data: projects = [], isLoading: loadingProjects } = useProjects(activeWorkspaceId);
  const { data: myTasks = [], isLoading: loadingTasks } = useMyTasks();
  const createProject = useCreateProject(activeWorkspaceId || '');

  const currentWorkspace = workspaces.find((w: Workspace) => w.id === activeWorkspaceId);

  const handleCreateProject = async () => {
    if (!activeWorkspaceId) return;
    const name = prompt('Enter project name:');
    if (!name) return;
    try {
      await createProject.mutateAsync({ name, description: 'Project created via dashboard' });
      toast.success('Project created successfully!');
    } catch {
      toast.error('Failed to create project');
    }
  };

  const completedTasksCount = myTasks.filter((t) => t.column_id === 'done').length;

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight mb-2 text-white">
          Welcome to {currentWorkspace?.name || 'your workspace'}
        </h1>
        <p className="text-neutral-400">Here is an overview of your projects and assigned tasks.</p>
      </div>

      {/* Stats Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className="bg-neutral-900 border border-neutral-800/80 rounded-xl p-6 flex items-center space-x-4 shadow-lg">
          <div className="p-3 bg-indigo-500/10 rounded-lg text-indigo-400">
            <Folder className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-white">{projects.length}</div>
            <div className="text-sm text-neutral-400">Active Projects</div>
          </div>
        </div>

        <div className="bg-neutral-900 border border-neutral-800/80 rounded-xl p-6 flex items-center space-x-4 shadow-lg">
          <div className="p-3 bg-amber-500/10 rounded-lg text-amber-400">
            <Clock className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-white">
              {myTasks.filter((t) => t.column_id !== 'done').length}
            </div>
            <div className="text-sm text-neutral-400">Pending Tasks</div>
          </div>
        </div>

        <div className="bg-neutral-900 border border-neutral-800/80 rounded-xl p-6 flex items-center space-x-4 shadow-lg">
          <div className="p-3 bg-emerald-500/10 rounded-lg text-emerald-400">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-white">{completedTasksCount}</div>
            <div className="text-sm text-neutral-400">Completed Tasks</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* My Tasks Panel */}
        <div className="bg-neutral-900 border border-neutral-800/80 rounded-xl p-6 shadow-lg lg:col-span-2">
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-lg font-semibold text-white">My Tasks</h3>
          </div>
          <div className="space-y-3">
            {loadingTasks ? (
              <div className="text-sm text-neutral-500 py-4 text-center">Loading tasks...</div>
            ) : myTasks.length === 0 ? (
              <div className="text-sm text-neutral-500 py-8 text-center">No tasks assigned to you</div>
            ) : (
              myTasks.map((task) => (
                <div
                  key={task.id}
                  className="flex items-center justify-between p-4 bg-neutral-950 border border-neutral-800/60 rounded-xl hover:border-neutral-700 transition-colors"
                >
                  <div className="flex items-center space-x-3 truncate">
                    <div
                      className={`w-2.5 h-2.5 rounded-full ${
                        task.priority === 'urgent'
                          ? 'bg-red-500'
                          : task.priority === 'high'
                          ? 'bg-orange-500'
                          : 'bg-green-500'
                      }`}
                    />
                    <span className="text-sm font-medium text-white truncate">{task.title}</span>
                  </div>
                  <div className="flex items-center space-x-3 flex-shrink-0">
                    <span className="text-xs text-neutral-500 uppercase">{task.priority}</span>
                    <span className="text-xs bg-neutral-800 text-neutral-400 px-2 py-1 rounded">
                      {task.column_id}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Projects Panel */}
        <div className="bg-neutral-900 border border-neutral-800/80 rounded-xl p-6 shadow-lg">
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-lg font-semibold text-white">Projects</h3>
            {activeWorkspaceId && (
              <button
                onClick={handleCreateProject}
                className="p-1 hover:bg-neutral-800 text-neutral-400 hover:text-white rounded-lg transition-colors"
                title="Create Project"
              >
                <Plus className="w-5 h-5" />
              </button>
            )}
          </div>
          <div className="space-y-3">
            {loadingProjects ? (
              <div className="text-sm text-neutral-500 py-4 text-center">Loading projects...</div>
            ) : projects.length === 0 ? (
              <div className="text-sm text-neutral-500 py-8 text-center">No projects in this workspace</div>
            ) : (
              projects.map((project) => (
                <Link
                  key={project.id}
                  href={`/dashboard/projects/${project.id}`}
                  className="flex items-center justify-between p-4 bg-neutral-950 border border-neutral-800/60 rounded-xl hover:border-neutral-700 transition-colors group"
                >
                  <div className="flex items-center space-x-3">
                    <div className="w-2.5 h-2.5 rounded-full bg-indigo-500" />
                    <span className="text-sm font-medium text-white group-hover:text-indigo-400 transition-colors">
                      {project.name}
                    </span>
                  </div>
                  <ChevronRight className="w-4 h-4 text-neutral-600 group-hover:text-white transition-colors" />
                </Link>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
