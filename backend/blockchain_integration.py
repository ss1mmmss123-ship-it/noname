"""
REAL QuickNode Blockchain Integration - BSC Mainnet
=====================================================

This module handles REAL USDT transactions on Binance Smart Chain.
ALL balances are backed by blockchain transactions.
NO demo or simulated logic.

USDT Contract: 0x55d398326f99059fF775485246999027B3197955 (BEP20)
Network: BSC Mainnet
QuickNode: BSC Mainnet endpoint
"""

from typing import Optional, Dict, Tuple, List
import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from web3 import Web3
from web3.middleware import geth_poa_middleware
from eth_account import Account
from cryptography.fernet import Fernet
import base64
import json

logger = logging.getLogger(__name__)

# QuickNode Configuration
QUICKNODE_URL = os.environ.get('QUICKNODE_URL')
USDT_CONTRACT_ADDRESS = os.environ.get('USDT_CONTRACT_ADDRESS', '0x55d398326f99059fF775485246999027B3197955')
MIN_CONFIRMATIONS = int(os.environ.get('MIN_CONFIRMATIONS', 1))
WALLET_ENCRYPTION_KEY = os.environ.get('WALLET_ENCRYPTION_KEY', 'L1VYae2Q5_zPzEts95Qz5y7cNQxGYBk2Lzb_ZORVAyc=')

# Initialize Web3 with timeout
web3 = Web3(Web3.HTTPProvider(QUICKNODE_URL, request_kwargs={'timeout': 10}))
web3.middleware_onion.inject(geth_poa_middleware, layer=0)  # Required for BSC

# USDT ABI (minimal - only what we need)
USDT_ABI = json.loads('[{"constant":true,"inputs":[{"name":"who","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},{"constant":false,"inputs":[{"name":"to","type":"address"},{"name":"value","type":"uint256"}],"name":"transfer","outputs":[{"name":"","type":"bool"}],"type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},{"anonymous":false,"inputs":[{"indexed":true,"name":"from","type":"address"},{"indexed":true,"name":"to","type":"address"},{"indexed":false,"name":"value","type":"uint256"}],"name":"Transfer","type":"event"}]')

# Initialize USDT contract
usdt_contract = web3.eth.contract(address=Web3.to_checksum_address(USDT_CONTRACT_ADDRESS), abi=USDT_ABI)

# Encryption setup - initialize cipher lazily
cipher = None

def get_cipher():
    """Get or initialize cipher"""
    global cipher
    if cipher is None:
        key = WALLET_ENCRYPTION_KEY.encode().ljust(32)[:32]
        cipher = Fernet(base64.urlsafe_b64encode(key))
    return cipher


def encrypt_private_key(private_key: str) -> str:
    """Encrypt private key for storage"""
    return get_cipher().encrypt(private_key.encode()).decode()


def decrypt_private_key(encrypted_key: str) -> str:
    """Decrypt private key for use"""
    return get_cipher().decrypt(encrypted_key.encode()).decode()


class RealBlockchainWalletManager:
    """Manages REAL user wallets on BSC"""
    
    def __init__(self, db):
        self.db = db
        logger.info(f"🔗 Connected to BSC Mainnet via QuickNode")
        logger.info(f"📊 Current block: {web3.eth.block_number}")
        logger.info(f"💰 USDT Contract: {USDT_CONTRACT_ADDRESS}")
    
    async def generate_user_wallet(self, telegram_id: int) -> Tuple[bool, str, Optional[str]]:
        """
        Generate REAL wallet for user on BSC
        Returns: (success, address, error)
        """
        try:
            # Check if wallet already exists
            existing_wallet = await self.db.wallets.find_one(
                {"telegram_id": telegram_id},
                {"_id": 0}
            )
            
            if existing_wallet:
                return True, existing_wallet['address'], None
            
            # Generate REAL wallet
            account = Account.create()
            address = account.address
            private_key = account.key.hex()
            
            # Encrypt private key before storing
            encrypted_key = encrypt_private_key(private_key)
            
            # Store wallet info
            wallet_doc = {
                "telegram_id": telegram_id,
                "address": address,
                "private_key_encrypted": encrypted_key,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "network": "bsc_mainnet",
                "usdt_contract": USDT_CONTRACT_ADDRESS
            }
            
            await self.db.wallets.insert_one(wallet_doc)
            
            logger.info(f"✅ REAL wallet generated for user {telegram_id}: {address}")
            return True, address, None
            
        except Exception as e:
            logger.error(f"❌ Failed to generate wallet: {e}")
            return False, "", str(e)
    
    async def get_user_wallet(self, telegram_id: int) -> Optional[Dict]:
        """Get user's wallet info"""
        wallet = await self.db.wallets.find_one(
            {"telegram_id": telegram_id},
            {"_id": 0}
        )
        return wallet
    
    async def get_wallet_balance_from_blockchain(self, address: str) -> float:
        """
        Get REAL USDT balance from blockchain
        """
        try:
            checksum_address = Web3.to_checksum_address(address)
            balance_wei = usdt_contract.functions.balanceOf(checksum_address).call()
            # USDT has 18 decimals on BSC
            balance = float(balance_wei) / 1e18
            return balance
        except Exception as e:
            logger.error(f"❌ Failed to get blockchain balance: {e}")
            return 0.0
    
    async def sync_balance_from_blockchain(self, telegram_id: int) -> Tuple[bool, float]:
        """
        Sync user's database balance with blockchain balance
        """
        try:
            wallet = await self.get_user_wallet(telegram_id)
            if not wallet:
                return False, 0.0
            
            # Get real balance from blockchain
            blockchain_balance = await self.get_wallet_balance_from_blockchain(wallet['address'])
            
            # Update database balance
            await self.db.users.update_one(
                {"telegram_id": telegram_id},
                {"$set": {"balance": blockchain_balance}}
            )
            
            logger.info(f"🔄 Synced balance for user {telegram_id}: {blockchain_balance} USDT")
            return True, blockchain_balance
            
        except Exception as e:
            logger.error(f"❌ Balance sync failed: {e}")
            return False, 0.0


class RealDepositMonitor:
    """Monitors REAL USDT deposits via QuickNode"""
    
    def __init__(self, db, balance_mgr):
        self.db = db
        self.balance_mgr = balance_mgr
    
    async def check_pending_deposits(self) -> List[Dict]:
        """
        Check for USDT transfers to user wallets
        Should be called periodically (via cron or background task)
        """
        try:
            # Get all user wallets
            wallets = await self.db.wallets.find({}, {"_id": 0}).to_list(1000)
            
            # Get latest block
            latest_block = web3.eth.block_number
            
            deposits_found = []
            
            for wallet in wallets:
                address = wallet['address']
                telegram_id = wallet['telegram_id']
                
                # Get last processed block for this wallet
                last_block = wallet.get('last_processed_block', latest_block - 1000)
                
                # Get Transfer events to this address
                transfer_filter = usdt_contract.events.Transfer.create_filter(
                    from_block=last_block,
                    to_block='latest',
                    argument_filters={'to': Web3.to_checksum_address(address)}
                )
                
                events = transfer_filter.get_all_entries()
                
                for event in events:
                    tx_hash = event['transactionHash'].hex()
                    amount_wei = event['args']['value']
                    amount = float(amount_wei) / 1e18
                    block_number = event['blockNumber']
                    
                    # Check if already processed
                    existing_tx = await self.db.transactions.find_one(
                        {"game_id": tx_hash}  # Using game_id field to store tx_hash
                    )
                    
                    if existing_tx:
                        continue  # Already processed
                    
                    # Verify confirmations
                    confirmations = latest_block - block_number
                    
                    if confirmations >= MIN_CONFIRMATIONS:
                        # Credit user balance
                        success, message, transaction = await self.balance_mgr.deposit(
                            telegram_id=telegram_id,
                            amount=amount,
                            description=f"USDT deposit (TX: {tx_hash[:10]}...)"
                        )
                        
                        if success:
                            # Mark transaction as processed
                            await self.db.wallets.update_one(
                                {"telegram_id": telegram_id},
                                {"$set": {"last_processed_block": block_number}}
                            )
                            
                            deposits_found.append({
                                "telegram_id": telegram_id,
                                "amount": amount,
                                "tx_hash": tx_hash,
                                "confirmations": confirmations
                            })
                            
                            logger.info(f"💰 REAL deposit processed: {amount} USDT to user {telegram_id} (TX: {tx_hash})")
            
            return deposits_found
            
        except Exception as e:
            logger.error(f"❌ Deposit monitoring failed: {e}")
            return []


class RealWithdrawalProcessor:
    """Processes REAL USDT withdrawals on BSC"""
    
    def __init__(self, db, balance_mgr):
        self.db = db
        self.balance_mgr = balance_mgr
        # Platform wallet for gas fees (should be funded with BNB)
        self.platform_wallet_address = os.environ.get('PLATFORM_WALLET_ADDRESS')
        self.platform_wallet_private_key = os.environ.get('PLATFORM_WALLET_PRIVATE_KEY')
    
    async def process_withdrawal(
        self,
        telegram_id: int,
        amount: float,
        destination_address: str
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Process REAL USDT withdrawal to external address
        Returns: (success, message, tx_hash)
        """
        try:
            # Verify user has sufficient balance
            user_balance = await self.balance_mgr.get_balance(telegram_id)
            if user_balance < amount:
                return False, "Insufficient balance", None
            
            # Get user's wallet
            wallet = await self.db.wallets.find_one(
                {"telegram_id": telegram_id},
                {"_id": 0}
            )
            
            if not wallet:
                return False, "Wallet not found", None
            
            # Decrypt private key
            private_key = decrypt_private_key(wallet['private_key_encrypted'])
            account = Account.from_key(private_key)
            
            # Convert amount to wei (18 decimals for USDT on BSC)
            amount_wei = int(amount * 1e18)
            
            # Build transaction
            nonce = web3.eth.get_transaction_count(account.address)
            
            # Get current gas price
            gas_price = web3.eth.gas_price
            
            # Build USDT transfer transaction
            tx = usdt_contract.functions.transfer(
                Web3.to_checksum_address(destination_address),
                amount_wei
            ).build_transaction({
                'from': account.address,
                'nonce': nonce,
                'gas': 100000,  # Typical for BEP20 transfer
                'gasPrice': gas_price,
                'chainId': 56  # BSC Mainnet
            })
            
            # Sign transaction
            signed_tx = web3.eth.account.sign_transaction(tx, private_key)
            
            # Send transaction
            tx_hash = web3.eth.send_raw_transaction(signed_tx.rawTransaction)
            tx_hash_hex = tx_hash.hex()
            
            # Deduct from user balance immediately
            success, message, transaction = await self.balance_mgr.withdraw(
                telegram_id=telegram_id,
                amount=amount
            )
            
            if success:
                # Log withdrawal
                await self.db.withdrawals.insert_one({
                    "telegram_id": telegram_id,
                    "amount": amount,
                    "destination_address": destination_address,
                    "tx_hash": tx_hash_hex,
                    "status": "pending",
                    "created_at": datetime.now(timezone.utc).isoformat()
                })
                
                logger.info(f"💸 REAL withdrawal sent: {amount} USDT from user {telegram_id} (TX: {tx_hash_hex})")
                return True, "Withdrawal processing", tx_hash_hex
            else:
                return False, message, None
                
        except Exception as e:
            logger.error(f"❌ Withdrawal failed: {e}")
            return False, str(e), None


# Initialize services
wallet_manager = None
deposit_monitor = None
withdrawal_processor = None


def initialize_real_blockchain_services(db, balance_mgr):
    """Initialize REAL blockchain services"""
    global wallet_manager, deposit_monitor, withdrawal_processor
    
    # Verify Web3 connection (with retry)
    try:
        is_connected = web3.is_connected()
        if not is_connected:
            logger.warning("⚠️ QuickNode connection not immediately available, will retry on first request")
    except Exception as e:
        logger.warning(f"⚠️ QuickNode connection check failed: {e}, will retry on first request")
    
    wallet_manager = RealBlockchainWalletManager(db)
    deposit_monitor = RealDepositMonitor(db, balance_mgr)
    withdrawal_processor = RealWithdrawalProcessor(db, balance_mgr)
    
    logger.info("✅ REAL blockchain services initialized (BSC Mainnet)")
    logger.info("💰 All balances backed by REAL USDT on-chain")
    logger.info("⚠️  NO demo or simulated logic - PRODUCTION MODE")
