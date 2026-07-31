'use client';
import { useEffect, useRef, useCallback } from 'react';
import { useAuthStore } from '@/store/auth-store';
import { useQueryClient } from '@tanstack/react-query';

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000/ws/notifications';

export function useSocket() {
  const { accessToken, isAuthenticated } = useAuthStore();
  const ws = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const queryClient = useQueryClient();

  const connect = useCallback(() => {
    if (!isAuthenticated || !accessToken) return;
    if (ws.current?.readyState === WebSocket.OPEN) return;

    const url = `${WS_URL}?token=${accessToken}`;
    ws.current = new WebSocket(url);

    ws.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        // Invalidate notifications cache so Bell re-fetches
        queryClient.invalidateQueries({ queryKey: ['notifications'] });
        // Dispatch custom event for toast listener
        window.dispatchEvent(new CustomEvent('ws-notification', { detail: data }));
      } catch {
        // ignore malformed messages
      }
    };

    ws.current.onclose = () => {
      reconnectTimer.current = setTimeout(connect, 5000);
    };

    ws.current.onerror = () => {
      ws.current?.close();
    };
  }, [accessToken, isAuthenticated, queryClient]);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      ws.current?.close();
    };
  }, [connect]);
}
