import React, { useState, useContext, useEffect } from 'react';
import { AppContext } from '../App';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Copy, ExternalLink, AlertCircle, CheckCircle } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function RealDepositModal({ isOpen, onClose }) {
  const { user } = useContext(AppContext);
  const [walletAddress, setWalletAddress] = useState('');
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (isOpen && user) {
      fetchWalletAddress();
    }
  }, [isOpen, user]);

  const fetchWalletAddress = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/wallet/address/${user.telegram_id}`);
      setWalletAddress(response.data.address);
    } catch (error) {
      console.error('Failed to fetch wallet:', error);
      toast.error('Failed to get deposit address');
    } finally {
      setLoading(false);
    }
  };

  const copyAddress = () => {
    navigator.clipboard.writeText(walletAddress);
    setCopied(true);
    toast.success('Address copied!');
    setTimeout(() => setCopied(false), 2000);
  };

  const openBscScan = () => {
    window.open(`https://bscscan.com/address/${walletAddress}`, '_blank');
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
          data-testid="real-deposit-modal"
        >
          {/* Close Button */}
          <button
            onClick={() => onClose(false)}
            className="absolute top-4 right-4 text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
          >
            <X size={24} />
          </button>

          {/* Header */}
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
              Deposit REAL USDT
            </h2>
            <p className="text-sm text-[var(--text-secondary)]">
              Send USDT (BEP20) to your deposit address
            </p>
          </div>

          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin text-4xl mb-2">⏳</div>
              <p className="text-[var(--text-secondary)]">Generating wallet...</p>
            </div>
          ) : (
            <>
              {/* Network Info */}
              <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-3 mb-4 flex gap-2">
                <AlertCircle size={20} className="text-yellow-500 flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-bold text-yellow-500 mb-1">IMPORTANT</p>
                  <p className="text-xs text-[var(--text-secondary)]">
                    Only send USDT on <span className="text-yellow-500 font-semibold">Binance Smart Chain (BEP20)</span>. 
                    Wrong network = lost funds!
                  </p>
                </div>
              </div>

              {/* Wallet Address */}
              <div className="mb-4">
                <label className="text-xs text-[var(--text-secondary)] uppercase tracking-widest mb-2 block">
                  Your Deposit Address (BSC)
                </label>
                <div className="bg-[var(--primary)] border border-[var(--border)] rounded-lg p-3">
                  <p className="text-xs font-mono text-[var(--text-primary)] break-all mb-3">
                    {walletAddress}
                  </p>
                  <div className="flex gap-2">
                    <button
                      onClick={copyAddress}
                      className="flex-1 py-2 px-3 bg-[var(--secondary)] hover:bg-[var(--secondary-hover)] text-white rounded-lg text-sm font-semibold transition-all flex items-center justify-center gap-2"
                    >
                      {copied ? <CheckCircle size={16} /> : <Copy size={16} />}
                      {copied ? 'Copied!' : 'Copy Address'}
                    </button>
                    <button
                      onClick={openBscScan}
                      className="py-2 px-3 bg-[var(--primary-hover)] hover:bg-[var(--border)] text-[var(--text-primary)] rounded-lg text-sm font-semibold transition-all flex items-center justify-center gap-2"
                    >
                      <ExternalLink size={16} />
                      BscScan
                    </button>
                  </div>
                </div>
              </div>

              {/* Instructions */}
              <div className="mb-4 space-y-2">
                <p className="text-xs font-semibold text-[var(--text-primary)]">How to deposit:</p>
                <ol className="text-xs text-[var(--text-secondary)] space-y-1 list-decimal list-inside">
                  <li>Copy the address above</li>
                  <li>Open your wallet (MetaMask, Trust Wallet, Binance, etc.)</li>
                  <li>Select <span className="text-yellow-500 font-semibold">Binance Smart Chain</span> network</li>
                  <li>Send USDT (BEP20) to this address</li>
                  <li>Wait 1 block confirmation (~3 seconds)</li>
                  <li>Balance will update automatically</li>
                </ol>
              </div>

              {/* Network Details */}
              <div className="bg-[var(--primary)] border border-[var(--border)] rounded-lg p-3 mb-4">
                <p className="text-xs font-semibold text-[var(--text-primary)] mb-2">Network Details:</p>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-[var(--text-secondary)]">Network:</span>
                    <span className="text-[var(--text-primary)] font-semibold">Binance Smart Chain</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--text-secondary)]">Token:</span>
                    <span className="text-[var(--text-primary)] font-semibold">USDT (BEP20)</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--text-secondary)]">Confirmations:</span>
                    <span className="text-[var(--text-primary)] font-semibold">1 block</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[var(--text-secondary)]">Fees:</span>
                    <span className="text-green-400 font-semibold">Free (network gas only)</span>
                  </div>
                </div>
              </div>

              {/* Close */}
              <button
                onClick={() => onClose(false)}
                className="w-full py-3 px-6 bg-[var(--surface)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all border border-[var(--border)]"
              >
                Done
              </button>
            </>
          )}
        </motion.div>
      </div>
    </AnimatePresence>
  );
}

export default RealDepositModal;
