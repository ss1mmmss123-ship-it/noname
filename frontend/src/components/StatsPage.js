import React, { useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppContext } from '../App';
import axios from 'axios';
import { motion } from 'framer-motion';
import { Trophy, Target, Award, TrendingUp, ArrowLeft } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function StatsPage() {
  const navigate = useNavigate();
  const { user } = useContext(AppContext);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/stats/${user.telegram_id}`);
      setStats(response.data);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
      toast.error('Failed to load statistics');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--background)]">
        <div className="text-center">
          <div className="text-6xl mb-4 animate-pulse">🏆</div>
          <p className="text-[var(--text-secondary)]">Loading statistics...</p>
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
            Statistics
          </h1>
          <p className="text-[var(--text-secondary)]">{stats?.username || user.username}</p>
        </motion.div>
      </div>

      {/* Stats Grid */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="max-w-2xl mx-auto space-y-4">
        
        {/* Games Played */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-full bg-[var(--primary)] flex items-center justify-center">
              <Target size={24} className="text-[var(--secondary)]" />
            </div>
            <div className="flex-1">
              <p className="text-sm text-[var(--text-secondary)] uppercase tracking-widest">Games Played</p>
              <p className="text-3xl font-bold text-[var(--text-primary)]">{stats?.games_played || 0}</p>
            </div>
          </div>
        </div>

        {/* Games Won */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-full bg-[var(--primary)] flex items-center justify-center">
              <Award size={24} className="text-[var(--secondary)]" />
            </div>
            <div className="flex-1">
              <p className="text-sm text-[var(--text-secondary)] uppercase tracking-widest">Games Won</p>
              <p className="text-3xl font-bold text-[var(--secondary)]">{stats?.games_won || 0}</p>
            </div>
          </div>
        </div>

        {/* Games Lost */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-full bg-[var(--primary)] flex items-center justify-center">
              <Trophy size={24} className="text-[var(--accent)] opacity-60" />
            </div>
            <div className="flex-1">
              <p className="text-sm text-[var(--text-secondary)] uppercase tracking-widest">Games Lost</p>
              <p className="text-3xl font-bold text-[var(--text-primary)]">{stats?.games_lost || 0}</p>
            </div>
          </div>
        </div>

        {/* Win Rate */}
        <div className="bg-gradient-to-br from-[var(--secondary)]/20 to-[var(--primary)] p-6 rounded-2xl border-2 border-[var(--secondary)]/30">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-full bg-[var(--secondary)] flex items-center justify-center">
              <TrendingUp size={24} className="text-white" />
            </div>
            <div className="flex-1">
              <p className="text-sm text-[var(--text-secondary)] uppercase tracking-widest">Win Rate</p>
              <p className="text-4xl font-bold text-[var(--secondary)]">{stats?.win_rate || 0}%</p>
            </div>
          </div>
        </div>

        {/* Message */}
        {stats?.games_played === 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.5 }}
            className="text-center py-8">
            <p className="text-[var(--text-secondary)] mb-4">
              You haven't played any games yet!
            </p>
            <button
              onClick={() => navigate('/matchmaking')}
              className="game-button"
            >
              Play Your First Game
            </button>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
}

export default StatsPage;
