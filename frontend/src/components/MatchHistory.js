import React, { useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppContext } from '../App';
import axios from 'axios';
import { motion } from 'framer-motion';
import { ArrowLeft, Trophy, Target, Calendar } from 'lucide-react';
import { toast } from 'sonner';
import { formatDistanceToNow } from 'date-fns';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function MatchHistory() {
  const navigate = useNavigate();
  const { user } = useContext(AppContext);
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchMatches();
  }, [user]);

  const fetchMatches = async () => {
    try {
      const response = await axios.get(`${API}/matches/history/${user.telegram_id}`);
      setMatches(response.data.matches || []);
    } catch (error) {
      console.error('Failed to fetch matches:', error);
      toast.error('Failed to load match history');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--background)]">
        <div className="text-center">
          <div className="text-6xl mb-4 animate-pulse">🏆</div>
          <p className="text-[var(--text-secondary)]">Loading matches...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen p-4 pb-8 felt-texture"
         style={{
           background: 'radial-gradient(circle at center, #065F46 0%, #022C22 100%)'
         }}>
      
      {/* Header */}
      <div className="mb-6">
        <button
          data-testid="back-button"
          onClick={() => navigate('/')}
          className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors mb-4"
        >
          <ArrowLeft size={20} />
          <span>Back</span>
        </button>
        
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center">
          <Trophy size={48} className="mx-auto mb-3 text-[var(--secondary)]" />
          <h1 className="text-4xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
            Match History
          </h1>
          <p className="text-[var(--text-secondary)]">Staked Matches Played</p>
        </motion.div>
      </div>

      {/* Matches List */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="max-w-2xl mx-auto space-y-3">
        
        {matches.length === 0 ? (
          <div className="text-center py-12 text-[var(--text-secondary)]">
            <p className="mb-2">No staked matches played yet</p>
            <p className="text-sm">Play for stakes to see your match history!</p>
            <button
              onClick={() => navigate('/')}
              className="game-button mt-4"
            >
              Play for Stakes
            </button>
          </div>
        ) : (
          matches.map((match, idx) => {
            const iWon = match.winner_id === user.telegram_id;
            const opponentId = match.player1_id === user.telegram_id ? match.player2_id : match.player1_id;
            
            return (
              <motion.div
                key={match.match_id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: idx * 0.05 }}
                className={`bg-[var(--surface)] p-4 rounded-xl border-2 ${
                  iWon ? 'border-green-500/30' : 'border-red-500/30'
                }`}>
                
                {/* Match Header */}
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {iWon ? (
                      <div className="w-8 h-8 rounded-full bg-green-500/20 flex items-center justify-center">
                        <Trophy size={16} className="text-green-400" />
                      </div>
                    ) : (
                      <div className="w-8 h-8 rounded-full bg-red-500/20 flex items-center justify-center">
                        <Target size={16} className="text-red-400" />
                      </div>
                    )}
                    <span className={`font-bold text-sm ${
                      iWon ? 'text-green-400' : 'text-red-400'
                    }`}>
                      {iWon ? 'WON' : 'LOST'}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-[var(--text-secondary)]">
                    <Calendar size={14} />
                    <span>
                      {match.completed_at && formatDistanceToNow(new Date(match.completed_at), { addSuffix: true })}
                    </span>
                  </div>
                </div>

                {/* Match Details */}
                <div className="space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-[var(--text-secondary)]">Stake</span>
                    <span className="text-sm font-semibold text-[var(--text-primary)]">
                      {match.stake_amount.toFixed(2)} USDT
                    </span>
                  </div>
                  
                  {iWon && (
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-[var(--text-secondary)]">Payout</span>
                      <span className="text-lg font-bold text-green-400">
                        +{match.winner_payout.toFixed(2)} USDT
                      </span>
                    </div>
                  )}
                  
                  {!iWon && match.commission > 0 && (
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-[var(--text-secondary)]">Commission (10%)</span>
                      <span className="text-sm text-red-400">
                        -{match.commission.toFixed(2)} USDT
                      </span>
                    </div>
                  )}
                </div>

                {/* Game ID */}
                <div className="mt-3 pt-3 border-t border-[var(--border)]">
                  <p className="text-xs text-[var(--text-secondary)]">
                    Match ID: {match.match_id.slice(0, 8)}...
                  </p>
                </div>
              </motion.div>
            );
          })
        )}
      </motion.div>
    </div>
  );
}

export default MatchHistory;
