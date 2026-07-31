import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Label } from '@/types';

export function useLabels(projectId: string | null) {
  const queryClient = useQueryClient();

  const labelsQuery = useQuery({
    queryKey: ['labels', projectId],
    queryFn: async () => {
      if (!projectId) return [];
      const res = await apiClient.get<Label[]>(`/projects/${projectId}/labels`);
      return res.data;
    },
    enabled: !!projectId,
  });

  const createLabelMutation = useMutation({
    mutationFn: async (data: { name: string; color: string }) => {
      if (!projectId) return;
      const res = await apiClient.post<Label>(`/projects/${projectId}/labels`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['labels', projectId] });
    },
  });

  const deleteLabelMutation = useMutation({
    mutationFn: async (labelId: string) => {
      await apiClient.delete(`/labels/${labelId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['labels', projectId] });
    },
  });

  return {
    labels: labelsQuery.data || [],
    isLoadingLabels: labelsQuery.isLoading,
    createLabel: createLabelMutation.mutateAsync,
    deleteLabel: deleteLabelMutation.mutateAsync,
  };
}

export function useTaskLabels(taskId: string | null) {
  const queryClient = useQueryClient();

  const attachLabelMutation = useMutation({
    mutationFn: async (labelId: string) => {
      if (!taskId) return;
      await apiClient.post(`/tasks/${taskId}/labels/${labelId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  const detachLabelMutation = useMutation({
    mutationFn: async (labelId: string) => {
      if (!taskId) return;
      await apiClient.delete(`/tasks/${taskId}/labels/${labelId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  return {
    attachLabel: attachLabelMutation.mutateAsync,
    detachLabel: detachLabelMutation.mutateAsync,
  };
}
