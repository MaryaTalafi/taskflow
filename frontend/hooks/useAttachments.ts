import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { Attachment } from '@/types';

export function useAttachments(taskId: string | null) {
  const queryClient = useQueryClient();

  const attachmentsQuery = useQuery({
    queryKey: ['attachments', taskId],
    queryFn: async () => {
      if (!taskId) return [];
      const res = await apiClient.get<Attachment[]>(`/tasks/${taskId}/attachments`);
      return res.data;
    },
    enabled: !!taskId,
  });

  const uploadAttachmentMutation = useMutation({
    mutationFn: async (file: File) => {
      if (!taskId) return;
      const formData = new FormData();
      formData.append('file', file);

      const res = await apiClient.post<Attachment>(`/tasks/${taskId}/attachments`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['attachments', taskId] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  const deleteAttachmentMutation = useMutation({
    mutationFn: async (attachmentId: string) => {
      await apiClient.delete(`/attachments/${attachmentId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['attachments', taskId] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  return {
    attachments: attachmentsQuery.data || [],
    isLoadingAttachments: attachmentsQuery.isLoading,
    uploadAttachment: uploadAttachmentMutation.mutateAsync,
    isUploading: uploadAttachmentMutation.isPending,
    deleteAttachment: deleteAttachmentMutation.mutateAsync,
  };
}
