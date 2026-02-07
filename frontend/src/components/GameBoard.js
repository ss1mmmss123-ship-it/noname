import React, { useContext, useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { AppContext } from '../App';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import PlayingCard from './PlayingCard';
import { Shield, Swords, Hand, ArrowRight, Trophy, Home, Lock, Coins } from 'lucide-react';
import { toast } from 'sonner';
import useWebSocket from '../hooks/useWebSocket';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function GameBoard() {
  const { gameId } = useParams();
  const navigate = useNavigate();
  const { user } = useContext(AppContext);
  const [game, setGame] = useState(null);
  const [selectedCard, setSelectedCard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [myPlayerIndex, setMyPlayerIndex] = useState(null);
  const [opponentPlayerIndex, setOpponentPlayerIndex] = useState(null);
  const [matchInfo, setMatchInfo] = useState(null);

  // WebSocket connection for real-time updates
  const handleGameUpdate = useCallback((gameData) => {
    setGame(gameData);

    // Find player indices
    if (gameData.players) {
      const myIdx = gameData.players.findIndex(p => p.telegram_id === user.telegram_id);
      const oppIdx = myIdx === 0 ? 1 : 0;
      setMyPlayerIndex(myIdx);
      setOpponentPlayerIndex(oppIdx);
    }

    setLoading(false);
  }, [user]);

  const { isConnected } = useWebSocket(gameId, user?.telegram_id, handleGameUpdate);

  useEffect(() => {
    // Fetch initial game state and match info
    fetchGame();
    fetchMatchInfo();
  }, [gameId]);

  const fetchGame = async () => {
    try {
      const response = await axios.get(`${API}/game/${gameId}`, {
        params: { telegram_id: user.telegram_id }
      });
      handleGameUpdate(response.data);
    } catch (error) {
      console.error('Failed to fetch game:', error);
      toast.error('Failed to load game');
      setLoading(false);
    }
  };

  const fetchMatchInfo = async () => {
    try {
      // Check if this is a staked match
      const response = await axios.get(`${API}/matchmaking/staked/status/${user.telegram_id}`);
      if (response.data.status === 'matched' && response.data.game_id === gameId) {
        setMatchInfo({
          stake_amount: response.data.stake_amount,
          is_staked: true
        });
      }
    } catch (error) {
      // Not a staked match or error - that's fine
      console.log('Not a staked match');
    }
  };

  const playAttack = async () => {
    if (!selectedCard) {
      toast.error('Select a card to play');
      return;
    }

    try {
      await axios.post(`${API}/game/${gameId}/attack`, {
        telegram_id: user.telegram_id,
        card: selectedCard
      });
      setSelectedCard(null);
      // WebSocket will update game state
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Invalid move');
    }
  };

  const playDefend = async () => {
    if (!selectedCard) {
      toast.error('Select a card to defend');
      return;
    }

    try {
      await axios.post(`${API}/game/${gameId}/defend`, {
        telegram_id: user.telegram_id,
        card: selectedCard
      });
      setSelectedCard(null);
      // WebSocket will update game state
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Invalid defense');
    }
  };

  const takeCards = async () => {
    try {
      await axios.post(`${API}/game/${gameId}/take`, {
        telegram_id: user.telegram_id,
        action: 'take'
      });
      // WebSocket will update game state
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Cannot take cards');
    }
  };

  const passTurn = async () => {
    try {
      await axios.post(`${API}/game/${gameId}/pass`, {
        telegram_id: user.telegram_id,
        action: 'pass'
      });
      setSelectedCard(null);
      // WebSocket will update game state
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Cannot pass yet');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--background)]">
        <div className="text-center">
          <div className="text-6xl mb-4 animate-pulse">🃏</div>
          <p className="text-[var(--text-secondary)]">Loading game...</p>
          <p className="text-xs text-[var(--text-secondary)] mt-2">
            {isConnected ? '🟢 Connected' : '🔴 Connecting...'}
          </p>
        </div>
      </div>
    );
  }

  if (!game) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--background)]">
        <div className="text-center">
          <p className="text-[var(--text-primary)] mb-4">Game not found</p>
          <button onClick={() => navigate('/')} className="game-button">
            Back to Menu
          </button>
        </div>
      </div>
    );
  }

  const myPlayer = game.players[myPlayerIndex];
  const opponent = game.players[opponentPlayerIndex];
  const isMyTurn = game.current_turn === myPlayerIndex;
  const isGameOver = game.state === 'finished';
  const iWon = game.winner_id === user.telegram_id;

  // Determine what action can be taken
  const canAttack = isMyTurn && !game.waiting_for_defense && !isGameOver;
  const canDefend = !isMyTurn && game.waiting_for_defense && !isGameOver;
  const canPass = isMyTurn && game.table.length > 0 && 
                  game.table.every(pair => pair.defense_card !== null) && !isGameOver;
  const canTake = !isMyTurn && game.waiting_for_defense && !isGameOver;

  if (isGameOver) {
    // Calculate payout for staked matches
    const payout = matchInfo?.is_staked
      ? iWon
        ? (matchInfo.stake_amount * 1.9).toFixed(2) // Own stake + 90% of opponent
        : 0
      : null;

    return (
      <div className="min-h-screen flex items-center justify-center p-4 felt-texture"
           style={{
             background: 'radial-gradient(circle at center, #065F46 0%, #022C22 100%)'
           }}>
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="text-center bg-[var(--surface)] p-8 rounded-2xl border-2 border-[var(--border)] max-w-md w-full"
        >
          <Trophy size={64} className={`mx-auto mb-4 ${iWon ? 'text-[var(--secondary)]' : 'text-[var(--accent)]'}`} />
          <h2 className="text-4xl font-bold font-['Playfair_Display'] mb-4 text-[var(--text-primary)]">
            {iWon ? 'Victory!' : 'Defeat'}
          </h2>
          <p className="text-xl text-[var(--text-secondary)] mb-6">
            {iWon ? `${opponent.first_name} is the Durak!` : 'You are the Durak!'}
          </p>

          {/* Payout Info for Staked Matches */}
          {matchInfo?.is_staked && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`mb-6 p-4 rounded-lg border-2 ${
                iWon
                  ? 'bg-green-500/10 border-green-500/30'
                  : 'bg-red-500/10 border-red-500/30'
              }`}
            >
              <div className="flex items-center justify-center gap-2 mb-2">
                <Coins size={24} className={iWon ? 'text-green-400' : 'text-red-400'} />
                <span className="text-sm text-[var(--text-secondary)] uppercase tracking-widest">
                  {iWon ? 'You Earned' : 'You Lost'}
                </span>
              </div>
              <div className={`text-3xl font-bold ${iWon ? 'text-green-400' : 'text-red-400'}`}>
                {iWon ? `+${payout}` : `-${matchInfo.stake_amount.toFixed(2)}`} USDT
              </div>
              {iWon && (
                <p className="text-xs text-[var(--text-secondary)] mt-2">
                  Stake returned + 90% of opponent's stake
                </p>
              )}
            </motion.div>
          )}

          <div className="space-y-3">
            <button
              data-testid="play-again-button"
              onClick={() => navigate('/matchmaking')}
              className="game-button w-full"
            >
              Play Again
            </button>
            <button
              data-testid="home-button"
              onClick={() => navigate('/')}
              className="w-full py-3 px-6 bg-[var(--surface)] hover:bg-[var(--primary-hover)] text-[var(--text-primary)] rounded-full font-semibold transition-all flex items-center justify-center gap-2 border border-[var(--border)]"
            >
              <Home size={18} />
              <span>Main Menu</span>
            </button>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col p-4 pb-safe felt-texture"
         style={{
           background: 'radial-gradient(circle at center, #065F46 0%, #022C22 100%)'
         }}>
      
      {/* Stake Info Banner */}
      {matchInfo?.is_staked && (
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-3 bg-[var(--secondary)]/20 border border-[var(--secondary)]/30 rounded-lg p-3 flex items-center justify-between"
        >
          <div className="flex items-center gap-2">
            <Lock size={18} className="text-[var(--secondary)]" />
            <span className="text-sm text-[var(--text-primary)] font-semibold">
              Stake: {matchInfo.stake_amount.toFixed(2)} USDT
            </span>
          </div>
          <div className="text-xs text-[var(--text-secondary)]">
            Winner gets {(matchInfo.stake_amount * 1.9).toFixed(2)} USDT
          </div>
        </motion.div>
      )}

      {/* Connection Status */}
      {!isConnected && (
        <div className="mb-2 text-center text-xs text-yellow-400">
          🔄 Reconnecting...
        </div>
      )}

      {/* Top Bar - Opponent */}
      <div className="mb-4">
        <div className="flex items-center justify-between bg-[var(--surface)]/50 backdrop-blur-sm p-3 rounded-xl border border-[var(--border)]">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-[var(--secondary)] flex items-center justify-center text-white font-bold">
              {opponent.first_name[0]}
            </div>
            <div>
              <p className="font-semibold text-[var(--text-primary)] text-sm">{opponent.first_name}</p>
              <p className="text-xs text-[var(--text-secondary)]">
                {opponent.hand_count || opponent.hand?.length || 0} cards
              </p>
            </div>
          </div>
          {!isMyTurn && !isGameOver && (
            <div className="flex items-center gap-2 text-[var(--secondary)] text-sm font-semibold">
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ repeat: Infinity, duration: 1.5 }}
              >
                <Swords size={16} />
              </motion.div>
              <span>Their Turn</span>
            </div>
          )}
        </div>
      </div>

      {/* Game Table */}
      <div className="flex-1 flex flex-col items-center justify-center mb-4">
        {/* Trump Indicator */}
        <div className="mb-4 flex items-center gap-4">
          <div className="bg-[var(--surface)] px-4 py-2 rounded-full border border-[var(--secondary)]/30">
            <span className="text-xs text-[var(--text-secondary)] uppercase tracking-widest mr-2">Trump</span>
            <span className="text-2xl">{game.trump_card.suit === 'hearts' ? '♥' : game.trump_card.suit === 'diamonds' ? '♦' : game.trump_card.suit === 'clubs' ? '♣' : '♠'}</span>
          </div>
          <div className="bg-[var(--surface)] px-4 py-2 rounded-full border border-[var(--border)]">
            <span className="text-xs text-[var(--text-secondary)] uppercase tracking-widest mr-2">Deck</span>
            <span className="text-sm font-bold text-[var(--text-primary)]">{game.deck.length}</span>
          </div>
        </div>

        {/* Table Cards */}
        <div className="w-full max-w-md">
          {game.table.length === 0 ? (
            <div className="text-center py-12 text-[var(--text-secondary)]">
              <p className="text-sm uppercase tracking-widest">Waiting for attack...</p>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4">
              {game.table.map((pair, idx) => (
                <div key={idx} className="relative">
                  {/* Attack Card */}
                  <div className="w-20 h-28">
                    <PlayingCard card={pair.attack_card} disabled />
                  </div>
                  {/* Defense Card */}
                  {pair.defense_card && (
                    <motion.div
                      initial={{ scale: 0, rotate: -20 }}
                      animate={{ scale: 1, rotate: 10 }}
                      className="absolute -top-2 -right-2 w-20 h-28"
                    >
                      <PlayingCard card={pair.defense_card} disabled />
                    </motion.div>
                  )}
                  {!pair.defense_card && canDefend && (
                    <div className="absolute -top-2 -right-2 w-20 h-28 border-2 border-dashed border-[var(--secondary)] rounded-lg flex items-center justify-center bg-[var(--surface)]/30">
                      <Shield size={24} className="text-[var(--secondary)]" />
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Action Buttons */}
        <div className="mt-6 flex gap-3 justify-center flex-wrap">
          {canAttack && (
            <button
              data-testid="attack-button"
              onClick={playAttack}
              disabled={!selectedCard}
              className="game-button flex items-center gap-2"
            >
              <Swords size={18} />
              <span>Attack</span>
            </button>
          )}
          {canDefend && (
            <>
              <button
                data-testid="defend-button"
                onClick={playDefend}
                disabled={!selectedCard}
                className="game-button flex items-center gap-2"
              >
                <Shield size={18} />
                <span>Defend</span>
              </button>
              <button
                data-testid="take-button"
                onClick={takeCards}
                className="px-6 py-3 bg-[var(--accent)] hover:bg-[var(--accent-hover)] text-[var(--accent-foreground)] rounded-full font-bold uppercase tracking-widest text-sm transition-all flex items-center gap-2"
              >
                <Hand size={18} />
                <span>Take</span>
              </button>
            </>
          )}
          {canPass && (
            <button
              data-testid="pass-button"
              onClick={passTurn}
              className="game-button flex items-center gap-2"
            >
              <ArrowRight size={18} />
              <span>Pass</span>
            </button>
          )}
        </div>
      </div>

      {/* Player Hand */}
      <div className="bg-[var(--surface)]/50 backdrop-blur-sm p-4 rounded-xl border border-[var(--border)]">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-full bg-[var(--secondary)] flex items-center justify-center text-white font-bold text-sm">
              {myPlayer.first_name[0]}
            </div>
            <p className="font-semibold text-[var(--text-primary)] text-sm">{myPlayer.first_name}</p>
          </div>
          {isMyTurn && !isGameOver && (
            <div className="flex items-center gap-2 text-[var(--secondary)] text-sm font-semibold">
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ repeat: Infinity, duration: 1.5 }}
              >
                <Swords size={16} />
              </motion.div>
              <span>Your Turn</span>
            </div>
          )}
        </div>
        
        {/* Cards */}
        <div className="flex gap-2 overflow-x-auto pb-2" style={{ scrollbarWidth: 'thin' }}>
          {myPlayer.hand.map((card, idx) => (
            <div
              key={`${card.suit}-${card.rank}-${idx}`}
              className="flex-shrink-0 w-16 h-24"
            >
              <PlayingCard
                card={card}
                onClick={() => setSelectedCard(
                  selectedCard?.suit === card.suit && selectedCard?.rank === card.rank
                    ? null
                    : card
                )}
                isSelected={
                  selectedCard?.suit === card.suit && selectedCard?.rank === card.rank
                }
                disabled={isGameOver}
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default GameBoard;
