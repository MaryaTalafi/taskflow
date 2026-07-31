'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useWorkspace } from '@/hooks/useWorkspaces';
import { toast } from 'sonner';
import { Loader2, ArrowLeft, Plus, Trash } from 'lucide-react';

export default function WorkspaceSettingsPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const workspaceId = params.id;

  const {
    workspace,
    isLoadingWorkspace,
    updateWorkspace,
    deleteWorkspace,
    addMember,
    isAddingMember,
    removeMember,
  } = useWorkspace(workspaceId);

  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');

  // Sync state with workspace details when loaded
  React.useEffect(() => {
    if (workspace) {
      setName(workspace.name);
      setDescription(workspace.description || '');
    }
  }, [workspace]);

  const handleUpdateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    try {
      await updateWorkspace({ name, description });
      toast.success('Workspace updated successfully');
    } catch {
      toast.error('Failed to update workspace');
    }
  };

  const handleInviteMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    try {
      await addMember({ email: inviteEmail, role: 'member' });
      setInviteEmail('');
      toast.success('Member invited successfully!');
    } catch {
      toast.error('Failed to invite member');
    }
  };

  const handleRemoveMember = async (userId: string) => {
    if (!confirm('Are you sure you want to remove this member?')) return;
    try {
      await removeMember(userId);
      toast.success('Member removed');
    } catch {
      toast.error('Failed to remove member');
    }
  };

  const handleDeleteWorkspace = async () => {
    if (!confirm('Delete workspace permanently? This cannot be undone.')) return;
    try {
      await deleteWorkspace();
      toast.success('Workspace deleted');
      router.push('/dashboard');
    } catch {
      toast.error('Failed to delete workspace');
    }
  };

  if (isLoadingWorkspace) {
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
        <span className="text-sm font-medium">Back</span>
      </div>

      <div>
        <h1 className="text-3xl font-bold tracking-tight mb-2 text-white">Workspace Settings</h1>
        <p className="text-neutral-400">Manage workspace name, description, and invite team members.</p>
      </div>

      <div className="bg-neutral-900 border border-neutral-800 rounded-xl overflow-hidden shadow-lg">
        <form onSubmit={handleUpdateWorkspace} className="p-6 border-b border-neutral-800 space-y-4">
          <h2 className="text-lg font-semibold text-white">Workspace Details</h2>
          <div className="space-y-4 max-w-xl">
            <div className="space-y-1">
              <label className="text-sm font-medium text-neutral-300">Workspace Name</label>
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
          <h2 className="text-lg font-semibold text-white">Team Members</h2>

          <form onSubmit={handleInviteMember} className="flex gap-2 max-w-md">
            <input
              type="email"
              placeholder="Invite by email..."
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              className="flex-1 bg-neutral-950 border border-neutral-800 rounded-lg px-4 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
            <button type="submit" disabled={isAddingMember} className="bg-indigo-500 hover:bg-indigo-600 text-white font-medium py-2 px-4 rounded-lg transition-colors text-sm flex items-center gap-1">
              {isAddingMember ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plus className="w-4 h-4" />}
              <span>Invite</span>
            </button>
          </form>
        </div>
      </div>

      <div className="bg-red-950/20 border border-red-900/40 rounded-xl p-6 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-red-400">Danger Zone</h2>
          <p className="text-sm text-neutral-400">Once you delete this workspace, all data will be permanently removed. There is no rollback.</p>
        </div>
        <button onClick={handleDeleteWorkspace} className="bg-red-500/10 hover:bg-red-500/20 text-red-500 border border-red-500/20 font-medium py-2 px-4 rounded-lg transition-colors text-sm">
          Delete Workspace
        </button>
      </div>
    </div>
  );
}
