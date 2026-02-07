import React, { useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppContext } from '../App';
import axios from 'axios';
import { motion } from 'framer-motion';
import { ArrowLeft, TrendingUp, TrendingDown, Lock, Award, Minus } from 'lucide-react';
import { toast } from 'sonner';
import { formatDistanceToNow } from 'date-fns';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function TransactionHistory() {
  const navigate = useNavigate();
  const { user } = useContext(AppContext);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchTransactions();
  }, [user]);

  const fetchTransactions = async () => {
    try {
      const response = await axios.get(`${API}/balance/history/${user.telegram_id}`);
      setTransactions(response.data.transactions || []);
    } catch (error) {
      console.error('Failed to fetch transactions:', error);
      toast.error('Failed to load transaction history');
    } finally {
      setLoading(false);
    }
  };

  const getTransactionIcon = (type) => {
    switch (type) {
      case 'deposit':
        return <TrendingUp size={20} className="text-green-400" />;
      case 'withdraw':
        return <TrendingDown size={20} className="text-red-400" />;
      case 'stake_in':
        return <Lock size={20} className="text-yellow-400" />;
      case 'win_prize':
        return <Award size={20} className="text-green-400" />;
      case 'commission':
        return <Minus size={20} className="text-gray-400" />;
      default:
        return <TrendingUp size={20} className="text-blue-400" />;
    }
  };

  const getTransactionColor = (type) => {
    if (['deposit', 'win_prize', 'stake_out'].includes(type)) return 'text-green-400';
    if (['withdraw', 'stake_in', 'commission'].includes(type)) return 'text-red-400';
    return 'text-gray-400';
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--background)]">
        <div className="text-center">
          <div className="text-6xl mb-4 animate-pulse">💰</div>
          <p className="text-[var(--text-secondary)]">Loading transactions...</p>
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
          <div className="text-5xl mb-3">💰</div>
          <h1 className="text-4xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
            Transaction History
          </h1>
          <p className="text-[var(--text-secondary)]">USDT Balance Activity</p>
        </motion.div>
      </div>

      {/* Transactions List */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="max-w-2xl mx-auto space-y-3">
        
        {transactions.length === 0 ? (
          <div className="text-center py-12 text-[var(--text-secondary)]">
            <p>No transactions yet</p>
            <button
              onClick={() => navigate('/')}
              className="game-button mt-4"
            >
              Start Playing
            </button>
          </div>
        ) : (
          transactions.map((tx, idx) => (
            <motion.div
              key={tx.transaction_id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.05 }}
              className="bg-[var(--surface)] p-4 rounded-xl border border-[var(--border)]">
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-full bg-[var(--primary)] flex items-center justify-center flex-shrink-0">
                    {getTransactionIcon(tx.type)}
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-semibold text-[var(--text-primary)] capitalize">
                      {tx.type.replace('_', ' ')}
                    </p>
                    <p className="text-xs text-[var(--text-secondary)] mt-1">
                      {tx.description}
                    </p>
                    <p className="text-xs text-[var(--text-secondary)] mt-1">
                      {tx.created_at && formatDistanceToNow(new Date(tx.created_at), { addSuffix: true })}
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <p className={`text-lg font-bold ${getTransactionColor(tx.type)}`}>
                    {['deposit', 'win_prize'].includes(tx.type) ? '+' : '-'}
                    {tx.amount.toFixed(2)} USDT
                  </p>
                  <p className="text-xs text-[var(--text-secondary)] mt-1">
                    Balance: {tx.balance_after?.toFixed(2) || 0} USDT
                  </p>
                </div>
              </div>
            </motion.div>
          ))
        )}
      </motion.div>
    </div>
  );
}

export default TransactionHistory;
