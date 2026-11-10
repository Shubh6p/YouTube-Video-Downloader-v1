import { useEffect, useRef, useState, useCallback } from 'react';
import { DownloadJob } from '../types/api';
import { getDownloadStatus } from '../services/api';

interface UseDownloadProgressOptions {
  jobId: string | null;
  onUpdate: (job: DownloadJob) => void;
}

export function useDownloadProgress({ jobId, onUpdate }: UseDownloadProgressOptions) {
  const [isConnected, setIsConnected] = useState(false);
  const [isPolling, setIsPolling] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const retryCountRef = useRef(0);
  const pollTimerRef = useRef<any>(null);
  const retryTimerRef = useRef<any>(null);

  const startPolling = useCallback(() => {
    if (!jobId || pollTimerRef.current) return;
    setIsPolling(true);

    const poll = async () => {
      try {
        const job = await getDownloadStatus(jobId);
        onUpdate(job);
        if (['completed', 'failed', 'cancelled'].includes(job.status)) {
          if (pollTimerRef.current) clearInterval(pollTimerRef.current);
          setIsPolling(false);
        }
      } catch {
        // Polling failure, retry next tick
      }
    };

    poll();
    pollTimerRef.current = setInterval(poll, 1000);
  }, [jobId, onUpdate]);

  useEffect(() => {
    if (!jobId) {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
      if (retryTimerRef.current) clearTimeout(retryTimerRef.current);
      setIsConnected(false);
      setIsPolling(false);
      retryCountRef.current = 0;
      return;
    }

    const connectWebSocket = () => {
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${proto}//${window.location.host}/ws/download/${jobId}`;
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        retryCountRef.current = 0;
      };

      ws.onmessage = (event) => {
        try {
          const snapshot = JSON.parse(event.data);
          if (snapshot.job_id) {
            onUpdate(snapshot as DownloadJob);
          }
        } catch {}
      };

      ws.onerror = () => {
        ws.close();
      };

      ws.onclose = (event) => {
        setIsConnected(false);
        wsRef.current = null;

        // Code 1000 means standard terminal close
        if (event.code === 1000 || event.code === 4404) {
          return;
        }

        // Retry with backoff: 1s, 2s, 4s then fallback to polling
        if (retryCountRef.current < 3) {
          const delay = Math.pow(2, retryCountRef.current) * 1000;
          retryCountRef.current += 1;
          retryTimerRef.current = setTimeout(connectWebSocket, delay);
        } else {
          startPolling();
        }
      };
    };

    connectWebSocket();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
      if (retryTimerRef.current) clearTimeout(retryTimerRef.current);
    };
  }, [jobId, onUpdate, startPolling]);

  return { isConnected, isPolling };
}

