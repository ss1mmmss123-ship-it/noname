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

# Configure logging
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
    
    game.updated_at = datetime.now(timezone.utc)
    
    # Save game
    game_dict = game.model_dump()
    game_dict['updated_at'] = game_dict['updated_at'].isoformat()
    game_dict['created_at'] = game_dict['created_at'].isoformat()
    await db.games.update_one(
        {"game_id": game_id},
        {"$set": game_dict}
    )
    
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
    
    game.updated_at = datetime.now(timezone.utc)
    
    # Save game
    game_dict = game.model_dump()
    game_dict['updated_at'] = game_dict['updated_at'].isoformat()
    game_dict['created_at'] = game_dict['created_at'].isoformat()
    await db.games.update_one(
        {"game_id": game_id},
        {"$set": game_dict}
    )
    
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
