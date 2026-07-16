export type AgentType = 
  | 'supervisor'
  | 'planner'
  | 'research'
  | 'writer'
  | 'coder'
  | 'reviewer'
  | 'memory'
  | 'tool'
  | 'browser'
  | 'file'
  | 'image'
  | 'presentation'
  | 'email'
  | 'calendar';

export type WorkflowStatus = 
  | 'pending'
  | 'planning'
  | 'running'
  | 'paused'
  | 'awaiting_human'
  | 'completed'
  | 'failed'
  | 'cancelled';

export interface User {
  id: string;
  email: string;
  username: string;
  full_name?: string;
  avatar_url?: string;
  role: 'admin' | 'user' | 'readonly';
  is_active: boolean;
  created_at: string;
}

export interface Agent {
  id: string;
  name: string;
  agent_type: AgentType;
  llm_provider: string;
  llm_model: string;
  system_prompt: string;
  capabilities: string[];
  available_tools: string[];
  is_active: boolean;
  created_at: string;
}

export interface Workflow {
  id: string;
  session_id: string;
  title: string;
  user_request: string;
  status: WorkflowStatus;
  agent_sequence: string[];
  final_output?: string;
  artifacts: any[];
  error?: string;
  token_usage: Record<string, number>;
  created_at: string;
  completed_at?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system' | 'agent' | 'tool';
  content: string;
  agent_type?: AgentType;
  timestamp: string;
  metadata?: Record<string, any>;
}

export interface WorkflowEvent {
  type: 'status' | 'agent_start' | 'agent_end' | 'tool_call' | 'error' | 'done';
  content: string;
  agent_type?: AgentType;
  workflow_id: string;
  metadata?: Record<string, any>;
  timestamp: string;
}
