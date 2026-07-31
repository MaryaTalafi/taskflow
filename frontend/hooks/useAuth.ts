'use client';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import apiClient from '@/lib/api-client';
import { User } from '@/types';
import { useAuthStore } from '@/store/auth-store';

interface LoginPayload { email: string; password: string; }
interface RegisterPayload { email: string; password: string; full_name: string; }

export function useMe() {
  const { isAuthenticated } = useAuthStore();
  return useQuery<User>({
    queryKey: ['me'],
    queryFn: async () => (await apiClient.get('/auth/me')).data,
    enabled: isAuthenticated,
    staleTime: 5 * 60 * 1000,
  });
}

export function useLogin() {
  const { setAuth } = useAuthStore();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: LoginPayload) => {
      const res = await apiClient.post('/auth/login', payload);
      return res.data;
    },
    onSuccess: (data) => {
      setAuth(data.user, data.access_token);
      qc.invalidateQueries({ queryKey: ['me'] });
    },
  });
}

export function useRegister() {
  const { setAuth } = useAuthStore();
  return useMutation({
    mutationFn: async (payload: RegisterPayload) => {
      const res = await apiClient.post('/auth/register', payload);
      return res.data;
    },
    onSuccess: (data) => {
      if (data.access_token) setAuth(data.user || data, data.access_token);
    },
  });
}

export function useLogout() {
  const { clearAuth } = useAuthStore();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.post('/auth/logout'),
    onSettled: () => {
      clearAuth();
      qc.clear();
    },
  });
}
