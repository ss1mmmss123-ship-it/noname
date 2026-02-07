import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeft, Shield, Swords, Hand, Crown } from 'lucide-react';

function RulesPage() {
  const navigate = useNavigate();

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
          <div className="text-5xl mb-3">🃏</div>
          <h1 className="text-4xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
            How to Play
          </h1>
          <p className="text-[var(--text-secondary)]">Learn the rules of Durak</p>
        </motion.div>
      </div>

      {/* Rules Content */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="max-w-2xl mx-auto space-y-6">
        
        {/* Objective */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <div className="flex items-start gap-4 mb-3">
            <Crown size={28} className="text-[var(--secondary)] flex-shrink-0" />
            <div>
              <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-2">
                Objective
              </h2>
              <p className="text-[var(--text-secondary)] leading-relaxed">
                Avoid being the last player with cards. The last player holding cards is called the <span className="text-[var(--secondary)] font-semibold">"Durak"</span> (fool) and loses the game.
              </p>
            </div>
          </div>
        </div>

        {/* Setup */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-4">
            Setup
          </h2>
          <ul className="space-y-3 text-[var(--text-secondary)]">
            <li className="flex items-start gap-3">
              <span className="text-[var(--secondary)] text-xl flex-shrink-0">•</span>
              <span>36-card deck (6 through Ace in all four suits)</span>
            </li>
            <li className="flex items-start gap-3">
              <span className="text-[var(--secondary)] text-xl flex-shrink-0">•</span>
              <span>Each player receives 6 cards</span>
            </li>
            <li className="flex items-start gap-3">
              <span className="text-[var(--secondary)] text-xl flex-shrink-0">•</span>
              <span>The bottom card of the deck determines the <span className="text-[var(--secondary)] font-semibold">trump suit</span></span>
            </li>
          </ul>
        </div>

        {/* Gameplay */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-4">
            Gameplay
          </h2>
          
          <div className="space-y-4">
            {/* Attack */}
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Swords size={20} className="text-[var(--secondary)]" />
                <h3 className="text-lg font-semibold text-[var(--text-primary)]">Attacking</h3>
              </div>
              <p className="text-[var(--text-secondary)] leading-relaxed ml-7">
                The attacker plays a card. They can add more cards of the same rank as any card on the table.
              </p>
            </div>

            {/* Defense */}
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Shield size={20} className="text-[var(--secondary)]" />
                <h3 className="text-lg font-semibold text-[var(--text-primary)]">Defending</h3>
              </div>
              <p className="text-[var(--text-secondary)] leading-relaxed ml-7">
                The defender must beat each attack card with a higher card of the same suit, or any trump card.
              </p>
            </div>

            {/* Taking */}
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Hand size={20} className="text-[var(--accent)]" />
                <h3 className="text-lg font-semibold text-[var(--text-primary)]">Taking Cards</h3>
              </div>
              <p className="text-[var(--text-secondary)] leading-relaxed ml-7">
                If you can't defend, you must take all cards from the table. The next round, your opponent attacks.
              </p>
            </div>
          </div>
        </div>

        {/* Card Ranking */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-4">
            Card Ranking
          </h2>
          <p className="text-[var(--text-secondary)] leading-relaxed mb-3">
            From lowest to highest:
          </p>
          <div className="bg-[var(--primary)] p-4 rounded-lg">
            <p className="text-center text-[var(--secondary)] font-bold text-lg">
              6 → 7 → 8 → 9 → 10 → J → Q → K → A
            </p>
          </div>
        </div>

        {/* Trump Cards */}
        <div className="bg-gradient-to-br from-[var(--secondary)]/20 to-[var(--primary)] p-6 rounded-2xl border-2 border-[var(--secondary)]/30">
          <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-3">
            Trump Cards
          </h2>
          <p className="text-[var(--text-secondary)] leading-relaxed">
            Trump cards beat all non-trump cards, regardless of rank. A higher trump beats a lower trump.
          </p>
        </div>

        {/* Winning */}
        <div className="bg-[var(--surface)] p-6 rounded-2xl border border-[var(--border)]">
          <h2 className="text-2xl font-bold text-[var(--text-primary)] font-['Playfair_Display'] mb-3">
            Winning
          </h2>
          <p className="text-[var(--text-secondary)] leading-relaxed">
            The game ends when the deck is empty and one player runs out of cards. That player wins, and the opponent is the Durak!
          </p>
        </div>

        {/* CTA */}
        <div className="text-center pt-4">
          <button
            data-testid="start-playing-button"
            onClick={() => navigate('/matchmaking')}
            className="game-button"
          >
            Start Playing
          </button>
        </div>
      </motion.div>
    </div>
  );
}

export default RulesPage;
