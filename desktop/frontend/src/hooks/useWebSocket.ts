/**
 * WebSocket hook for real-time generation progress.
 */

import { useCallback, useEffect, useRef, useState } from "react";

const WS_URL = "ws://127.0.0.1:9721/ws/stream";

export interface GenerationProgress {
  task_id: string;
  current_step: number;
  total_steps: number;
  progress_percent: number;
  elapsed_seconds: number;
  estimated_remaining_seconds: number;
}

interface StreamEvent {
  type: string;
  timestamp: number;
  data: Record<string, any>;
}

interface UseWebSocketReturn {
  connected: boolean;
  progress: GenerationProgress | null;
  lastEvent: StreamEvent | null;
}

export function useWebSocket(): UseWebSocketReturn {
  const [connected, setConnected] = useState(false);
  const [progress, setProgress] = useState<GenerationProgress | null>(null);
  const [lastEvent, setLastEvent] = useState<StreamEvent | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout>>();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        setConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const msg: StreamEvent = JSON.parse(event.data);
          setLastEvent(msg);

          switch (msg.type) {
            case "generation_progress":
              setProgress(msg.data as GenerationProgress);
              break;
            case "generation_complete":
            case "generation_error":
              setProgress(null);
              break;
          }
        } catch {
          // Ignore malformed messages
        }
      };

      ws.onclose = () => {
        setConnected(false);
        wsRef.current = null;
        // Auto-reconnect after 3s
        reconnectTimer.current = setTimeout(connect, 3000);
      };

      ws.onerror = () => {
        ws.close();
      };

      wsRef.current = ws;
    } catch {
      // Connection failed, retry
      reconnectTimer.current = setTimeout(connect, 3000);
    }
  }, []);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return { connected, progress, lastEvent };
}
