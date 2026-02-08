import React, { useContext, useEffect, useState } from 'react';
import { AppContext } from '../App';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { Coins, Plus, Minus } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function BalanceDisplay({ onDepositClick }) {
  const { user } = useContext(AppContext);
  const [balance, setBalance] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [balanceChange, setBalanceChange] = useState(null);

  useEffect(() => {
    fetchBalance();
    // Poll balance every 5 seconds
    const interval = setInterval(fetchBalance, 5000);
    return () => clearInterval(interval);
  }, [user]);

  const fetchBalance = async () => {
    try {
      const response = await axios.get(`${API}/balance/${user.telegram_id}`);
      const newBalance = response.data.balance;
      
      // Detect balance change
      if (!isLoading && newBalance !== balance) {
        const diff = newBalance - balance;
        setBalanceChange(diff);
        setTimeout(() => setBalanceChange(null), 2000);
      }
      
      setBalance(newBalance);
      setIsLoading(false);
    } catch (error) {
      console.error('Failed to fetch balance:', error);
      // Try syncing from blockchain
      try {
        const syncResponse = await axios.get(`${API}/balance/sync-from-blockchain/${user.telegram_id}`);
        setBalance(syncResponse.data.balance);
      } catch (syncError) {
        console.error('Failed to sync from blockchain:', syncError);
      }
      setIsLoading(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      className="fixed top-4 right-4 z-50"
    >
      <motion.div
        animate={{
          scale: balanceChange !== null ? [1, 1.1, 1] : 1
        }}
        transition={{ duration: 0.3 }}
        className="bg-[var(--surface)] border-2 border-[var(--secondary)]/30 rounded-full px-4 py-2 flex items-center gap-2 shadow-lg cursor-pointer hover:bg-[var(--primary-hover)] transition-all"
        onClick={onDepositClick}
        data-testid="balance-display"
      >
        <Coins size={20} className="text-[var(--secondary)]" />
        <div className="flex flex-col">
          <span className="text-xs text-[var(--text-secondary)] uppercase tracking-widest">Balance</span>
          <span className="text-lg font-bold text-[var(--secondary)]">
            {isLoading ? '...' : `${balance.toFixed(2)} USDT`}
          </span>
        </div>
        
        <AnimatePresence>
          {balanceChange !== null && (
            <motion.div
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 10 }}
              className={`text-sm font-bold ${
                balanceChange > 0 ? 'text-green-400' : 'text-red-400'
              }`}
            >
              {balanceChange > 0 ? '+' : ''}{balanceChange.toFixed(2)} USDT
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </motion.div>
  );
}

export default BalanceDisplay;
