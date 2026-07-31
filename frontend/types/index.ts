export interface User {
  id: string;
  full_name: string;
  email: string;
  avatar_url?: string | null;
  created_at: string;
}

export interface Workspace {
  id: string;
  name: string;
  description?: string | null;
  owner_id: string;
  created_at: string;
}

export type WorkspaceRole = 'admin' | 'project_manager' | 'member';

export interface WorkspaceMember {
  id: string;
  workspace_id: string;
  user_id: string;
  role: WorkspaceRole;
  user?: User;
}

export type ProjectStatus = 'active' | 'archived';

export interface Project {
  id: string;
  workspace_id: string;
  name: string;
  description?: string | null;
  color?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  status: ProjectStatus;
  created_by: string;
  created_at: string;
  task_count?: number;
  done_task_count?: number;
}

export interface ProjectMember {
  id: string;
  project_id: string;
  user_id: string;
  role: WorkspaceRole;
  user?: User;
}

export interface Board {
  id: string;
  project_id: string;
  columns: Column[];
}

export interface Column {
  id: string;
  board_id: string;
  name: string;
  order: number;
  tasks?: Task[];
}

export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent';

export interface Task {
  id: string;
  project_id: string;
  column_id: string;
  title: string;
  description?: string | null;
  priority: TaskPriority;
  start_date?: string | null;
  due_date?: string | null;
  created_by: string;
  order: number;
  created_at: string;
  updated_at: string;
  assignees?: TaskAssignee[];
  task_labels?: TaskLabelItem[];
  subtasks?: Subtask[];
  comments?: Comment[];
  attachments?: Attachment[];
  time_entries?: TimeEntry[];
  _commentCount?: number;
  _attachmentCount?: number;
}

export interface TaskAssignee {
  id: string;
  task_id: string;
  user_id: string;
  user?: User;
}

export interface Label {
  id: string;
  project_id: string;
  name: string;
  color: string;
}

export interface TaskLabelItem {
  id: string;
  task_id: string;
  label_id: string;
  label?: Label;
}

export interface Subtask {
  id: string;
  task_id: string;
  title: string;
  is_done: boolean;
  order: number;
  assignee_id?: string | null;
}

export interface Comment {
  id: string;
  task_id: string;
  user_id: string;
  content: string;
  created_at: string;
  user?: User;
}

export interface Attachment {
  id: string;
  task_id: string;
  file_url: string;
  file_name: string;
  uploaded_by: string;
  created_at: string;
}

export interface TimeEntry {
  id: string;
  task_id: string;
  user_id: string;
  started_at: string;
  ended_at?: string | null;
  duration_seconds?: number | null;
  note?: string | null;
}

export interface ActivityLog {
  id: string;
  project_id?: string | null;
  task_id?: string | null;
  user_id: string;
  action_type: string;
  description: string;
  created_at: string;
  user?: User;
}

export interface Notification {
  id: string;
  user_id: string;
  type: string;
  content: string;
  is_read: boolean;
  link?: string | null;
  created_at: string;
}

export interface BoardResponse {
  id: string;
  project_id: string;
  columns: Column[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}
