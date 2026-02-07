import React, { useState, useContext } from 'react';
import { AppContext } from '../App';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { X, DollarSign, TrendingUp, TrendingDown } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = ` USDT{BACKEND_URL}/api`;

function DepositWithdrawModal({ isOpen, onClose, mode = 'deposit' }) {
  const { user } = useContext(AppContext);
  const [amount, setAmount] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);

  const quickAmounts = [10, 25, 50, 100];

  const handleQuickAmount = (value) => {
    setAmount(value.toString());
  };

  const handleSubmit = async () => {
    const numAmount = parseFloat(amount);
    
    if (isNaN(numAmount) || numAmount <= 0) {
      toast.error('Please enter a valid amount');
      return;
    }

    if (mode === 'deposit' && numAmount < 1) {
      toast.error('Minimum deposit is 1 USDT.00');
      return;
    }

    setIsProcessing(true);

    try {
      const endpoint = mode === 'deposit' ? '/balance/deposit' : '/balance/withdraw';
      const response = await axios.post(` USDT{API} USDT{endpoint}`, {
        telegram_id: user.telegram_id,
        amount: numAmount
      });

      if (response.data.success) {
        toast.success(
          mode === 'deposit' 
            ? `Deposited  USDT USDT{numAmount.toFixed(2)}` 
            : `Withdrew  USDT USDT{numAmount.toFixed(2)}`
        );
        setAmount('');
        onClose(true); // Pass true to indicate success
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Transaction failed');
    } finally {
      setIsProcessing(false);
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="absolute inset-0 bg-black/70 backdrop-blur-sm"
          onClick={() => onClose(false)}
        />

        {/* Modal */}
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.9 }}
          className="relative bg-[var(--surface)] border-2 border-[var(--border)] rounded-2xl p-6 max-w-md w-full shadow-2xl"
          data-testid={` USDT{mode}-modal`}
        >
          {/* Close Button */}
          <button
            onClick={() => onClose(false)}
            className="absolute top-4 right-4 text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
            data-testid="close-modal-button"
          >
            <X size={24} />
          </button>

          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            {mode === 'deposit' ? (
              <div className="w-12 h-12 rounded-full bg-green-500/20 flex items-center justify-center">
                <TrendingUp size={24} className="text-green-400" />
              </div>
            ) : (
              <div className="w-12 h-12 rounded-full bg-red-500/20 flex items-center justify-center">
                <TrendingDown size={24} className="text-red-400" />
              </div>
            )}
            <div>
              <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display']">
                {mode === 'deposit' ? 'Deposit Funds' : 'Withdraw Funds'}
              </h2>
              <p className="text-sm text-[var(--text-secondary)]">
                {mode === 'deposit' ? 'Add money to your balance' : 'Withdraw to your account'}
              </p>
            </div>
          </div>

          {/* Quick Amount Buttons */}
          <div className="mb-4">
            <label className="text-sm text-[var(--text-secondary)] uppercase tracking-widest mb-2 block">
              Quick Amounts
            </label>
            <div className="grid grid-cols-4 gap-2">
              {quickAmounts.map((value) => (
                <button
                  key={value}
                  onClick={() => handleQuickAmount(value)}
                  className="py-2 px-3 bg-[var(--primary)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-lg font-semibold transition-all text-sm"
                  data-testid={`quick-amount- USDT{value}`}
                >
                   USDT{value}
                </button>
              ))}
            </div>
          </div>

          {/* Custom Amount Input */}
          <div className="mb-6">
            <label className="text-sm text-[var(--text-secondary)] uppercase tracking-widest mb-2 block">
              Amount
            </label>
            <div className="relative">
              <DollarSign
                size={20}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)]"
              />
              <input
                type="number"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="0.00"
                step="0.01"
                min="0"
                className="w-full pl-10 pr-4 py-3 bg-[var(--primary)] border border-[var(--border)] rounded-lg text-[var(--text-primary)] text-lg font-semibold focus:outline-none focus:ring-2 focus:ring-[var(--secondary)]"
                data-testid="amount-input"
              />
            </div>
            {mode === 'deposit' && (
              <p className="text-xs text-[var(--text-secondary)] mt-1">Minimum: 1 USDT.00</p>
            )}
          </div>

          {/* Submit Button */}
          <button
            onClick={handleSubmit}
            disabled={isProcessing || !amount || parseFloat(amount) <= 0}
            className="game-button w-full disabled:opacity-50 disabled:cursor-not-allowed"
            data-testid="submit-button"
          >
            {isProcessing
              ? 'Processing...'
              : mode === 'deposit'
              ? 'Deposit Now'
              : 'Withdraw Now'}
          </button>

          {/* Info */}
          <p className="text-xs text-[var(--text-secondary)] text-center mt-4">
            {mode === 'deposit'
              ? 'Funds will be added instantly'
              : 'Withdrawals are processed immediately'}
          </p>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}

export default DepositWithdrawModal;
