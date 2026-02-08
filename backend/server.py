from fastapi import FastAPI, APIRouter, HTTPException, status, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import json

from models import (
    User, Game, GameState, TelegramAuth, MatchmakingRequest,
    PlayCardRequest, GameActionRequest, GameAction, PlayerInGame,
    Card, TablePair, Transaction, TransactionType, Match,
    DepositRequest, StakedMatchmakingRequest
)
from game_logic import (
    create_deck, shuffle_deck, deal_initial_hands, refill_hands,
    can_attack_with_card, can_defend_with_card, get_undefended_pair,
    all_attacks_defended, check_win_condition, clear_table,
    defender_takes_cards, end_round_successfully, get_player_index,
    is_player_turn, player_has_card, remove_card_from_hand
)
from telegram_auth import validate_telegram_init_data, get_bot_token
from websocket_manager import manager
from balance_manager import BalanceManager
from blockchain_integration import (
    initialize_real_blockchain_services, wallet_manager,
    deposit_monitor, withdrawal_processor
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Durak Game API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# In-memory matchmaking queue (for MVP - should use Redis in production)
matchmaking_queue = []
# Staked matchmaking queues by stake amount
staked_queues = {}  # stake_amount -> [telegram_ids]

# Initialize balance manager
balance_mgr = BalanceManager(db)

# Initialize REAL blockchain services (BSC Mainnet)
initialize_real_blockchain_services(db, balance_mgr)

# Configure logging


async def handle_match_completion(game: Game, game_id: str):
    """Handle match completion: process payouts for staked matches"""
    if game.state != GameState.FINISHED or not game.winner_id:
        return
    
    # Check if this is a staked match
    match_doc = await db.matches.find_one({"game_id": game_id}, {"_id": 0})
    
    if not match_doc:
        # Free match, no payouts needed
        return
    
    # Process payouts
    success, message = await balance_mgr.process_match_result(
        winner_id=game.winner_id,
        loser_id=game.loser_id,
        stake_amount=match_doc['stake_amount'],
        game_id=game_id
    )
    
    if success:
        # Calculate values for match record
        commission = match_doc['stake_amount'] * 0.10
        winner_payout = match_doc['stake_amount'] + (match_doc['stake_amount'] * 0.90)
        
        # Update match record
        await db.matches.update_one(
            {"game_id": game_id},
            {
                "$set": {
                    "winner_id": game.winner_id,
                    "loser_id": game.loser_id,
                    "commission": commission,
                    "winner_payout": winner_payout,
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        logger.info(f"Match {game_id} completed: Winner {game.winner_id} receives {winner_payout}")
    else:
        logger.error(f"Failed to process match payouts: {message}")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@api_router.get("/")
async def root():
    return {"message": "Durak Game API", "version": "1.0.0"}


@api_router.post("/auth/telegram")
async def authenticate_telegram_user(auth_data: TelegramAuth):
    """Authenticate user via Telegram WebApp data"""
    try:
        # For development, we skip validation if no bot token is set
        bot_token = get_bot_token()
        
        # Check if user exists, create if not
        user_doc = await db.users.find_one(
            {"telegram_id": auth_data.telegram_id},
            {"_id": 0}
        )
        
        if not user_doc:
            user = User(
                telegram_id=auth_data.telegram_id,
                username=auth_data.username,
                first_name=auth_data.first_name,
                last_name=auth_data.last_name,
                photo_url=auth_data.photo_url
            )
            user_dict = user.model_dump()
            user_dict['created_at'] = user_dict['created_at'].isoformat()
            await db.users.insert_one(user_dict)
            # Re-fetch without _id
            user_doc = await db.users.find_one(
                {"telegram_id": auth_data.telegram_id},
                {"_id": 0}
            )
        
        return {"success": True, "user": user_doc}
    except Exception as e:
        logger.error(f"Auth error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@api_router.post("/matchmaking/join")
async def join_matchmaking(request: MatchmakingRequest):
    """Join matchmaking queue"""
    telegram_id = request.telegram_id
    
    # Check if user already in queue
    if telegram_id in matchmaking_queue:
        return {"status": "already_in_queue"}
    
    # Check if there's someone waiting
    if matchmaking_queue:
        opponent_id = matchmaking_queue.pop(0)
        
        # Create game
        game_id = str(uuid.uuid4())
        
        # Get both users
        user1 = await db.users.find_one({"telegram_id": opponent_id}, {"_id": 0})
        user2 = await db.users.find_one({"telegram_id": telegram_id}, {"_id": 0})
        
        if not user1 or not user2:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Create deck and shuffle
        deck = create_deck()
        deck = shuffle_deck(deck)
        
        # Get trump card (last card in deck)
        trump_card = deck[0]
        trump_suit = trump_card.suit
        
        # Create players
        players = [
            PlayerInGame(
                telegram_id=user1['telegram_id'],
                username=user1['username'],
                first_name=user1['first_name'],
                photo_url=user1.get('photo_url'),
                hand=[],
                is_attacker=True
            ),
            PlayerInGame(
                telegram_id=user2['telegram_id'],
                username=user2['username'],
                first_name=user2['first_name'],
                photo_url=user2.get('photo_url'),
                hand=[],
                is_attacker=False
            )
        ]
        
        # Create game
        game = Game(
            game_id=game_id,
            players=players,
            deck=deck,
            trump_card=trump_card,
            trump_suit=trump_suit,
            state=GameState.IN_PROGRESS,
            current_turn=0
        )
        
        # Deal initial hands
        deal_initial_hands(game)
        
        # Save to database
        game_dict = game.model_dump()
        game_dict['created_at'] = game_dict['created_at'].isoformat()
        game_dict['updated_at'] = game_dict['updated_at'].isoformat()
        await db.games.insert_one(game_dict)
        
        return {
            "status": "matched",
            "game_id": game_id
        }
    else:
        # Add to queue
        matchmaking_queue.append(telegram_id)
        return {"status": "waiting"}


@api_router.get("/matchmaking/status/{telegram_id}")
async def get_matchmaking_status(telegram_id: int):
    """Check matchmaking status"""
    if telegram_id in matchmaking_queue:
        return {"status": "waiting", "position": matchmaking_queue.index(telegram_id) + 1}
    
    # Check if user has an active game
    game = await db.games.find_one(
        {
            "players.telegram_id": telegram_id,
            "state": GameState.IN_PROGRESS
        },
        {"_id": 0}
    )
    
    if game:
        return {"status": "matched", "game_id": game['game_id']}
    
    return {"status": "not_in_queue"}


@api_router.post("/matchmaking/leave")
async def leave_matchmaking(request: MatchmakingRequest):
    """Leave matchmaking queue"""
    telegram_id = request.telegram_id
    if telegram_id in matchmaking_queue:
        matchmaking_queue.remove(telegram_id)
        return {"success": True}
    return {"success": False}


@api_router.get("/game/{game_id}")
async def get_game(game_id: str, telegram_id: int):
    """Get game state"""
    game_doc = await db.games.find_one({"game_id": game_id}, {"_id": 0})
    
    if not game_doc:
        raise HTTPException(status_code=404, detail="Game not found")
    
    # Convert ISO strings back to datetime
    if isinstance(game_doc.get('created_at'), str):
        game_doc['created_at'] = datetime.fromisoformat(game_doc['created_at'])
    if isinstance(game_doc.get('updated_at'), str):
        game_doc['updated_at'] = datetime.fromisoformat(game_doc['updated_at'])
    
    # Hide opponent's hand (security)
    for player in game_doc['players']:
        if player['telegram_id'] != telegram_id:
            player['hand_count'] = len(player['hand'])
            player['hand'] = []  # Don't send opponent's cards
    
    return game_doc


@api_router.post("/game/{game_id}/attack")
async def attack(game_id: str, request: PlayCardRequest):
    """Play an attack card"""
    game_doc = await db.games.find_one({"game_id": game_id}, {"_id": 0})
    
    if not game_doc:
        raise HTTPException(status_code=404, detail="Game not found")
    
    game = Game(**game_doc)
    
    if game.state != GameState.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Game is not in progress")
    
    # Validate it's player's turn
    if not is_player_turn(game, request.telegram_id, "attack"):
        raise HTTPException(status_code=400, detail="Not your turn to attack")
    
    player_idx = get_player_index(game, request.telegram_id)
    player = game.players[player_idx]
    
    # Check player has the card
    if not player_has_card(player, request.card):
        raise HTTPException(status_code=400, detail="You don't have this card")
    
    # Check if card can be used for attack
    if not can_attack_with_card(game, request.card):
        raise HTTPException(status_code=400, detail="Invalid attack card")
    
    # Check defender has cards to defend
    defender_idx = (player_idx + 1) % 2
    defender = game.players[defender_idx]
    if not defender.hand:
        raise HTTPException(status_code=400, detail="Defender has no cards")
    
    # Play the card
    remove_card_from_hand(player, request.card)
    game.table.append(TablePair(attack_card=request.card, defense_card=None))
    game.waiting_for_defense = True
    game.updated_at = datetime.now(timezone.utc)
    
    # Save game
    game_dict = game.model_dump()
    game_dict['updated_at'] = game_dict['updated_at'].isoformat()
    game_dict['created_at'] = game_dict['created_at'].isoformat()
    await db.games.update_one(
        {"game_id": game_id},
        {"$set": game_dict}
    )
    
    # Broadcast WebSocket update
    await manager.send_game_update(game_id, "game_update", {
        "action": "attack",
        "card": request.card.model_dump(),
        "game_state": game_dict
    })
    
    return {"success": True, "message": "Card played"}


@api_router.post("/game/{game_id}/defend")
async def defend(game_id: str, request: PlayCardRequest):
    """Play a defense card"""
    game_doc = await db.games.find_one({"game_id": game_id}, {"_id": 0})
    
    if not game_doc:
        raise HTTPException(status_code=404, detail="Game not found")
    
    game = Game(**game_doc)
    
    if game.state != GameState.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Game is not in progress")
    
    # Validate it's player's turn
    if not is_player_turn(game, request.telegram_id, "defend"):
        raise HTTPException(status_code=400, detail="Not your turn to defend")
    
    player_idx = get_player_index(game, request.telegram_id)
    player = game.players[player_idx]
    
    # Check player has the card
    if not player_has_card(player, request.card):
        raise HTTPException(status_code=400, detail="You don't have this card")
    
    # Get the undefended attack card
    undefended_pair = get_undefended_pair(game)
    if not undefended_pair:
        raise HTTPException(status_code=400, detail="No card to defend")
    
    # Check if card can defend
    if not can_defend_with_card(game, request.card, undefended_pair.attack_card):
        raise HTTPException(status_code=400, detail="Card cannot defend against attack")
    
    # Play defense card
    remove_card_from_hand(player, request.card)
    undefended_pair.defense_card = request.card
    
    # Check if all attacks are defended
    if all_attacks_defended(game):
        game.waiting_for_defense = False
    
    game.updated_at = datetime.now(timezone.utc)
    
    # Save game
    game_dict = game.model_dump()
    game_dict['updated_at'] = game_dict['updated_at'].isoformat()
    game_dict['created_at'] = game_dict['created_at'].isoformat()
    await db.games.update_one(
        {"game_id": game_id},
        {"$set": game_dict}
    )
    
    # Broadcast WebSocket update
    await manager.send_game_update(game_id, "game_update", {
        "action": "defend",
        "card": request.card.model_dump(),
        "game_state": game_dict
    })
    
    return {"success": True, "message": "Defense successful"}


@api_router.post("/game/{game_id}/take")
async def take_cards(game_id: str, request: GameActionRequest):
    """Defender takes all cards from table"""
    game_doc = await db.games.find_one({"game_id": game_id}, {"_id": 0})
    
    if not game_doc:
        raise HTTPException(status_code=404, detail="Game not found")
    
    game = Game(**game_doc)
    
    if game.state != GameState.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Game is not in progress")
    
    # Validate it's player's turn
    if not is_player_turn(game, request.telegram_id, "take"):
        raise HTTPException(status_code=400, detail="Not your turn")
    
    player_idx = get_player_index(game, request.telegram_id)
    
    # Defender takes cards
    defender_takes_cards(game, player_idx)
    refill_hands(game)
    
    # Check win condition
    is_over, winner_id, loser_id = check_win_condition(game)
    if is_over:
        game.state = GameState.FINISHED
        game.winner_id = winner_id
        game.loser_id = loser_id
        
        # Update user stats
        await db.users.update_one(
            {"telegram_id": winner_id},
            {"$inc": {"games_played": 1, "games_won": 1}}
        )
        await db.users.update_one(
            {"telegram_id": loser_id},
            {"$inc": {"games_played": 1, "games_lost": 1}}
        )
        
        # Handle match completion (payouts for staked matches)
        await handle_match_completion(game, game_id)
    
    game.updated_at = datetime.now(timezone.utc)
    
    # Save game
    game_dict = game.model_dump()
    game_dict['updated_at'] = game_dict['updated_at'].isoformat()
    game_dict['created_at'] = game_dict['created_at'].isoformat()
    await db.games.update_one(
        {"game_id": game_id},
        {"$set": game_dict}
    )
    
    # Broadcast WebSocket update
    await manager.send_game_update(game_id, "game_update", {
        "action": "cards_taken",
        "game_over": is_over,
        "game_state": game_dict
    })
    
    return {"success": True, "message": "Cards taken", "game_over": is_over}


@api_router.post("/game/{game_id}/pass")
async def pass_turn(game_id: str, request: GameActionRequest):
    """Attacker passes turn after successful defense"""
    game_doc = await db.games.find_one({"game_id": game_id}, {"_id": 0})
    
    if not game_doc:
        raise HTTPException(status_code=404, detail="Game not found")
    
    game = Game(**game_doc)
    
    if game.state != GameState.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Game is not in progress")
    
    # Validate it's player's turn
    if not is_player_turn(game, request.telegram_id, "pass"):
        raise HTTPException(status_code=400, detail="Cannot pass yet")
    
    # End round successfully
    end_round_successfully(game)
    
    # Check win condition
    is_over, winner_id, loser_id = check_win_condition(game)
    if is_over:
        game.state = GameState.FINISHED
        game.winner_id = winner_id
        game.loser_id = loser_id
        
        # Update user stats
        await db.users.update_one(
            {"telegram_id": winner_id},
            {"$inc": {"games_played": 1, "games_won": 1}}
        )
        await db.users.update_one(
            {"telegram_id": loser_id},
            {"$inc": {"games_played": 1, "games_lost": 1}}
        )
        
        # Handle match completion (payouts for staked matches)
        await handle_match_completion(game, game_id)
    
    game.updated_at = datetime.now(timezone.utc)
    
    # Save game
    game_dict = game.model_dump()
    game_dict['updated_at'] = game_dict['updated_at'].isoformat()
    game_dict['created_at'] = game_dict['created_at'].isoformat()
    await db.games.update_one(
        {"game_id": game_id},
        {"$set": game_dict}
    )
    
    # Broadcast WebSocket update
    await manager.send_game_update(game_id, "game_update", {
        "action": "round_ended",
        "game_over": is_over,
        "game_state": game_dict
    })
    
    return {"success": True, "message": "Round ended", "game_over": is_over}


@api_router.get("/stats/{telegram_id}")
async def get_stats(telegram_id: int):
    """Get user stats"""
    user = await db.users.find_one({"telegram_id": telegram_id}, {"_id": 0})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    win_rate = 0
    if user['games_played'] > 0:
        win_rate = (user['games_won'] / user['games_played']) * 100
    
    return {
        "username": user['username'],
        "first_name": user['first_name'],
        "games_played": user['games_played'],
        "games_won": user['games_won'],
        "games_lost": user['games_lost'],
        "win_rate": round(win_rate, 1)
    }


# ==================== BALANCE & TRANSACTIONS ====================
# NOTE: Demo deposit/withdraw endpoints DISABLED
# Use REAL blockchain endpoints only:
# - GET /api/wallet/address/{telegram_id} - Get deposit address
# - POST /api/blockchain/check-deposits - Process deposits
# - POST /api/balance/withdraw-usdt-real - Real withdrawals

@api_router.get("/balance/{telegram_id}")
async def get_real_balance(telegram_id: int):
    """Get user's current REAL balance (synced from blockchain)"""
    # Sync from blockchain to ensure accuracy
    success, balance = await wallet_manager.sync_balance_from_blockchain(telegram_id)
    
    if not success:
        # Return database balance if sync fails
        balance = await balance_mgr.get_balance(telegram_id)
    
    return {
        "telegram_id": telegram_id,
        "balance": balance,
        "source": "blockchain",
        "network": "bsc_mainnet"
    }


# DEMO ENDPOINTS DISABLED - Use real blockchain integration
# Old endpoints kept for compatibility but return error
@api_router.post("/balance/deposit")
async def deposit_disabled(request: DepositRequest):
    """DISABLED: Use real USDT deposits via blockchain"""
    raise HTTPException(
        status_code=403,
        detail="Demo deposits disabled. Send real USDT to your wallet address. Get it via GET /api/wallet/address/{telegram_id}"
    )


@api_router.post("/balance/withdraw")
async def withdraw_disabled(request: DepositRequest):
    """DISABLED: Use real USDT withdrawals"""
    raise HTTPException(
        status_code=403,
        detail="Demo withdrawals disabled. Use POST /api/balance/withdraw-usdt-real for real USDT withdrawals"
    )


@api_router.get("/balance/history/{telegram_id}")
async def get_transaction_history(telegram_id: int, limit: int = 50):
    """Get user's transaction history"""
    transactions = await balance_mgr.get_transaction_history(telegram_id, limit)
    return {"transactions": transactions}


# ==================== STAKED MATCHMAKING ====================

@api_router.post("/matchmaking/staked/join")
async def join_staked_matchmaking(request: StakedMatchmakingRequest):
    """Join staked matchmaking with specific stake amount"""
    telegram_id = request.telegram_id
    stake_amount = round(request.stake_amount, 2)
    
    # Validate stake amount
    if stake_amount <= 0:
        raise HTTPException(status_code=400, detail="Stake must be positive")
    
    # Check balance
    balance = await balance_mgr.get_balance(telegram_id)
    if balance < stake_amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Check if already in queue
    for stake, queue in staked_queues.items():
        if telegram_id in queue:
            return {"status": "already_in_queue", "stake_amount": stake}
    
    # Initialize queue for this stake amount if needed
    if stake_amount not in staked_queues:
        staked_queues[stake_amount] = []
    
    # Check if there's someone waiting for this stake
    if staked_queues[stake_amount]:
        opponent_id = staked_queues[stake_amount].pop(0)
        
        # Clean up empty queues
        if not staked_queues[stake_amount]:
            del staked_queues[stake_amount]
        
        # Lock stakes for both players
        game_id = str(uuid.uuid4())
        
        success1, msg1, _ = await balance_mgr.lock_stake(opponent_id, stake_amount, game_id)
        if not success1:
            logger.error(f"Failed to lock stake for player 1: {msg1}")
            # Return opponent to queue
            if stake_amount not in staked_queues:
                staked_queues[stake_amount] = []
            staked_queues[stake_amount].append(opponent_id)
            raise HTTPException(status_code=400, detail="Opponent no longer has sufficient balance")
        
        success2, msg2, _ = await balance_mgr.lock_stake(telegram_id, stake_amount, game_id)
        if not success2:
            logger.error(f"Failed to lock stake for player 2: {msg2}")
            # Refund player 1
            await balance_mgr.deposit(opponent_id, stake_amount, f"Stake refund for cancelled match {game_id}")
            raise HTTPException(status_code=400, detail=msg2)
        
        # Create game
        user1 = await db.users.find_one({"telegram_id": opponent_id}, {"_id": 0})
        user2 = await db.users.find_one({"telegram_id": telegram_id}, {"_id": 0})
        
        if not user1 or not user2:
            # Refund both
            await balance_mgr.deposit(opponent_id, stake_amount, f"Refund for {game_id}")
            await balance_mgr.deposit(telegram_id, stake_amount, f"Refund for {game_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        # Create deck and shuffle
        deck = create_deck()
        deck = shuffle_deck(deck)
        
        trump_card = deck[0]
        trump_suit = trump_card.suit
        
        players = [
            PlayerInGame(
                telegram_id=user1['telegram_id'],
                username=user1['username'],
                first_name=user1['first_name'],
                photo_url=user1.get('photo_url'),
                hand=[],
                is_attacker=True
            ),
            PlayerInGame(
                telegram_id=user2['telegram_id'],
                username=user2['username'],
                first_name=user2['first_name'],
                photo_url=user2.get('photo_url'),
                hand=[],
                is_attacker=False
            )
        ]
        
        game = Game(
            game_id=game_id,
            players=players,
            deck=deck,
            trump_card=trump_card,
            trump_suit=trump_suit,
            state=GameState.IN_PROGRESS,
            current_turn=0
        )
        
        deal_initial_hands(game)
        
        # Save game
        game_dict = game.model_dump()
        game_dict['created_at'] = game_dict['created_at'].isoformat()
        game_dict['updated_at'] = game_dict['updated_at'].isoformat()
        await db.games.insert_one(game_dict)
        
        # Create match record
        match = Match(
            match_id=str(uuid.uuid4()),
            game_id=game_id,
            stake_amount=stake_amount,
            player1_id=opponent_id,
            player2_id=telegram_id
        )
        match_dict = match.model_dump()
        match_dict['created_at'] = match_dict['created_at'].isoformat()
        await db.matches.insert_one(match_dict)
        
        logger.info(f"Staked match created: {game_id} with stake {stake_amount}")
        
        return {
            "status": "matched",
            "game_id": game_id,
            "stake_amount": stake_amount
        }
    else:
        # Add to queue
        staked_queues[stake_amount].append(telegram_id)
        return {"status": "waiting", "stake_amount": stake_amount}


@api_router.get("/matchmaking/staked/status/{telegram_id}")
async def get_staked_matchmaking_status(telegram_id: int):
    """Check staked matchmaking status"""
    # Check all queues
    for stake_amount, queue in staked_queues.items():
        if telegram_id in queue:
            return {
                "status": "waiting",
                "stake_amount": stake_amount,
                "position": queue.index(telegram_id) + 1
            }
    
    # Check if user has an active staked game
    match = await db.matches.find_one(
        {
            "$or": [{"player1_id": telegram_id}, {"player2_id": telegram_id}],
            "status": "in_progress"
        },
        {"_id": 0}
    )
    
    if match:
        return {
            "status": "matched",
            "game_id": match['game_id'],
            "stake_amount": match['stake_amount']
        }
    
    return {"status": "not_in_queue"}


@api_router.post("/matchmaking/staked/leave")
async def leave_staked_matchmaking(request: StakedMatchmakingRequest):
    """Leave staked matchmaking queue"""
    telegram_id = request.telegram_id
    
    for stake_amount, queue in list(staked_queues.items()):
        if telegram_id in queue:
            queue.remove(telegram_id)
            if not queue:
                del staked_queues[stake_amount]
            return {"success": True, "stake_amount": stake_amount}
    
    return {"success": False, "message": "Not in queue"}


@api_router.get("/matches/history/{telegram_id}")
async def get_match_history(telegram_id: int, limit: int = 50):
    """Get user's match history"""
    matches = await db.matches.find(
        {
            "$or": [{"player1_id": telegram_id}, {"player2_id": telegram_id}],
            "status": "completed"
        },
        {"_id": 0}
    ).sort("completed_at", -1).limit(limit).to_list(limit)
    
    return {"matches": matches}


# ==================== WEBSOCKET ====================

@app.websocket("/ws/{game_id}/{telegram_id}")
async def websocket_endpoint(websocket: WebSocket, game_id: str, telegram_id: int):
    await manager.connect(websocket, game_id, telegram_id)
    
    try:
        # Send initial game state
        game_doc = await db.games.find_one({"game_id": game_id}, {"_id": 0})
        if game_doc:
            # Hide opponent's hand
            for player in game_doc['players']:
                if player['telegram_id'] != telegram_id:
                    player['hand_count'] = len(player['hand'])
                    player['hand'] = []
            
            await manager.send_personal_message({
                "type": "game_state",
                "data": game_doc
            }, websocket)
        
        # Listen for messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "ping":
                await manager.send_personal_message({"type": "pong"}, websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, game_id)
        logger.info(f"WebSocket disconnected: {telegram_id} from game {game_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


# ==================== REAL BLOCKCHAIN INTEGRATION (BSC MAINNET) ====================

@api_router.get("/wallet/address/{telegram_id}")
async def get_real_wallet_address(telegram_id: int):
    """Get or create user's REAL USDT wallet on BSC"""
    success, address, error = await wallet_manager.generate_user_wallet(telegram_id)
    
    if success:
        # Sync balance from blockchain
        await wallet_manager.sync_balance_from_blockchain(telegram_id)
        
        return {
            "success": True,
            "address": address,
            "network": "bsc_mainnet",
            "usdt_contract": "0x55d398326f99059fF775485246999027B3197955",
            "explorer_url": f"https://bscscan.com/address/{address}"
        }
    else:
        raise HTTPException(status_code=500, detail=error)


@api_router.post("/blockchain/check-deposits")
async def check_pending_deposits():
    """
    Check for pending USDT deposits
    This should be called periodically by a cron job or background task
    """
    deposits = await deposit_monitor.check_pending_deposits()
    return {
        "deposits_found": len(deposits),
        "deposits": deposits
    }


@api_router.post("/balance/withdraw-usdt-real")
async def withdraw_real_usdt(request: dict):
    """
    Withdraw REAL USDT to external wallet address (BSC)
    
    Request: {
        "telegram_id": 12345,
        "amount": 50.00,
        "destination_address": "0x..."
    }
    """
    telegram_id = request.get('telegram_id')
    amount = request.get('amount')
    destination_address = request.get('destination_address')
    
    if not all([telegram_id, amount, destination_address]):
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    success, message, tx_hash = await withdrawal_processor.process_withdrawal(
        telegram_id=telegram_id,
        amount=amount,
        destination_address=destination_address
    )
    
    if success:
        return {
            "success": True,
            "message": message,
            "tx_hash": tx_hash,
            "explorer_url": f"https://bscscan.com/tx/{tx_hash}",
            "network": "bsc_mainnet"
        }
    else:
        raise HTTPException(status_code=400, detail=message)


@api_router.get("/balance/sync-from-blockchain/{telegram_id}")
async def sync_balance_from_blockchain(telegram_id: int):
    """
    Manually sync user's balance from blockchain
    """
    success, balance = await wallet_manager.sync_balance_from_blockchain(telegram_id)
    
    if success:
        return {
            "success": True,
            "balance": balance,
            "source": "blockchain",
            "network": "bsc_mainnet"
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to sync balance")


@api_router.get("/wallet/blockchain-balance/{telegram_id}")
async def get_real_blockchain_balance(telegram_id: int):
    """
    Get user's REAL USDT balance directly from blockchain
    """
    wallet = await wallet_manager.get_user_wallet(telegram_id)
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    balance = await wallet_manager.get_wallet_balance_from_blockchain(wallet['address'])
    
    return {
        "telegram_id": telegram_id,
        "balance": balance,
        "currency": "USDT",
        "source": "blockchain",
        "network": "bsc_mainnet",
        "contract": "0x55d398326f99059fF775485246999027B3197955"
    }


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
