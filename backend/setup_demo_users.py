#!/usr/bin/env python3
"""
Demo Users Setup Script
========================

Creates 3 demo users (Alice, Bob, Carol) with initial balances
for testing multi-user functionality.

Usage:
    python setup_demo_users.py
"""

import asyncio
import sys
sys.path.append('/app/backend')

from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

DEMO_USERS = [
    {
        "telegram_id": 111,
        "username": "alice_demo",
        "first_name": "Alice",
        "last_name": "Player",
        "photo_url": None,
        "balance": 100.00,
        "games_played": 0,
        "games_won": 0,
        "games_lost": 0
    },
    {
        "telegram_id": 222,
        "username": "bob_demo",
        "first_name": "Bob",
        "last_name": "Player",
        "photo_url": None,
        "balance": 50.00,
        "games_played": 0,
        "games_won": 0,
        "games_lost": 0
    },
    {
        "telegram_id": 333,
        "username": "carol_demo",
        "first_name": "Carol",
        "last_name": "Player",
        "photo_url": None,
        "balance": 75.00,
        "games_played": 0,
        "games_won": 0,
        "games_lost": 0
    }
]


async def setup_demo_users():
    """Create or update demo users with initial balances"""
    print("🚀 Setting up demo users...")
    print("-" * 50)
    
    for user_data in DEMO_USERS:
        telegram_id = user_data['telegram_id']
        
        # Check if user exists
        existing = await db.users.find_one({"telegram_id": telegram_id})
        
        if existing:
            # Update balance
            await db.users.update_one(
                {"telegram_id": telegram_id},
                {"$set": {"balance": user_data['balance']}}
            )
            print(f"✅ Updated {user_data['first_name']} (ID: {telegram_id}) - Balance: ${user_data['balance']} USDT")
        else:
            # Create new user
            from datetime import datetime, timezone
            user_data['created_at'] = datetime.now(timezone.utc).isoformat()
            await db.users.insert_one(user_data)
            print(f"✅ Created {user_data['first_name']} (ID: {telegram_id}) - Balance: ${user_data['balance']} USDT")
    
    print("-" * 50)
    print("✅ Demo users setup complete!")
    print("\nTest Instructions:")
    print("1. Login as Alice: telegram_id=111 (Balance: $100)")
    print("2. Login as Bob: telegram_id=222 (Balance: $50)")
    print("3. Login as Carol: telegram_id=333 (Balance: $75)")
    print("\nExample API calls:")
    print("  - Get Alice's balance: GET /api/balance/111")
    print("  - Alice deposits $50: POST /api/balance/deposit {telegram_id: 111, amount: 50}")
    print("  - View Alice's transactions: GET /api/balance/history/111")
    print("\nFrontend testing:")
    print("  - Change telegram_id in App.js to test different users")
    print("  - Each user has separate balance, transactions, and match history")
    
    client.close()


if __name__ == "__main__":
    asyncio.run(setup_demo_users())
