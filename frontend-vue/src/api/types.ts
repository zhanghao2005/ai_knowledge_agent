// 后端统一响应结构
export interface APIResponse<T = unknown> {
  code: number;
  message: string;
  data: T;
  request_id?: string;
}

// 用户
export interface User {
  id: string;
  username: string;
  email: string;
  role: "admin" | "department_admin" | "editor" | "viewer";
  is_active: boolean;
  company_id: string;
  department_id: string | null;
  department_name: string | null;
  created_at: string;
}

// Token
export interface TokenData {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

// 知识库
export interface KnowledgeBase {
  id: string;
  name: string;
  description: string | null;
  embedding_model: string;
  chunk_size: number;
  chunk_overlap: number;
  created_at: string;
  updated_at: string;
}

// 文档
export interface Document {
  id: string;
  kb_id: string;
  title: string;
  file_type: string;
  file_path: string | null;
  source_url: string | null;
  status: string;
  chunk_count: number;
  token_count: number;
  extra_meta: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

// Agent
export interface AgentConfig {
  id: string;
  name: string;
  agent_type: string;
  model: string;
  system_prompt: string | null;
  tools: string[];
  config: Record<string, unknown>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// 对话
export interface Conversation {
  id: string;
  title: string | null;
  messages: ChatMessage[];
  created_at: string;
  updated_at: string;
}

export interface ConversationSummary {
  id: string;
  title: string | null;
  agent_type: string;
  status: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string | null;
  agent_type: string;
  status: string;
  created_at: string;
  updated_at: string;
  messages: MessageDetail[];
}

export interface MessageDetail {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[] | null;
  token_count: number;
  created_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
}

export interface Citation {
  document_id: string;
  document_title: string;
  chunk_id: string;
  content: string;
  score: number;
}

// 部门
export interface Department {
  id: string;
  name: string;
  company_id: string;
  parent_id: string | null;
}
