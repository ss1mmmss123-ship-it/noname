from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional, Tuple
import uuid
from datetime import datetime, timezone
from models import Transaction, TransactionType
import logging

logger = logging.getLogger(__name__)

class BalanceManager:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def get_balance(self, telegram_id: int) -> float:
        """Get user's current balance"""
        user = await self.db.users.find_one(
            {"telegram_id": telegram_id},
            {"_id": 0, "balance": 1}
        )
        return user.get("balance", 0.0) if user else 0.0
    
    async def deposit(self, telegram_id: int, amount: float, description: str = "Deposit") -> Tuple[bool, str, Optional[Transaction]]:
        """Add funds to user balance"""
        if amount <= 0:
            return False, "Amount must be positive", None
        
        # Get current balance
        balance_before = await self.get_balance(telegram_id)
        balance_after = balance_before + amount
        
        # Create transaction
        transaction = Transaction(
            transaction_id=str(uuid.uuid4()),
            telegram_id=telegram_id,
            type=TransactionType.DEPOSIT,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            description=description
        )
        
        try:
            # Update balance atomically
            result = await self.db.users.update_one(
                {"telegram_id": telegram_id},
                {"$inc": {"balance": amount}}
            )
            
            if result.modified_count == 0:
                return False, "User not found", None
            
            # Log transaction
            trans_dict = transaction.model_dump()
            trans_dict['created_at'] = trans_dict['created_at'].isoformat()
            await self.db.transactions.insert_one(trans_dict)
            
            logger.info(f"Deposit successful: {telegram_id} +{amount}")
            return True, "Deposit successful", transaction
            
        except Exception as e:
            logger.error(f"Deposit failed: {e}")
            return False, str(e), None
    
    async def withdraw(self, telegram_id: int, amount: float) -> Tuple[bool, str, Optional[Transaction]]:
        """Withdraw funds from user balance"""
        if amount <= 0:
            return False, "Amount must be positive", None
        
        # Check balance
        balance_before = await self.get_balance(telegram_id)
        if balance_before < amount:
            return False, "Insufficient balance", None
        
        balance_after = balance_before - amount
        
        transaction = Transaction(
            transaction_id=str(uuid.uuid4()),
            telegram_id=telegram_id,
            type=TransactionType.WITHDRAW,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            description="Withdrawal"
        )
        
        try:
            # Update balance atomically
            result = await self.db.users.update_one(
                {"telegram_id": telegram_id, "balance": {"$gte": amount}},
                {"$inc": {"balance": -amount}}
            )
            
            if result.modified_count == 0:
                return False, "Insufficient balance or user not found", None
            
            # Log transaction
            trans_dict = transaction.model_dump()
            trans_dict['created_at'] = trans_dict['created_at'].isoformat()
            await self.db.transactions.insert_one(trans_dict)
            
            logger.info(f"Withdrawal successful: {telegram_id} -{amount}")
            return True, "Withdrawal successful", transaction
            
        except Exception as e:
            logger.error(f"Withdrawal failed: {e}")
            return False, str(e), None
    
    async def lock_stake(self, telegram_id: int, amount: float, game_id: str) -> Tuple[bool, str, Optional[Transaction]]:
        """Lock stake amount for a match"""
        if amount <= 0:
            return False, "Stake must be positive", None
        
        balance_before = await self.get_balance(telegram_id)
        if balance_before < amount:
            return False, "Insufficient balance for stake", None
        
        balance_after = balance_before - amount
        
        transaction = Transaction(
            transaction_id=str(uuid.uuid4()),
            telegram_id=telegram_id,
            type=TransactionType.STAKE_IN,
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            game_id=game_id,
            description=f"Stake locked for match {game_id}"
        )
        
        try:
            result = await self.db.users.update_one(
                {"telegram_id": telegram_id, "balance": {"$gte": amount}},
                {"$inc": {"balance": -amount}}
            )
            
            if result.modified_count == 0:
                return False, "Insufficient balance", None
            
            trans_dict = transaction.model_dump()
            trans_dict['created_at'] = trans_dict['created_at'].isoformat()
            await self.db.transactions.insert_one(trans_dict)
            
            logger.info(f"Stake locked: {telegram_id} -{amount} for game {game_id}")
            return True, "Stake locked", transaction
            
        except Exception as e:
            logger.error(f"Lock stake failed: {e}")
            return False, str(e), None
    
    async def process_match_result(self, winner_id: int, loser_id: int, stake_amount: float, game_id: str) -> Tuple[bool, str]:
        """Process match result: take commission and pay winner"""
        try:
            # Calculate payouts
            commission = stake_amount * 0.10  # 10% commission from loser's stake
            winner_prize = stake_amount * 0.90  # 90% of loser's stake
            total_winner_payout = stake_amount + winner_prize  # Own stake + 90% of opponent
            
            # Get balances
            winner_balance_before = await self.get_balance(winner_id)
            winner_balance_after = winner_balance_before + total_winner_payout
            
            # Create winner transaction
            winner_transaction = Transaction(
                transaction_id=str(uuid.uuid4()),
                telegram_id=winner_id,
                type=TransactionType.WIN_PRIZE,
                amount=total_winner_payout,
                balance_before=winner_balance_before,
                balance_after=winner_balance_after,
                game_id=game_id,
                description=f"Won match {game_id} (+{stake_amount} stake +{winner_prize:.2f} prize)"
            )
            
            # Create commission transaction (for logging only, no balance change)
            commission_transaction = Transaction(
                transaction_id=str(uuid.uuid4()),
                telegram_id=loser_id,
                type=TransactionType.COMMISSION,
                amount=commission,
                balance_before=0,
                balance_after=0,
                game_id=game_id,
                description=f"Platform commission (10%) from match {game_id}"
            )
            
            # Update winner balance
            await self.db.users.update_one(
                {"telegram_id": winner_id},
                {"$inc": {"balance": total_winner_payout}}
            )
            
            # Log transactions
            winner_dict = winner_transaction.model_dump()
            winner_dict['created_at'] = winner_dict['created_at'].isoformat()
            await self.db.transactions.insert_one(winner_dict)
            
            commission_dict = commission_transaction.model_dump()
            commission_dict['created_at'] = commission_dict['created_at'].isoformat()
            await self.db.transactions.insert_one(commission_dict)
            
            logger.info(
                f"Match result processed: Winner {winner_id} +{total_winner_payout:.2f}, "
                f"Commission {commission:.2f} from {loser_id}"
            )
            
            return True, "Match result processed"
            
        except Exception as e:
            logger.error(f"Process match result failed: {e}")
            return False, str(e)
    
    async def get_transaction_history(self, telegram_id: int, limit: int = 50) -> list:
        """Get user's transaction history"""
        transactions = await self.db.transactions.find(
            {"telegram_id": telegram_id},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return transactions
