import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Board, Column } from '@/types';

export function useBoard(projectId: string | null) {
  const queryClient = useQueryClient();

  const boardQuery = useQuery({
    queryKey: ['board', projectId],
    queryFn: async () => {
      if (!projectId) return null;
      const res = await apiClient.get<Board>(`/projects/${projectId}/board`);
      return res.data;
    },
    enabled: !!projectId,
  });

  const createColumnMutation = useMutation({
    mutationFn: async (data: { name: string; order?: number }) => {
      if (!projectId) return;
      const res = await apiClient.post<Column>(`/projects/${projectId}/columns`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['board', projectId] });
    },
  });

  const updateColumnMutation = useMutation({
    mutationFn: async ({ columnId, data }: { columnId: string; data: { name?: string; order?: number } }) => {
      const res = await apiClient.patch<Column>(`/columns/${columnId}`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['board', projectId] });
    },
  });

  const deleteColumnMutation = useMutation({
    mutationFn: async (columnId: string) => {
      await apiClient.delete(`/columns/${columnId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['board', projectId] });
    },
  });

  return {
    board: boardQuery.data,
    isLoadingBoard: boardQuery.isLoading,
    refetchBoard: boardQuery.refetch,
    createColumn: createColumnMutation.mutateAsync,
    isCreatingColumn: createColumnMutation.isPending,
    updateColumn: updateColumnMutation.mutateAsync,
    deleteColumn: deleteColumnMutation.mutateAsync,
  };
}
