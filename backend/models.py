from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum

class Suit(str, Enum):
    HEARTS = "hearts"
    DIAMONDS = "diamonds"
    CLUBS = "clubs"
    SPADES = "spades"

class Rank(str, Enum):
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    TEN = "10"
    JACK = "J"
    QUEEN = "Q"
    KING = "K"
    ACE = "A"

class Card(BaseModel):
    suit: Suit
    rank: Rank

    def beats(self, other: 'Card', trump_suit: Suit) -> bool:
        """Check if this card beats another card"""
        # Same suit comparison
        if self.suit == other.suit:
            return self.rank_value() > other.rank_value()
        # Trump beats non-trump
        if self.suit == trump_suit:
            return True
        return False

    def rank_value(self) -> int:
        """Get numeric value for rank comparison"""
        values = {
            Rank.SIX: 6, Rank.SEVEN: 7, Rank.EIGHT: 8,
            Rank.NINE: 9, Rank.TEN: 10, Rank.JACK: 11,
            Rank.QUEEN: 12, Rank.KING: 13, Rank.ACE: 14
        }
        return values[self.rank]

class PlayerInGame(BaseModel):
    telegram_id: int
    username: str
    first_name: str
    photo_url: Optional[str] = None
    hand: List[Card] = []
    is_attacker: bool = False

class TablePair(BaseModel):
    attack_card: Card
    defense_card: Optional[Card] = None

class GameState(str, Enum):
    WAITING = "waiting"
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"

class GameAction(str, Enum):
    ATTACK = "attack"
    DEFEND = "defend"
    TAKE = "take"
    PASS = "pass"

class Game(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    game_id: str
    players: List[PlayerInGame]
    deck: List[Card]
    trump_card: Card
    trump_suit: Suit
    table: List[TablePair] = []
    state: GameState = GameState.WAITING
    current_turn: int = 0  # Index of current attacker
    waiting_for_defense: bool = False
    winner_id: Optional[int] = None
    loser_id: Optional[int] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    telegram_id: int
    username: str
    first_name: str
    last_name: Optional[str] = None
    photo_url: Optional[str] = None
    balance: float = 0.0  # User's current balance
    games_played: int = 0
    games_won: int = 0
    games_lost: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TelegramAuth(BaseModel):
    telegram_id: int
    username: str
    first_name: str
    last_name: Optional[str] = None
    photo_url: Optional[str] = None
    auth_date: int
    hash: str


class TransactionType(str, Enum):
    DEPOSIT = "deposit"
    WITHDRAW = "withdraw"
    STAKE_IN = "stake_in"  # Stake locked for match
    STAKE_OUT = "stake_out"  # Stake returned (on cancel/error)
    WIN_PRIZE = "win_prize"  # Winning payout
    COMMISSION = "commission"  # Platform commission

class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    transaction_id: str
    telegram_id: int
    type: TransactionType
    amount: float
    balance_before: float
    balance_after: float
    game_id: Optional[str] = None
    description: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Match(BaseModel):
    """Match record for staked games"""
    model_config = ConfigDict(extra="ignore")
    
    match_id: str
    game_id: str
    stake_amount: float
    player1_id: int
    player2_id: int
    winner_id: Optional[int] = None
    loser_id: Optional[int] = None
    commission: float = 0.0  # 10% of loser's stake
    winner_payout: float = 0.0  # Winner's total payout
    status: str = "in_progress"  # in_progress, completed, cancelled
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

class DepositRequest(BaseModel):
    telegram_id: int
    amount: float

class StakedMatchmakingRequest(BaseModel):
    telegram_id: int
    stake_amount: float

class MatchmakingRequest(BaseModel):
    telegram_id: int

class PlayCardRequest(BaseModel):
    telegram_id: int
    card: Card

class GameActionRequest(BaseModel):
    telegram_id: int
    action: GameAction
