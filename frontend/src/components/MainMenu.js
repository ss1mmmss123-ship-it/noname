import React, { useContext, useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppContext } from '../App';
import { Crown, BookOpen, Trophy, Target, History, Receipt } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import StakeSelectionModal from './StakeSelectionModal';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function MainMenu() {
  const navigate = useNavigate();
  const { user } = useContext(AppContext);
  const [showStakeModal, setShowStakeModal] = useState(false);
  const [userBalance, setUserBalance] = useState(0);

  useEffect(() => {
    if (user) {
      fetchBalance();
    }
  }, [user]);

  const fetchBalance = async () => {
    try {
      const response = await axios.get(`${API}/balance/${user.telegram_id}`);
      setUserBalance(response.data.balance);
    } catch (error) {
      console.error('Failed to fetch balance:', error);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 felt-texture" 
         style={{
           background: 'radial-gradient(circle at center, #065F46 0%, #022C22 100%)'
         }}>
      
      {/* Title */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="text-center mb-12">
        <div className="text-7xl mb-4">🃏</div>
        <h1 className="text-6xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
          Durak
        </h1>
        <p className="text-[var(--text-secondary)] text-sm uppercase tracking-widest">
          The Classic Card Game
        </p>
      </motion.div>

      {/* Welcome Message */}
      <motion.div 
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3, duration: 0.5 }}
        className="mb-8 text-center">
        <p className="text-[var(--text-secondary)]">
          Welcome, <span className="text-[var(--secondary)] font-semibold">{user?.first_name}</span>
        </p>
      </motion.div>

      {/* Main Buttons */}
      <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5, duration: 0.5 }}
        className="space-y-4 w-full max-w-xs">
        
        <button
          data-testid="play-free-button"
          onClick={() => navigate('/matchmaking')}
          className="game-button w-full py-4 text-base flex items-center justify-center gap-3"
        >
          <Crown size={20} />
          <span>Play Free Game</span>
        </button>

        <button
          data-testid="play-staked-button"
          onClick={() => setShowStakeModal(true)}
          className="w-full py-4 px-6 bg-gradient-to-r from-[var(--secondary)] to-[var(--secondary-hover)] text-white rounded-full font-bold transition-all flex items-center justify-center gap-3 shadow-lg border border-[var(--secondary)]/30 hover:scale-105 active:scale-95"
        >
          <Target size={20} />
          <span>Play for Stakes</span>
        </button>

        <button
          data-testid="stats-button"
          onClick={() => navigate('/stats')}
          className="w-full py-4 px-6 bg-[var(--surface)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all flex items-center justify-center gap-3 border border-[var(--border)]"
        >
          <Trophy size={20} />
          <span>Statistics</span>
        </button>

        <button
          data-testid="rules-button"
          onClick={() => navigate('/rules')}
          className="w-full py-4 px-6 bg-[var(--surface)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all flex items-center justify-center gap-3 border border-[var(--border)]"
        >
          <BookOpen size={20} />
          <span>How to Play</span>
        </button>

        <div className="grid grid-cols-2 gap-3">
          <button
            data-testid="transactions-button"
            onClick={() => navigate('/transactions')}
            className="py-3 px-4 bg-[var(--surface)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all flex items-center justify-center gap-2 border border-[var(--border)] text-sm"
          >
            <Receipt size={18} />
            <span>Transactions</span>
          </button>

          <button
            data-testid="matches-button"
            onClick={() => navigate('/matches')}
            className="py-3 px-4 bg-[var(--surface)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all flex items-center justify-center gap-2 border border-[var(--border)] text-sm"
          >
            <History size={18} />
            <span>Matches</span>
          </button>
        </div>
      </motion.div>

      {/* Footer */}
      <motion.div 
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.8, duration: 0.5 }}
        className="mt-12 text-center text-[var(--text-secondary)] text-xs">
        <p>Telegram Mini App • v1.0</p>
      </motion.div>

      {/* Stake Selection Modal */}
      {showStakeModal && (
        <StakeSelectionModal
          isOpen={showStakeModal}
          onClose={() => setShowStakeModal(false)}
          userBalance={userBalance}
        />
      )}
    </div>
  );
}

export default MainMenu;
