'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useProject, useUpdateProject, useDeleteProject, useProjectMembers, useAddProjectMember, useRemoveProjectMember } from '@/hooks/useProjects';
import { toast } from 'sonner';
import { Loader2, ArrowLeft, Plus, Trash } from 'lucide-react';

export default function ProjectSettingsPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const projectId = params.id;

  const { data: project, isLoading: loadingProject } = useProject(projectId);
  const { data: members = [], isLoading: loadingMembers } = useProjectMembers(projectId);

  const updateProject = useUpdateProject(projectId);
  const deleteProject = useDeleteProject();
  const addMember = useAddProjectMember(projectId);
  const removeMember = useRemoveProjectMember(projectId);

  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');

  React.useEffect(() => {
    if (project) {
      setName(project.name);
      setDescription(project.description || '');
    }
  }, [project]);

  const handleUpdateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    try {
      await updateProject.mutateAsync({ name, description });
      toast.success('Project details updated successfully');
    } catch {
      toast.error('Failed to update project');
    }
  };

  const handleInviteMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    try {
      await addMember.mutateAsync({ email: inviteEmail, role: 'member' });
      setInviteEmail('');
      toast.success('Member invited to project!');
    } catch {
      toast.error('Failed to invite member');
    }
  };

  const handleRemoveMember = async (userId: string) => {
    if (!confirm('Are you sure you want to remove this member from the project?')) return;
    try {
      await removeMember.mutateAsync(userId);
      toast.success('Member removed');
    } catch {
      toast.error('Failed to remove member');
    }
  };

  const handleDeleteProject = async () => {
    if (!confirm('Are you sure you want to delete this project? This action is permanent.')) return;
    try {
      await deleteProject.mutateAsync(projectId);
      toast.success('Project deleted');
      router.push('/dashboard');
    } catch {
      toast.error('Failed to delete project');
    }
  };

  if (loadingProject || loadingMembers) {
    return (
      <div className="h-full flex items-center justify-center bg-neutral-950">
        <Loader2 className="w-8 h-8 text-primary animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div className="flex items-center space-x-2 text-neutral-400 hover:text-white transition-colors cursor-pointer" onClick={() => router.back()}>
        <ArrowLeft className="w-4 h-4" />
        <span className="text-sm font-medium">Back to Project</span>
      </div>

      <div>
        <h1 className="text-3xl font-bold tracking-tight mb-2 text-white">Project Settings</h1>
        <p className="text-neutral-400">Manage project details, descriptions, and project-level members.</p>
      </div>

      <div className="bg-neutral-900 border border-neutral-800 rounded-xl overflow-hidden shadow-lg">
        <form onSubmit={handleUpdateProject} className="p-6 border-b border-neutral-800 space-y-4">
          <h2 className="text-lg font-semibold text-white">Project Information</h2>
          <div className="space-y-4 max-w-xl">
            <div className="space-y-1">
              <label className="text-sm font-medium text-neutral-300">Project Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full bg-neutral-950 border border-neutral-800 rounded-lg px-4 py-2.5 text-white focus:outline-none focus:ring-1 focus:ring-indigo-500 text-sm"
              />
            </div>
            <div className="space-y-1">
              <label className="text-sm font-medium text-neutral-300">Description</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full bg-neutral-950 border border-neutral-800 rounded-lg px-4 py-2.5 text-white focus:outline-none focus:ring-1 focus:ring-indigo-500 text-sm min-h-[100px]"
              />
            </div>
            <button type="submit" className="bg-indigo-500 hover:bg-indigo-600 text-white font-medium py-2 px-4 rounded-lg transition-colors text-sm">
              Save Changes
            </button>
          </div>
        </form>

        <div className="p-6 space-y-6">
          <h2 className="text-lg font-semibold text-white">Project Members</h2>

          <form onSubmit={handleInviteMember} className="flex gap-2 max-w-md">
            <input
              type="email"
              placeholder="Invite member by email..."
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              className="flex-1 bg-neutral-950 border border-neutral-800 rounded-lg px-4 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
            <button type="submit" className="bg-indigo-500 hover:bg-indigo-600 text-white font-medium py-2 px-4 rounded-lg transition-colors text-sm flex items-center gap-1">
              <Plus className="w-4 h-4" />
              <span>Invite</span>
            </button>
          </form>

          <div className="space-y-3">
            {members.map((member) => (
              <div key={member.id} className="flex items-center justify-between p-4 bg-neutral-950 border border-neutral-800/60 rounded-xl">
                <div className="flex items-center space-x-3">
                  <div className="w-8 h-8 rounded-full bg-indigo-500 flex items-center justify-center font-bold text-white text-xs">
                    {member.user?.full_name?.[0] || 'U'}
                  </div>
                  <div>
                    <div className="text-sm font-medium text-white">{member.user?.full_name}</div>
                    <div className="text-xs text-neutral-500">{member.user?.email}</div>
                  </div>
                </div>
                <button
                  onClick={() => handleRemoveMember(member.user_id)}
                  className="p-1 hover:bg-red-500/10 text-neutral-500 hover:text-red-500 rounded-md transition-colors"
                  title="Remove from project"
                >
                  <Trash className="w-4 h-4" />
                </button>
              </div>
            ))}
            {members.length === 0 && (
              <div className="text-xs text-neutral-500">No project members yet.</div>
            )}
          </div>
        </div>
      </div>

      <div className="bg-red-950/20 border border-red-900/40 rounded-xl p-6 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-red-400">Danger Zone</h2>
          <p className="text-sm text-neutral-400">Once you delete this project, all data, tasks, and history are lost forever.</p>
        </div>
        <button onClick={handleDeleteProject} className="bg-red-500/10 hover:bg-red-500/20 text-red-500 border border-red-500/20 font-medium py-2 px-4 rounded-lg transition-colors text-sm">
          Delete Project
        </button>
      </div>
    </div>
  );
}
