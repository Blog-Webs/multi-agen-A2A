import { create } from 'zustand';
import { User, Agent, Workflow, ChatMessage, WorkflowEvent } from '@/types';

interface AppState {
  // Auth State
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  setAuth: (user: User, token: string) => void;
  logout: () => void;

  // Session State
  sessionId: string;
  setSessionId: (id: string) => void;

  // Chat State
  messages: ChatMessage[];
  addMessage: (msg: ChatMessage) => void;
  appendStreamChunk: (content: string) => void;
  clearMessages: () => void;

  // Workflow State
  activeWorkflowId: string | null;
  workflowStatus: string;
  activeAgents: string[];
  workflowEvents: WorkflowEvent[];
  setWorkflowState: (id: string, status: string) => void;
  addWorkflowEvent: (event: WorkflowEvent) => void;
  addActiveAgent: (agent: string) => void;
  removeActiveAgent: (agent: string) => void;
  clearWorkflowState: () => void;

  // Global UI State
  isSidebarOpen: boolean;
  toggleSidebar: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  token: null,
  isAuthenticated: false,
  setAuth: (user, token) => set({ user, token, isAuthenticated: true }),
  logout: () => set({ user: null, token: null, isAuthenticated: false }),

  sessionId: '',
  setSessionId: (id) => set({ sessionId: id }),

  messages: [],
  addMessage: (msg) => set((state) => ({ messages: [...state.messages, msg] })),
  appendStreamChunk: (content) => set((state) => {
    const lastMsg = state.messages[state.messages.length - 1];
    if (lastMsg && lastMsg.role === 'assistant') {
      const updatedMessages = [...state.messages];
      updatedMessages[updatedMessages.length - 1] = {
        ...lastMsg,
        content: lastMsg.content + content
      };
      return { messages: updatedMessages };
    } else {
      return {
        messages: [
          ...state.messages,
          {
            id: Date.now().toString(),
            role: 'assistant',
            content,
            timestamp: new Date().toISOString()
          }
        ]
      };
    }
  }),
  clearMessages: () => set({ messages: [] }),

  activeWorkflowId: null,
  workflowStatus: 'idle',
  activeAgents: [],
  workflowEvents: [],
  setWorkflowState: (id, status) => set({ activeWorkflowId: id, workflowStatus: status }),
  addWorkflowEvent: (event) => set((state) => ({ 
    workflowEvents: [...state.workflowEvents, event],
    workflowStatus: event.type === 'done' ? 'completed' : event.type === 'error' ? 'failed' : 'running'
  })),
  addActiveAgent: (agent) => set((state) => ({
    activeAgents: state.activeAgents.includes(agent) ? state.activeAgents : [...state.activeAgents, agent]
  })),
  removeActiveAgent: (agent) => set((state) => ({
    activeAgents: state.activeAgents.filter(a => a !== agent)
  })),
  clearWorkflowState: () => set({ activeWorkflowId: null, workflowStatus: 'idle', activeAgents: [], workflowEvents: [] }),

  isSidebarOpen: true,
  toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
}));
