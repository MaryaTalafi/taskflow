import { create } from 'zustand';

interface WorkspaceState {
  activeWorkspaceId: string | null;
  sidebarOpen: boolean;
  setActiveWorkspaceId: (id: string | null) => void;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
}

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  activeWorkspaceId: null,
  sidebarOpen: true,
  setActiveWorkspaceId: (id) => set({ activeWorkspaceId: id }),
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
}));
