import { useEffect, useRef, useState, useCallback } from 'react';
import { toast } from 'sonner';

const useWebSocket = (gameId, telegramId, onGameUpdate) => {
  const ws = useRef(null);
  const [isConnected, setIsConnected] = useState(false);
  const [reconnectAttempt, setReconnectAttempt] = useState(0);
  const reconnectTimeoutRef = useRef(null);

  const connect = useCallback(() => {
    if (!gameId || !telegramId) return;

    // Get WebSocket URL (convert https to wss)
    const backendUrl = process.env.REACT_APP_BACKEND_URL;
    const wsUrl = backendUrl.replace('https://', 'wss://').replace('http://', 'ws://');
    const wsEndpoint = `${wsUrl}/ws/${gameId}/${telegramId}`;

    try {
      ws.current = new WebSocket(wsEndpoint);

      ws.current.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        setReconnectAttempt(0);
        toast.success('Connected to game');
      };

      ws.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          
          if (message.type === 'game_state') {
            // Initial game state
            onGameUpdate(message.data);
          } else if (message.type === 'game_update') {
            // Real-time update
            onGameUpdate(message.data.game_state);
            
            // Show action toast
            if (message.data.action === 'attack') {
              toast.info('Card played!');
            } else if (message.data.action === 'defend') {
              toast.success('Defense successful!');
            } else if (message.data.action === 'cards_taken') {
              toast.info('Cards taken');
            } else if (message.data.action === 'round_ended') {
              toast.success('Round complete!');
            }
          } else if (message.type === 'pong') {
            // Heartbeat response
            console.log('Pong received');
          }
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      ws.current.onerror = (error) => {
        console.error('WebSocket error:', error);
        setIsConnected(false);
      };

      ws.current.onclose = () => {
        console.log('WebSocket disconnected');
        setIsConnected(false);
        
        // Attempt reconnection with exponential backoff
        const delay = Math.min(1000 * Math.pow(2, reconnectAttempt), 30000);
        console.log(`Reconnecting in ${delay}ms (attempt ${reconnectAttempt + 1})`);
        
        reconnectTimeoutRef.current = setTimeout(() => {
          setReconnectAttempt(prev => prev + 1);
          connect();
        }, delay);
      };
    } catch (error) {
      console.error('Failed to create WebSocket:', error);
    }
  }, [gameId, telegramId, onGameUpdate, reconnectAttempt]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (ws.current) {
      ws.current.close();
      ws.current = null;
    }
    setIsConnected(false);
  }, []);

  const sendPing = useCallback(() => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type: 'ping' }));
    }
  }, []);

  useEffect(() => {
    connect();

    // Heartbeat ping every 30 seconds
    const pingInterval = setInterval(sendPing, 30000);

    return () => {
      clearInterval(pingInterval);
      disconnect();
    };
  }, [connect, disconnect, sendPing]);

  return { isConnected, disconnect };
};

export default useWebSocket;
