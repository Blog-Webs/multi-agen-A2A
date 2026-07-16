import { useEffect, useRef, useState } from 'react';
import { useAppStore } from '@/store';
import { WorkflowEvent } from '@/types';

export function useWebSocket(sessionId: string) {
  const ws = useRef<WebSocket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const appendStreamChunk = useAppStore(state => state.appendStreamChunk);
  const addWorkflowEvent = useAppStore(state => state.addWorkflowEvent);
  const addActiveAgent = useAppStore(state => state.addActiveAgent);
  const removeActiveAgent = useAppStore(state => state.removeActiveAgent);

  useEffect(() => {
    if (!sessionId) return;

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
    const socket = new WebSocket(`${wsUrl}/api/v1/chat/ws/${sessionId}`);

    socket.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        // Handle LangGraph streaming events
        if (data.type === 'text' || data.type === 'done') {
          if (data.content) {
            appendStreamChunk(data.content);
          }
        }
        
        // Handle workflow status events
        if (data.type) {
          const wfEvent: WorkflowEvent = data;
          addWorkflowEvent(wfEvent);
          
          if (wfEvent.type === 'agent_start' && wfEvent.agent_type) {
            addActiveAgent(wfEvent.agent_type);
          } else if (wfEvent.type === 'agent_end' && wfEvent.agent_type) {
            removeActiveAgent(wfEvent.agent_type);
          }
        }
      } catch (e) {
        console.error('Error parsing WS message:', e);
      }
    };

    socket.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    };

    ws.current = socket;

    return () => {
      socket.close();
    };
  }, [sessionId, appendStreamChunk, addWorkflowEvent, addActiveAgent, removeActiveAgent]);

  const sendMessage = (message: string) => {
    if (ws.current && isConnected) {
      ws.current.send(JSON.stringify({ message }));
    } else {
      console.error('Cannot send message, WebSocket not connected');
    }
  };

  return { sendMessage, isConnected };
}
