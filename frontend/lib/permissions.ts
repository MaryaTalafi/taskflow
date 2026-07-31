import { WorkspaceRole } from '@/types';

export function canManageWorkspace(role?: WorkspaceRole | null): boolean {
  return role === 'admin';
}

export function canManageProject(role?: WorkspaceRole | null): boolean {
  return role === 'admin' || role === 'project_manager';
}

export function canManageMembers(role?: WorkspaceRole | null): boolean {
  return role === 'admin';
}

export function canEditTask(role?: WorkspaceRole | null): boolean {
  return !!role;
}

export function canDeleteTask(role?: WorkspaceRole | null): boolean {
  return role === 'admin' || role === 'project_manager';
}
