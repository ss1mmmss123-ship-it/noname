import React, { useState, useContext } from 'react';
import { AppContext } from '../App';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { motion } from 'framer-motion';
import { X, Target, AlertCircle } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = ` USDT{BACKEND_URL}/api`;

function StakeSelectionModal({ isOpen, onClose, userBalance }) {
  const { user } = useContext(AppContext);
  const navigate = useNavigate();
  const [selectedStake, setSelectedStake] = useState('');
  const [isJoining, setIsJoining] = useState(false);

  const commonStakes = [5, 10, 25, 50];

  const handleStakeSelect = (amount) => {
    setSelectedStake(amount.toString());
  };

  const handleJoinStakedMatch = async () => {
    const stakeAmount = parseFloat(selectedStake);

    if (isNaN(stakeAmount) || stakeAmount < 1) {
      toast.error('Minimum stake is 1 USDT.00');
      return;
    }

    if (stakeAmount > userBalance) {
      toast.error('Insufficient balance');
      return;
    }

    setIsJoining(true);

    try {
      const response = await axios.post(` USDT{API}/matchmaking/staked/join`, {
        telegram_id: user.telegram_id,
        stake_amount: stakeAmount
      });

      if (response.data.status === 'matched') {
        toast.success(`Match found! Stake:  USDT USDT{stakeAmount.toFixed(2)}`);
        navigate(`/game/ USDT{response.data.game_id}`);
      } else if (response.data.status === 'waiting') {
        toast.info('Searching for opponent...');
        navigate('/matchmaking-staked', { state: { stakeAmount } });
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to join matchmaking');
      setIsJoining(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 bg-black/70 backdrop-blur-sm"
        onClick={() => !isJoining && onClose()}
      />

      {/* Modal */}
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.9 }}
        className="relative bg-[var(--surface)] border-2 border-[var(--secondary)]/30 rounded-2xl p-6 max-w-md w-full shadow-2xl"
        data-testid="stake-selection-modal"
      >
        {/* Close Button */}
        {!isJoining && (
          <button
            onClick={onClose}
            className="absolute top-4 right-4 text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
            data-testid="close-stake-modal"
          >
            <X size={24} />
          </button>
        )}

        {/* Header */}
        <div className="flex items-center gap-3 mb-6">
          <div className="w-12 h-12 rounded-full bg-[var(--secondary)]/20 flex items-center justify-center">
            <Target size={24} className="text-[var(--secondary)]" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display']">
              Select Stake
            </h2>
            <p className="text-sm text-[var(--text-secondary)]">
              Choose your stake amount
            </p>
          </div>
        </div>

        {/* Balance Info */}
        <div className="bg-[var(--primary)] border border-[var(--border)] rounded-lg p-4 mb-4">
          <div className="flex justify-between items-center">
            <span className="text-sm text-[var(--text-secondary)] uppercase tracking-widest">
              Your Balance
            </span>
            <span className="text-xl font-bold text-[var(--secondary)]">
               USDT{userBalance.toFixed(2)}
            </span>
          </div>
        </div>

        {/* Common Stakes */}
        <div className="mb-4">
          <label className="text-sm text-[var(--text-secondary)] uppercase tracking-widest mb-2 block">
            Common Stakes
          </label>
          <div className="grid grid-cols-2 gap-3">
            {commonStakes.map((stake) => (
              <button
                key={stake}
                onClick={() => handleStakeSelect(stake)}
                disabled={stake > userBalance}
                className={`py-3 px-4 rounded-lg font-bold transition-all  USDT{
                  selectedStake === stake.toString()
                    ? 'bg-[var(--secondary)] text-white scale-105'
                    : 'bg-[var(--primary)] text-[var(--text-primary)] hover:bg-[var(--primary-hover)]'
                } disabled:opacity-30 disabled:cursor-not-allowed`}
                data-testid={`stake- USDT{stake}`}
              >
                 USDT{stake}.00
              </button>
            ))}
          </div>
        </div>

        {/* Custom Stake */}
        <div className="mb-6">
          <label className="text-sm text-[var(--text-secondary)] uppercase tracking-widest mb-2 block">
            Custom Stake
          </label>
          <div className="relative">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)] font-semibold">
               USDT
            </span>
            <input
              type="number"
              value={selectedStake}
              onChange={(e) => setSelectedStake(e.target.value)}
              placeholder="Enter amount"
              step="0.01"
              min="1"
              max={userBalance}
              className="w-full pl-8 pr-4 py-3 bg-[var(--primary)] border border-[var(--border)] rounded-lg text-[var(--text-primary)] text-lg font-semibold focus:outline-none focus:ring-2 focus:ring-[var(--secondary)]"
              data-testid="custom-stake-input"
            />
          </div>
          <p className="text-xs text-[var(--text-secondary)] mt-1">
            Min: 1 USDT.00 • Max:  USDT{userBalance.toFixed(2)}
          </p>
        </div>

        {/* Warning */}
        <div className="bg-[var(--accent)]/10 border border-[var(--accent)]/30 rounded-lg p-3 mb-4 flex gap-2">
          <AlertCircle size={18} className="text-[var(--accent)] flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-xs text-[var(--text-primary)] font-semibold mb-1">
              Stake will be locked during match
            </p>
            <p className="text-xs text-[var(--text-secondary)]">
              Winner receives 190% (own stake + 90% of opponent's). 10% commission applies.
            </p>
          </div>
        </div>

        {/* Join Button */}
        <button
          onClick={handleJoinStakedMatch}
          disabled={isJoining || !selectedStake || parseFloat(selectedStake) < 1 || parseFloat(selectedStake) > userBalance}
          className="game-button w-full disabled:opacity-50 disabled:cursor-not-allowed"
          data-testid="join-staked-button"
        >
          {isJoining ? 'Joining...' : 'Find Match'}
        </button>

        {/* Free Play Option */}
        <button
          onClick={() => {
            onClose();
            navigate('/matchmaking');
          }}
          disabled={isJoining}
          className="w-full mt-3 py-3 px-6 bg-[var(--primary)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all"
          data-testid="free-play-button"
        >
          Play Free Match Instead
        </button>
      </motion.div>
    </div>
  );
}

export default StakeSelectionModal;
