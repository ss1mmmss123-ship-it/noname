import React from 'react';
import { motion } from 'framer-motion';

const suitSymbols = {
  hearts: '♥',
  diamonds: '♦',
  clubs: '♣',
  spades: '♠'
};

const suitColors = {
  hearts: '#9F1239',
  diamonds: '#9F1239',
  clubs: '#1F2937',
  spades: '#1F2937'
};

function PlayingCard({ card, onClick, disabled, isSelected, showBack, className = '' }) {
  const handleClick = () => {
    if (!disabled && onClick) {
      onClick(card);
    }
  };

  if (showBack) {
    return (
      <motion.div
        className={`playing-card relative overflow-hidden ${className}`}
        style={{
          background: 'linear-gradient(135deg, #B45309 0%, #92400E 100%)',
          border: '2px solid rgba(245, 158, 11, 0.3)'
        }}
      >
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-4xl opacity-20">🃏</div>
        </div>
        <div 
          className="absolute inset-1 border-2 rounded-md"
          style={{ borderColor: 'rgba(245, 158, 11, 0.2)' }}
        />
      </motion.div>
    );
  }

  const suit = card.suit;
  const rank = card.rank;
  const symbol = suitSymbols[suit];
  const color = suitColors[suit];

  return (
    <motion.div
      data-testid={`card-${rank}-${suit}`}
      whileHover={!disabled ? { scale: 1.05, y: -8 } : {}}
      whileTap={!disabled ? { scale: 0.95 } : {}}
      onClick={handleClick}
      className={`playing-card relative ${
        disabled ? 'disabled' : ''
      } ${
        isSelected ? 'ring-4 ring-[var(--secondary)]' : ''
      } ${className}`}
    >
      {/* Top Left */}
      <div className="absolute top-2 left-2 flex flex-col items-center" style={{ color }}>
        <span className="text-xl font-bold leading-none">{rank}</span>
        <span className="text-2xl leading-none">{symbol}</span>
      </div>

      {/* Center */}
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-5xl" style={{ color }}>{symbol}</span>
      </div>

      {/* Bottom Right (Rotated) */}
      <div className="absolute bottom-2 right-2 flex flex-col items-center rotate-180" style={{ color }}>
        <span className="text-xl font-bold leading-none">{rank}</span>
        <span className="text-2xl leading-none">{symbol}</span>
      </div>
    </motion.div>
  );
}

export default PlayingCard;
