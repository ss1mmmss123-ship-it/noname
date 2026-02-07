import random
from typing import List, Optional, Tuple
from models import Card, Suit, Rank, Game, PlayerInGame, TablePair, GameState

def create_deck() -> List[Card]:
    """Create a 36-card Durak deck"""
    deck = []
    for suit in [Suit.HEARTS, Suit.DIAMONDS, Suit.CLUBS, Suit.SPADES]:
        for rank in [Rank.SIX, Rank.SEVEN, Rank.EIGHT, Rank.NINE, Rank.TEN,
                     Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE]:
            deck.append(Card(suit=suit, rank=rank))
    return deck

def shuffle_deck(deck: List[Card]) -> List[Card]:
    """Shuffle the deck"""
    shuffled = deck.copy()
    random.shuffle(shuffled)
    return shuffled

def deal_initial_hands(game: Game) -> None:
    """Deal 6 cards to each player"""
    for _ in range(6):
        for player in game.players:
            if game.deck:
                player.hand.append(game.deck.pop())

def refill_hands(game: Game) -> None:
    """Refill hands after a round (attacker first, then defender)"""
    attacker_idx = game.current_turn
    defender_idx = (game.current_turn + 1) % 2
    
    # Attacker draws first
    for idx in [attacker_idx, defender_idx]:
        player = game.players[idx]
        while len(player.hand) < 6 and game.deck:
            player.hand.append(game.deck.pop())

def can_attack_with_card(game: Game, card: Card) -> bool:
    """Check if a card can be used for attack"""
    # First attack can be any card
    if not game.table:
        return True
    
    # Additional attacks must match rank of cards on table
    table_ranks = set()
    for pair in game.table:
        table_ranks.add(pair.attack_card.rank)
        if pair.defense_card:
            table_ranks.add(pair.defense_card.rank)
    
    return card.rank in table_ranks

def can_defend_with_card(game: Game, card: Card, attack_card: Card) -> bool:
    """Check if a card can defend against an attack card"""
    return card.beats(attack_card, game.trump_suit)

def get_undefended_pair(game: Game) -> Optional[TablePair]:
    """Get the first undefended attack card"""
    for pair in game.table:
        if pair.defense_card is None:
            return pair
    return None

def all_attacks_defended(game: Game) -> bool:
    """Check if all attack cards are defended"""
    if not game.table:
        return False
    return all(pair.defense_card is not None for pair in game.table)

def check_win_condition(game: Game) -> Tuple[bool, Optional[int], Optional[int]]:
    """Check if game is over. Returns (is_over, winner_id, loser_id)"""
    # Game ends when deck is empty and one player has no cards
    if not game.deck:
        for i, player in enumerate(game.players):
            if not player.hand:
                # This player won, other player is the durak (fool)
                other_idx = (i + 1) % 2
                return True, player.telegram_id, game.players[other_idx].telegram_id
    return False, None, None

def clear_table(game: Game) -> None:
    """Clear the table after successful defense"""
    game.table = []
    game.waiting_for_defense = False

def defender_takes_cards(game: Game, defender_idx: int) -> None:
    """Defender takes all cards from table"""
    defender = game.players[defender_idx]
    for pair in game.table:
        defender.hand.append(pair.attack_card)
        if pair.defense_card:
            defender.hand.append(pair.defense_card)
    game.table = []
    game.waiting_for_defense = False
    
    # After taking, defender becomes attacker for next round
    # But we skip them, so the other player attacks
    game.current_turn = (defender_idx + 1) % 2

def end_round_successfully(game: Game) -> None:
    """End round after successful defense"""
    clear_table(game)
    refill_hands(game)
    # Defender becomes the new attacker
    game.current_turn = (game.current_turn + 1) % 2

def get_player_index(game: Game, telegram_id: int) -> Optional[int]:
    """Get player index by telegram_id"""
    for i, player in enumerate(game.players):
        if player.telegram_id == telegram_id:
            return i
    return None

def is_player_turn(game: Game, telegram_id: int, action: str) -> bool:
    """Check if it's the player's turn for the given action"""
    player_idx = get_player_index(game, telegram_id)
    if player_idx is None:
        return False
    
    attacker_idx = game.current_turn
    defender_idx = (game.current_turn + 1) % 2
    
    if action == "attack":
        return player_idx == attacker_idx and not game.waiting_for_defense
    elif action in ["defend", "take"]:
        return player_idx == defender_idx and game.waiting_for_defense
    elif action == "pass":
        # Attacker can pass if all cards are defended
        return player_idx == attacker_idx and all_attacks_defended(game)
    
    return False

def player_has_card(player: PlayerInGame, card: Card) -> bool:
    """Check if player has a specific card"""
    for c in player.hand:
        if c.suit == card.suit and c.rank == card.rank:
            return True
    return False

def remove_card_from_hand(player: PlayerInGame, card: Card) -> bool:
    """Remove a card from player's hand"""
    for i, c in enumerate(player.hand):
        if c.suit == card.suit and c.rank == card.rank:
            player.hand.pop(i)
            return True
    return False
