import React, { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, useNavigate } from 'react-router-dom';
import axios from 'axios';
import WebApp from '@twa-dev/sdk';
import '@/index.css';
import MainMenu from './components/MainMenu';
import GameBoard from './components/GameBoard';
import MatchmakingLobby from './components/MatchmakingLobby';
import StatsPage from './components/StatsPage';
import RulesPage from './components/RulesPage';
import TransactionHistory from './components/TransactionHistory';
import MatchHistory from './components/MatchHistory';
import BalanceDisplay from './components/BalanceDisplay';
import DepositWithdrawModal from './components/DepositWithdrawModal';
import { Toaster } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const AppContext = React.createContext();

function AppWrapper() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [showDepositModal, setShowDepositModal] = useState(false);
  const [depositMode, setDepositMode] = useState('deposit');

  useEffect(() => {
    // Initialize Telegram WebApp
    WebApp.ready();
    WebApp.expand();
    
    // Set theme
    document.body.style.backgroundColor = '#022C22';
    
    // Authenticate user
    authenticateUser();
  }, []);

  const authenticateUser = async () => {
    try {
      // Get Telegram user data
      const tgUser = WebApp.initDataUnsafe?.user || {
        id: 123456789, // Demo user for development
        username: 'demo_user',
        first_name: 'Demo',
        last_name: 'Player',
        photo_url: null
      };

      const authData = {
        telegram_id: tgUser.id,
        username: tgUser.username || `user_${tgUser.id}`,
        first_name: tgUser.first_name,
        last_name: tgUser.last_name,
        photo_url: tgUser.photo_url,
        auth_date: Math.floor(Date.now() / 1000),
        hash: 'dev_hash'
      };

      const response = await axios.post(`${API}/auth/telegram`, authData);
      setUser(response.data.user);
      
      // Generate wallet if doesn't exist (no balance initialization)
      try {
        await axios.get(`${API}/wallet/address/${tgUser.id}`);
      } catch (error) {
        console.log('Wallet generation will happen on first access');
      }
    } catch (error) {
      console.error('Authentication error:', error);
      // Set demo user anyway for development (NO BALANCE INIT)
      setUser({
        telegram_id: 123456789,
        username: 'demo_user',
        first_name: 'Demo',
        games_played: 0,
        games_won: 0,
        games_lost: 0,
        balance: 0  // Start with 0 - must deposit real USDT
      });
    } finally {
      setLoading(false);
    }
  };

  const handleDepositClick = () => {
    setDepositMode('deposit');
    setShowDepositModal(true);
  };

  const handleWithdrawClick = () => {
    setDepositMode('withdraw');
    setShowDepositModal(true);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--background)] flex items-center justify-center">
        <div className="text-center">
          <div className="inline-block animate-pulse text-6xl mb-4">🃏</div>
          <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display']">Durak</h2>
          <p className="text-[var(--text-secondary)] mt-2">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <AppContext.Provider value={{ user, setUser, soundEnabled, setSoundEnabled, handleDepositClick, handleWithdrawClick }}>
      <div className="App min-h-screen bg-[var(--background)]">
        <Toaster position="top-center" richColors />
        <BalanceDisplay onDepositClick={handleDepositClick} />
        <DepositWithdrawModal 
          isOpen={showDepositModal} 
          onClose={(success) => {
            setShowDepositModal(false);
          }}
          mode={depositMode}
        />
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<MainMenu />} />
            <Route path="/matchmaking" element={<MatchmakingLobby />} />
            <Route path="/game/:gameId" element={<GameBoard />} />
            <Route path="/stats" element={<StatsPage />} />
            <Route path="/rules" element={<RulesPage />} />
            <Route path="/transactions" element={<TransactionHistory />} />
            <Route path="/matches" element={<MatchHistory />} />
          </Routes>
        </BrowserRouter>
      </div>
    </AppContext.Provider>
  );
}

function App() {
  return <AppWrapper />;
}

export default App;
