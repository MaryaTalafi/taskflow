'use client';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import apiClient from '@/lib/api-client';
import { BoardResponse, Task, Column } from '@/types';

export function useBoard(projectId: string | null) {
  return useQuery<BoardResponse>({
    queryKey: ['board', projectId],
    queryFn: async () => (await apiClient.get(`/projects/${projectId}/board`)).data,
    enabled: !!projectId,
  });
}

export function useCreateColumn(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { name: string }) =>
      apiClient.post(`/projects/${projectId}/columns`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['board', projectId] }),
  });
}

export function useUpdateColumn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ columnId, ...data }: { columnId: string; name?: string; order?: number }) =>
      apiClient.patch(`/columns/${columnId}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['board'] }),
  });
}

export function useDeleteColumn(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (columnId: string) => apiClient.delete(`/columns/${columnId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['board', projectId] }),
  });
}

export function useTasks(projectId: string | null, filters?: Record<string, string>) {
  return useQuery<Task[]>({
    queryKey: ['tasks', projectId, filters],
    queryFn: async () => {
      const params = new URLSearchParams(filters);
      return (await apiClient.get(`/projects/${projectId}/tasks?${params}`)).data;
    },
    enabled: !!projectId,
  });
}

export function useMyTasks() {
  return useQuery<Task[]>({
    queryKey: ['tasks', 'me'],
    queryFn: async () => (await apiClient.get('/tasks/me')).data,
  });
}

export function useTask(taskId: string | null) {
  return useQuery<Task>({
    queryKey: ['tasks', 'detail', taskId],
    queryFn: async () => (await apiClient.get(`/tasks/${taskId}`)).data,
    enabled: !!taskId,
  });
}

export function useCreateTask(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<Task>) =>
      apiClient.post(`/projects/${projectId}/tasks`, data).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['board', projectId] });
      qc.invalidateQueries({ queryKey: ['tasks', projectId] });
    },
  });
}

export function useUpdateTask(projectId?: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, ...data }: { taskId: string } & Partial<Task>) =>
      apiClient.patch(`/tasks/${taskId}`, data).then((r) => r.data),
    onSuccess: (data: Task) => {
      qc.invalidateQueries({ queryKey: ['board', projectId || data.project_id] });
      qc.invalidateQueries({ queryKey: ['tasks', 'detail', data.id] });
    },
  });
}

export function useDeleteTask(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) => apiClient.delete(`/tasks/${taskId}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['board', projectId] });
      qc.invalidateQueries({ queryKey: ['tasks', projectId] });
    },
  });
}

export function useSubtasks(taskId: string | null) {
  return useQuery({
    queryKey: ['subtasks', taskId],
    queryFn: async () => (await apiClient.get(`/tasks/${taskId}/subtasks`)).data,
    enabled: !!taskId,
  });
}

export function useCreateSubtask(taskId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { title: string }) =>
      apiClient.post(`/tasks/${taskId}/subtasks`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['subtasks', taskId] }),
  });
}

export function useUpdateSubtask(taskId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ subtaskId, ...data }: { subtaskId: string; title?: string; is_done?: boolean }) =>
      apiClient.patch(`/subtasks/${subtaskId}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['subtasks', taskId] }),
  });
}

export function useComments(taskId: string | null) {
  return useQuery({
    queryKey: ['comments', taskId],
    queryFn: async () => (await apiClient.get(`/tasks/${taskId}/comments`)).data,
    enabled: !!taskId,
  });
}

export function useCreateComment(taskId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { content: string }) =>
      apiClient.post(`/tasks/${taskId}/comments`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['comments', taskId] }),
  });
}

export function useTimeEntries(taskId: string | null) {
  return useQuery({
    queryKey: ['time-entries', taskId],
    queryFn: async () => (await apiClient.get(`/tasks/${taskId}/time-entries`)).data,
    enabled: !!taskId,
  });
}

export function useStartTimer(taskId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.post(`/tasks/${taskId}/time-entries/start`).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['time-entries', taskId] }),
  });
}

export function useStopTimer(taskId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.post(`/tasks/${taskId}/time-entries/stop`).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['time-entries', taskId] }),
  });
}

export function useLabels(projectId: string | null) {
  return useQuery({
    queryKey: ['labels', projectId],
    queryFn: async () => (await apiClient.get(`/projects/${projectId}/labels`)).data,
    enabled: !!projectId,
  });
}

export function useActivity(projectId: string | null) {
  return useQuery({
    queryKey: ['activity', projectId],
    queryFn: async () => (await apiClient.get(`/projects/${projectId}/activity`)).data,
    enabled: !!projectId,
  });
}

export function useTaskActivity(taskId: string | null) {
  return useQuery({
    queryKey: ['activity', 'task', taskId],
    queryFn: async () => (await apiClient.get(`/tasks/${taskId}/activity`)).data,
    enabled: !!taskId,
  });
}
