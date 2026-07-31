import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Role, Workspace, WorkspaceMember } from '@/types';
import { useAuthStore } from '@/store/auth-store';

export function useWorkspaces() {
  const queryClient = useQueryClient();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  const workspacesQuery = useQuery({
    queryKey: ['workspaces'],
    queryFn: async () => {
      const res = await apiClient.get<Workspace[]>('/workspaces');
      return res.data;
    },
    enabled: isAuthenticated,
  });

  const createWorkspaceMutation = useMutation({
    mutationFn: async (data: { name: string; description?: string }) => {
      const res = await apiClient.post<Workspace>('/workspaces', data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    },
  });

  return {
    workspaces: workspacesQuery.data || [],
    isLoadingWorkspaces: workspacesQuery.isLoading,
    createWorkspace: createWorkspaceMutation.mutateAsync,
    isCreatingWorkspace: createWorkspaceMutation.isPending,
  };
}

export function useWorkspace(workspaceId: string | null) {
  const queryClient = useQueryClient();

  const workspaceQuery = useQuery({
    queryKey: ['workspace', workspaceId],
    queryFn: async () => {
      if (!workspaceId) return null;
      const res = await apiClient.get<Workspace>(`/workspaces/${workspaceId}`);
      return res.data;
    },
    enabled: !!workspaceId,
  });

  const updateWorkspaceMutation = useMutation({
    mutationFn: async (data: { name?: string; description?: string }) => {
      if (!workspaceId) return;
      const res = await apiClient.patch<Workspace>(`/workspaces/${workspaceId}`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspace', workspaceId] });
      queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    },
  });

  const deleteWorkspaceMutation = useMutation({
    mutationFn: async () => {
      if (!workspaceId) return;
      await apiClient.delete(`/workspaces/${workspaceId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces'] });
    },
  });

  const addMemberMutation = useMutation({
    mutationFn: async (data: { email: string; role: Role }) => {
      if (!workspaceId) return;
      const res = await apiClient.post<WorkspaceMember>(`/workspaces/${workspaceId}/members`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspace', workspaceId] });
    },
  });

  const removeMemberMutation = useMutation({
    mutationFn: async (userId: string) => {
      if (!workspaceId) return;
      await apiClient.delete(`/workspaces/${workspaceId}/members/${userId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspace', workspaceId] });
    },
  });

  const updateMemberRoleMutation = useMutation({
    mutationFn: async ({ userId, role }: { userId: string; role: Role }) => {
      if (!workspaceId) return;
      await apiClient.patch(`/workspaces/${workspaceId}/members/${userId}`, { role });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspace', workspaceId] });
    },
  });

  return {
    workspace: workspaceQuery.data,
    isLoadingWorkspace: workspaceQuery.isLoading,
    updateWorkspace: updateWorkspaceMutation.mutateAsync,
    deleteWorkspace: deleteWorkspaceMutation.mutateAsync,
    addMember: addMemberMutation.mutateAsync,
    isAddingMember: addMemberMutation.isPending,
    removeMember: removeMemberMutation.mutateAsync,
    updateMemberRole: updateMemberRoleMutation.mutateAsync,
  };
}
