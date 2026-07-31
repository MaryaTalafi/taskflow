import { create } from 'zustand';

interface ActiveTimer {
  taskId: string;
  taskTitle: string;
  startTime: number;
  timeEntryId?: string;
}

interface TimerState {
  activeTimer: ActiveTimer | null;
  elapsedSeconds: number;
  startTimer: (taskId: string, taskTitle: string, timeEntryId?: string) => void;
  stopTimer: () => void;
  tick: () => void;
}

export const useTimerStore = create<TimerState>((set, get) => ({
  activeTimer: null,
  elapsedSeconds: 0,
  startTimer: (taskId, taskTitle, timeEntryId) =>
    set({
      activeTimer: {
        taskId,
        taskTitle,
        startTime: Date.now(),
        timeEntryId,
      },
      elapsedSeconds: 0,
    }),
  stopTimer: () =>
    set({
      activeTimer: null,
      elapsedSeconds: 0,
    }),
  tick: () => {
    const { activeTimer } = get();
    if (activeTimer) {
      const seconds = Math.floor((Date.now() - activeTimer.startTime) / 1000);
      set({ elapsedSeconds: seconds });
    }
  },
}));
