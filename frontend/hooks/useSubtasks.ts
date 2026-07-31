import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Subtask } from '@/types';

export function useSubtasks(taskId: string | null) {
  const queryClient = useQueryClient();

  const addSubtaskMutation = useMutation({
    mutationFn: async (data: { title: string; assignee_id?: string }) => {
      if (!taskId) return;
      const res = await apiClient.post<Subtask>(`/tasks/${taskId}/subtasks`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  const updateSubtaskMutation = useMutation({
    mutationFn: async ({ subtaskId, data }: { subtaskId: string; data: { title?: string; is_done?: boolean; assignee_id?: string } }) => {
      const res = await apiClient.patch<Subtask>(`/subtasks/${subtaskId}`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  const deleteSubtaskMutation = useMutation({
    mutationFn: async (subtaskId: string) => {
      await apiClient.delete(`/subtasks/${subtaskId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  return {
    addSubtask: addSubtaskMutation.mutateAsync,
    isAddingSubtask: addSubtaskMutation.isPending,
    updateSubtask: updateSubtaskMutation.mutateAsync,
    deleteSubtask: deleteSubtaskMutation.mutateAsync,
  };
}
