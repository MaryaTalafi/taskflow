import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import { TimeEntry, TimeReportResponse } from '@/types';

export function useTimeTracking(taskId?: string | null, projectId?: string | null) {
  const queryClient = useQueryClient();

  const timeEntriesQuery = useQuery({
    queryKey: ['time-entries', taskId],
    queryFn: async () => {
      if (!taskId) return [];
      const res = await apiClient.get<TimeEntry[]>(`/tasks/${taskId}/time-entries`);
      return res.data;
    },
    enabled: !!taskId,
  });

  const projectReportQuery = useQuery({
    queryKey: ['time-report', projectId],
    queryFn: async () => {
      if (!projectId) return null;
      const res = await apiClient.get<TimeReportResponse>(`/projects/${projectId}/time-report`);
      return res.data;
    },
    enabled: !!projectId,
  });

  const startTimerMutation = useMutation({
    mutationFn: async (targetTaskId: string) => {
      const res = await apiClient.post<TimeEntry>(`/tasks/${targetTaskId}/time-entries/start`);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['time-entries', taskId] });
    },
  });

  const stopTimerMutation = useMutation({
    mutationFn: async (targetTaskId: string) => {
      const res = await apiClient.post<TimeEntry>(`/tasks/${targetTaskId}/time-entries/stop`);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['time-entries', taskId] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  const createManualEntryMutation = useMutation({
    mutationFn: async ({
      targetTaskId,
      data,
    }: {
      targetTaskId: string;
      data: { started_at: string; ended_at: string; duration_seconds: number; note?: string };
    }) => {
      const res = await apiClient.post<TimeEntry>(`/tasks/${targetTaskId}/time-entries`, data);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['time-entries', taskId] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
    },
  });

  return {
    timeEntries: timeEntriesQuery.data || [],
    isLoadingTimeEntries: timeEntriesQuery.isLoading,
    projectReport: projectReportQuery.data,
    isLoadingReport: projectReportQuery.isLoading,
    startTimer: startTimerMutation.mutateAsync,
    isStartingTimer: startTimerMutation.isPending,
    stopTimer: stopTimerMutation.mutateAsync,
    isStoppingTimer: stopTimerMutation.isPending,
    createManualEntry: createManualEntryMutation.mutateAsync,
  };
}
