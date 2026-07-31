import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { ActivityLog } from '@/types';

export function useProjectActivity(projectId: string | null) {
  const activityQuery = useQuery({
    queryKey: ['project-activity', projectId],
    queryFn: async () => {
      if (!projectId) return [];
      const res = await apiClient.get<ActivityLog[]>(`/projects/${projectId}/activity`);
      return res.data;
    },
    enabled: !!projectId,
  });

  return {
    activities: activityQuery.data || [],
    isLoadingActivities: activityQuery.isLoading,
    refetchActivities: activityQuery.refetch,
  };
}

export function useTaskActivity(taskId: string | null) {
  const activityQuery = useQuery({
    queryKey: ['task-activity', taskId],
    queryFn: async () => {
      if (!taskId) return [];
      const res = await apiClient.get<ActivityLog[]>(`/tasks/${taskId}/activity`);
      return res.data;
    },
    enabled: !!taskId,
  });

  return {
    activities: activityQuery.data || [],
    isLoadingActivities: activityQuery.isLoading,
  };
}
