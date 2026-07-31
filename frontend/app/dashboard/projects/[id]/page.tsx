'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useProject, useProjectMembers, useDeleteProject } from '@/hooks/useProjects';
import { useBoard, useTasks, useCreateTask, useUpdateTask, useDeleteTask, useSubtasks, useCreateSubtask, useUpdateSubtask, useComments, useCreateComment, useStartTimer, useStopTimer } from '@/hooks/useTasks';
import { useTimerStore } from '@/store/timer-store';
import { useAuthStore } from '@/store/auth-store';
import { formatDuration } from '@/lib/utils';
import { Plus, Trash, Clock, CheckSquare, MessageSquare, Loader2, ArrowRight, Settings, Calendar, List, Layers, Eye } from 'lucide-react';
import { toast } from 'sonner';

export default function ProjectDetailsPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const projectId = params.id;

  const { data: project, isLoading: loadingProject } = useProject(projectId);
  const { data: board, isLoading: loadingBoard } = useBoard(projectId);
  const { data: tasks = [], isLoading: loadingTasks } = useTasks(projectId);
  const { data: members = [] } = useProjectMembers(projectId);

  const createTask = useCreateTask(projectId);
  const updateTask = useUpdateTask(projectId);
  const deleteTask = useDeleteTask(projectId);
  const deleteProject = useDeleteProject();

  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'board' | 'list' | 'calendar'>('board');

  // Task detail specific hooks
  const { data: taskDetails } = useTasks(projectId); // fallback details from main list
  const activeTask = tasks.find(t => t.id === selectedTaskId);

  const { data: subtasks = [], refetch: refetchSubtasks } = useSubtasks(selectedTaskId);
  const { data: comments = [], refetch: refetchComments } = useComments(selectedTaskId);
  const createSubtask = useCreateSubtask(selectedTaskId || '');
  const updateSubtask = useUpdateSubtask(selectedTaskId || '');
  const createComment = useCreateComment(selectedTaskId || '');

  const startTimerMutation = useStartTimer(selectedTaskId || '');
  const stopTimerMutation = useStopTimer(selectedTaskId || '');
  const { activeTimer, startTimer, stopTimer } = useTimerStore();

  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [addingToColumn, setAddingToColumn] = useState<string | null>(null);
  const [newSubtaskTitle, setNewSubtaskTitle] = useState('');
  const [newCommentText, setNewCommentText] = useState('');

  const handleDeleteProject = async () => {
    if (!confirm('Are you sure you want to delete this project?')) return;
    try {
      await deleteProject.mutateAsync(projectId);
      toast.success('Project deleted');
      router.push('/dashboard');
    } catch {
      toast.error('Failed to delete project');
    }
  };

  const handleCreateTask = async (columnId: string) => {
    if (!newTaskTitle.trim()) return;
    try {
      await createTask.mutateAsync({
        title: newTaskTitle,
        column_id: columnId,
        priority: 'medium',
      });
      setNewTaskTitle('');
      setAddingToColumn(null);
      toast.success('Task created');
    } catch {
      toast.error('Failed to create task');
    }
  };

  const handleMoveTask = async (taskId: string, targetColumnId: string) => {
    try {
      await updateTask.mutateAsync({
        taskId,
        column_id: targetColumnId,
      });
      toast.success('Task moved');
    } catch {
      toast.error('Failed to move task');
    }
  };

  const handleAddSubtask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSubtaskTitle.trim() || !selectedTaskId) return;
    try {
      await createSubtask.mutateAsync({ title: newSubtaskTitle });
      setNewSubtaskTitle('');
      refetchSubtasks();
      toast.success('Subtask added');
    } catch {
      toast.error('Failed to add subtask');
    }
  };

  const handleToggleSubtask = async (subtaskId: string, isDone: boolean) => {
    if (!selectedTaskId) return;
    try {
      await updateSubtask.mutateAsync({
        subtaskId,
        is_done: !isDone,
      });
      refetchSubtasks();
    } catch {
      toast.error('Failed to update subtask');
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCommentText.trim() || !selectedTaskId) return;
    try {
      await createComment.mutateAsync({ content: newCommentText });
      setNewCommentText('');
      refetchComments();
      toast.success('Comment posted');
    } catch {
      toast.error('Failed to post comment');
    }
  };

  const handleStartTimer = async (taskId: string, title: string) => {
    try {
      const entry = await startTimerMutation.mutateAsync();
      startTimer(taskId, title, entry.id);
      toast.success('Timer started');
    } catch {
      toast.error('Failed to start timer');
    }
  };

  const handleStopTimer = async () => {
    if (!activeTimer?.taskId) return;
    try {
      await stopTimerMutation.mutateAsync();
      stopTimer();
      toast.success('Timer stopped');
    } catch {
      toast.error('Failed to stop timer');
    }
  };

  if (loadingProject || loadingBoard || loadingTasks) {
    return (
      <div className="h-full flex items-center justify-center bg-neutral-950">
        <Loader2 className="w-8 h-8 text-primary animate-spin" />
      </div>
    );
  }

  // Fallback columns if none returned
  const boardColumns = board?.columns || [
    { id: 'todo', name: 'To Do', order: 1 },
    { id: 'in_progress', name: 'In Progress', order: 2 },
    { id: 'in_review', name: 'In Review', order: 3 },
    { id: 'done', name: 'Done', order: 4 },
  ];

  return (
    <div className="flex flex-col h-full overflow-hidden space-y-4">
      {/* Project details header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-neutral-800 pb-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">{project?.name}</h1>
          <p className="text-neutral-400 text-sm">{project?.description || 'No project description'}</p>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={() => router.push(`/dashboard/projects/${projectId}/settings`)}
            className="flex items-center space-x-1.5 px-3 py-2 bg-neutral-900 border border-neutral-800 hover:bg-neutral-800 text-neutral-300 hover:text-white rounded-lg transition-colors text-sm"
          >
            <Settings className="w-4 h-4" />
            <span>Settings</span>
          </button>
          <button
            onClick={handleDeleteProject}
            className="flex items-center space-x-1.5 px-3 py-2 bg-red-950/20 border border-red-900/40 hover:bg-red-900/30 text-red-400 rounded-lg transition-colors text-sm"
          >
            <Trash className="w-4 h-4" />
            <span>Delete</span>
          </button>
        </div>
      </div>

      {/* Board Columns list */}
      <div className="flex-1 overflow-x-auto pb-4">
        <div className="flex gap-6 h-full min-w-max items-start">
          {boardColumns.map((col) => {
            const colTasks = tasks.filter((t) => t.column_id === col.id);
            return (
              <div key={col.id} className="w-80 bg-neutral-900/40 border border-neutral-800/80 rounded-xl p-4 flex flex-col max-h-full">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="font-semibold text-neutral-200 text-sm">{col.name}</h3>
                  <span className="text-xs font-semibold bg-neutral-800 text-neutral-400 px-2 py-0.5 rounded-full">
                    {colTasks.length}
                  </span>
                </div>

                <div className="flex-1 overflow-y-auto space-y-3 pr-1">
                  {colTasks.map((task) => (
                    <div
                      key={task.id}
                      onClick={() => setSelectedTaskId(task.id)}
                      className="bg-neutral-900 border border-neutral-800/80 hover:border-neutral-700 p-4 rounded-xl cursor-pointer hover:shadow-lg transition-all group relative space-y-3"
                    >
                      <div className="flex items-center justify-between">
                        <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded ${
                          task.priority === 'urgent'
                            ? 'bg-red-500/10 text-red-400 border border-red-500/20'
                            : task.priority === 'high'
                            ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20'
                            : 'bg-green-500/10 text-green-400 border border-green-500/20'
                        }`}>
                          {task.priority}
                        </span>
                      </div>
                      <h4 className="text-sm font-semibold text-white leading-snug">{task.title}</h4>

                      {/* Small Quick Action footer */}
                      <div className="flex items-center justify-between text-neutral-500 text-xs pt-1 border-t border-neutral-800/50">
                        <div className="flex items-center space-x-2">
                          {col.id !== 'done' && (
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                const nextColIndex = boardColumns.findIndex(c => c.id === col.id) + 1;
                                if (nextColIndex < boardColumns.length) {
                                  handleMoveTask(task.id, boardColumns[nextColIndex].id);
                                }
                              }}
                              className="text-neutral-500 hover:text-white transition-colors"
                              title="Move forward"
                            >
                              <ArrowRight className="w-3.5 h-3.5" />
                            </button>
                          )}
                        </div>

                        {/* Start timer */}
                        {activeTimer?.taskId === task.id ? (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleStopTimer();
                            }}
                            className="bg-red-500/10 hover:bg-red-500/20 text-red-500 p-1 rounded-md transition-colors"
                            title="Stop Timer"
                          >
                            ■ Stop
                          </button>
                        ) : (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleStartTimer(task.id, task.title);
                            }}
                            className="opacity-0 group-hover:opacity-100 flex items-center space-x-1 hover:text-emerald-400 text-neutral-400 transition-all text-[11px]"
                          >
                            <Clock className="w-3 h-3" />
                            <span>Start Timer</span>
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                {addingToColumn === col.id ? (
                  <div className="mt-3 space-y-2">
                    <input
                      type="text"
                      placeholder="Task Title..."
                      value={newTaskTitle}
                      onChange={(e) => setNewTaskTitle(e.target.value)}
                      className="w-full bg-neutral-950 border border-neutral-800 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
                    />
                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => handleCreateTask(col.id)}
                        className="bg-indigo-500 hover:bg-indigo-600 text-white px-3 py-1 rounded-md text-xs font-semibold"
                      >
                        Add
                      </button>
                      <button
                        onClick={() => setAddingToColumn(null)}
                        className="text-neutral-400 hover:text-white text-xs px-2"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    onClick={() => setAddingToColumn(col.id)}
                    className="mt-3 flex items-center justify-center space-x-2 py-2 hover:bg-neutral-800/40 text-neutral-400 hover:text-white rounded-lg transition-colors border border-dashed border-neutral-800/50 text-xs font-medium"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Add Task</span>
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Task details side panel */}
      {selectedTaskId && activeTask && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-lg h-full bg-neutral-900 border-l border-neutral-800 p-6 flex flex-col shadow-2xl space-y-6 overflow-y-auto">
            <div className="flex items-center justify-between border-b border-neutral-800 pb-4">
              <span className="text-xs font-mono text-neutral-400">TASK DETAIL</span>
              <button
                onClick={() => setSelectedTaskId(null)}
                className="text-neutral-500 hover:text-white transition-colors"
              >
                ✕ Close
              </button>
            </div>

            <div className="space-y-1">
              <h2 className="text-xl font-bold text-white">{activeTask.title}</h2>
              <span className="text-xs text-neutral-500 bg-neutral-800 px-2 py-0.5 rounded uppercase">
                {activeTask.priority}
              </span>
            </div>

            {/* Subtasks checklist */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-neutral-300 flex items-center space-x-1.5">
                  <CheckSquare className="w-4 h-4 text-indigo-400" />
                  <span>Subtasks</span>
                </h3>
              </div>

              <div className="space-y-2">
                {subtasks.map((sub) => (
                  <div
                    key={sub.id}
                    className="flex items-center space-x-3 p-3 bg-neutral-950 border border-neutral-800/60 rounded-xl"
                  >
                    <input
                      type="checkbox"
                      checked={sub.is_done}
                      onChange={() => handleToggleSubtask(sub.id, sub.is_done)}
                      className="rounded border-neutral-700 bg-neutral-800 text-indigo-500 focus:ring-indigo-500/50 cursor-pointer w-4 h-4"
                    />
                    <span className={`text-sm ${sub.is_done ? 'line-through text-neutral-500' : 'text-neutral-300'}`}>
                      {sub.title}
                    </span>
                  </div>
                ))}
              </div>

              <form onSubmit={handleAddSubtask} className="flex gap-2">
                <input
                  type="text"
                  placeholder="New subtask title..."
                  value={newSubtaskTitle}
                  onChange={(e) => setNewSubtaskTitle(e.target.value)}
                  className="flex-1 bg-neutral-950 border border-neutral-800 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
                <button type="submit" className="bg-neutral-800 hover:bg-neutral-700 text-white px-3 py-1.5 rounded-lg text-xs font-semibold">
                  Add
                </button>
              </form>
            </div>

            {/* Comments list */}
            <div className="space-y-4 border-t border-neutral-800 pt-6">
              <h3 className="text-sm font-semibold text-neutral-300 flex items-center space-x-1.5">
                <MessageSquare className="w-4 h-4 text-indigo-400" />
                <span>Comments</span>
              </h3>

              <div className="space-y-3 max-h-48 overflow-y-auto pr-1">
                {comments.map((comment) => (
                  <div key={comment.id} className="bg-neutral-950 border border-neutral-800/50 p-3 rounded-lg text-sm">
                    <div className="flex justify-between items-center text-xs text-neutral-500 mb-1">
                      <span>{comment.user?.full_name || 'Team member'}</span>
                      <span>{new Date(comment.created_at).toLocaleDateString()}</span>
                    </div>
                    <p className="text-neutral-300 text-xs">{comment.content}</p>
                  </div>
                ))}
              </div>

              <form onSubmit={handleAddComment} className="flex gap-2">
                <input
                  type="text"
                  placeholder="Write a comment..."
                  value={newCommentText}
                  onChange={(e) => setNewCommentText(e.target.value)}
                  className="flex-1 bg-neutral-950 border border-neutral-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
                <button type="submit" className="bg-indigo-500 hover:bg-indigo-600 text-white px-4 py-2 rounded-lg text-xs font-semibold">
                  Send
                </button>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
