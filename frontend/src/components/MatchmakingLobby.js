import React, { useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppContext } from '../App';
import axios from 'axios';
import { motion } from 'framer-motion';
import { Loader2, X } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function MatchmakingLobby() {
  const navigate = useNavigate();
  const { user } = useContext(AppContext);
  const [status, setStatus] = useState('joining');
  const [matchCheckInterval, setMatchCheckInterval] = useState(null);

  useEffect(() => {
    joinMatchmaking();

    return () => {
      if (matchCheckInterval) {
        clearInterval(matchCheckInterval);
      }
    };
  }, []);

  const joinMatchmaking = async () => {
    try {
      const response = await axios.post(`${API}/matchmaking/join`, {
        telegram_id: user.telegram_id
      });

      if (response.data.status === 'matched') {
        toast.success('Match found!');
        navigate(`/game/${response.data.game_id}`);
      } else if (response.data.status === 'waiting') {
        setStatus('waiting');
        startMatchChecking();
      }
    } catch (error) {
      console.error('Matchmaking error:', error);
      toast.error('Failed to join matchmaking');
      navigate('/');
    }
  };

  const startMatchChecking = () => {
    const interval = setInterval(async () => {
      try {
        const response = await axios.get(
          `${API}/matchmaking/status/${user.telegram_id}`
        );

        if (response.data.status === 'matched') {
          clearInterval(interval);
          toast.success('Match found!');
          navigate(`/game/${response.data.game_id}`);
        }
      } catch (error) {
        console.error('Status check error:', error);
      }
    }, 2000); // Check every 2 seconds

    setMatchCheckInterval(interval);
  };

  const cancelMatchmaking = async () => {
    try {
      await axios.post(`${API}/matchmaking/leave`, {
        telegram_id: user.telegram_id
      });
      if (matchCheckInterval) {
        clearInterval(matchCheckInterval);
      }
      navigate('/');
    } catch (error) {
      console.error('Cancel error:', error);
      navigate('/');
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 felt-texture"
         style={{
           background: 'radial-gradient(circle at center, #065F46 0%, #022C22 100%)'
         }}>
      
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        className="text-center">
        
        {/* Animated Cards */}
        <motion.div
          animate={{
            rotate: [0, 5, -5, 0],
          }}
          transition={{
            duration: 2,
            repeat: Infinity,
            ease: "easeInOut"
          }}
          className="text-7xl mb-6">
          🃏
        </motion.div>

        <h2 className="text-3xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-4">
          Finding Opponent
        </h2>

        <div className="flex items-center justify-center gap-2 mb-8">
          <Loader2 className="animate-spin text-[var(--secondary)]" size={24} />
          <p className="text-[var(--text-secondary)]">
            {status === 'joining' ? 'Joining matchmaking...' : 'Waiting for opponent...'}
          </p>
        </div>

        {/* Animated Dots */}
        <div className="flex gap-2 justify-center mb-8">
          {[0, 1, 2].map((i) => (
            <motion.div
              key={i}
              animate={{
                scale: [1, 1.5, 1],
                opacity: [0.5, 1, 0.5]
              }}
              transition={{
                duration: 1.5,
                repeat: Infinity,
                delay: i * 0.2
              }}
              className="w-3 h-3 rounded-full bg-[var(--secondary)]"
            />
          ))}
        </div>

        <button
          data-testid="cancel-matchmaking-button"
          onClick={cancelMatchmaking}
          className="mt-6 px-6 py-3 bg-[var(--accent)] hover:bg-[var(--accent-hover)] text-[var(--accent-foreground)] rounded-full font-semibold transition-all flex items-center gap-2 mx-auto"
        >
          <X size={18} />
          <span>Cancel</span>
        </button>
      </motion.div>
    </div>
  );
}

export default MatchmakingLobby;
