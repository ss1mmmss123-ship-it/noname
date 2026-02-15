import React, { useState, useContext } from 'react';
import { AppContext } from '../App';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Plus, Minus } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function RealDepositModal({ isOpen, onClose }) {
  const { user } = useContext(AppContext);
  const [amount, setAmount] = useState('');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const submitBalanceAction = async (endpoint) => {
    const numericAmount = Number(amount);

    if (!numericAmount || numericAmount <= 0) {
      toast.error('Enter a valid amount');
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post(`${API}${endpoint}`, {
        telegram_id: user.telegram_id,
        amount: numericAmount,
      });

      toast.success(response.data.message || 'Balance updated');
      setAmount('');
      onClose(true);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Operation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="absolute inset-0 bg-black/70 backdrop-blur-sm"
          onClick={() => onClose(false)}
        />

        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.9 }}
          className="relative bg-[var(--surface)] border-2 border-[var(--border)] rounded-2xl p-6 max-w-md w-full shadow-2xl"
          data-testid="balance-modal"
        >
          <button
            onClick={() => onClose(false)}
            className="absolute top-4 right-4 text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
          >
            <X size={24} />
          </button>

          <div className="mb-6">
            <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
              Balance Management
            </h2>
            <p className="text-sm text-[var(--text-secondary)]">
              Add or remove funds from your game balance.
            </p>
          </div>

          <div className="mb-4">
            <label className="text-xs text-[var(--text-secondary)] uppercase tracking-widest mb-2 block">
              Amount
            </label>
            <input
              type="number"
              min="0"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="e.g. 10"
              className="w-full bg-[var(--primary)] border border-[var(--border)] rounded-lg px-3 py-3 text-[var(--text-primary)]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <button
              onClick={() => submitBalanceAction('/balance/deposit')}
              disabled={loading}
              className="py-3 px-4 bg-green-600 hover:bg-green-500 disabled:opacity-60 text-white rounded-lg text-sm font-semibold transition-all flex items-center justify-center gap-2"
            >
              <Plus size={16} /> Deposit
            </button>
            <button
              onClick={() => submitBalanceAction('/balance/withdraw')}
              disabled={loading}
              className="py-3 px-4 bg-red-600 hover:bg-red-500 disabled:opacity-60 text-white rounded-lg text-sm font-semibold transition-all flex items-center justify-center gap-2"
            >
              <Minus size={16} /> Withdraw
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}

export default RealDepositModal;
