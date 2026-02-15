"""Optional blockchain integration (BSC/USDT) for local-independent deployment.

This module contains ONLY standard Web3 integration. No external platform SDK/services.
Enable with BLOCKCHAIN_ENABLED=true in backend/.env.
"""

from __future__ import annotations

import base64
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from dotenv import load_dotenv
from eth_account import Account
from web3 import Web3
from web3.middleware import geth_poa_middleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

logger = logging.getLogger(__name__)

BLOCKCHAIN_ENABLED = os.environ.get("BLOCKCHAIN_ENABLED", "false").lower() == "true"
BLOCKCHAIN_RPC_URL = os.environ.get("BLOCKCHAIN_RPC_URL", "")
USDT_CONTRACT_ADDRESS = os.environ.get(
    "USDT_CONTRACT_ADDRESS", "0x55d398326f99059fF775485246999027B3197955"
)
CHAIN_ID = int(os.environ.get("CHAIN_ID", "56"))
MIN_CONFIRMATIONS = int(os.environ.get("MIN_CONFIRMATIONS", "1"))
WALLET_ENCRYPTION_KEY = os.environ.get(
    "WALLET_ENCRYPTION_KEY", "change-me-use-a-random-fernet-compatible-key"
)

USDT_ABI = json.loads(
    '[{"constant":true,"inputs":[{"name":"who","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},'
    '{"constant":false,"inputs":[{"name":"to","type":"address"},{"name":"value","type":"uint256"}],"name":"transfer","outputs":[{"name":"","type":"bool"}],"type":"function"},'
    '{"anonymous":false,"inputs":[{"indexed":true,"name":"from","type":"address"},{"indexed":true,"name":"to","type":"address"},{"indexed":false,"name":"value","type":"uint256"}],"name":"Transfer","type":"event"}]'
)

web3: Optional[Web3] = None
usdt_contract = None


def _safe_encryption_key() -> bytes:
    raw = WALLET_ENCRYPTION_KEY.encode("utf-8")
    return base64.urlsafe_b64encode(raw.ljust(32, b"0")[:32])


def encrypt_private_key(private_key: str) -> str:
    from cryptography.fernet import Fernet

    return Fernet(_safe_encryption_key()).encrypt(private_key.encode()).decode()


def decrypt_private_key(encrypted_key: str) -> str:
    from cryptography.fernet import Fernet

    return Fernet(_safe_encryption_key()).decrypt(encrypted_key.encode()).decode()


class BlockchainWalletManager:
    def __init__(self, db):
        self.db = db

    async def generate_user_wallet(self, telegram_id: int) -> Tuple[bool, str, Optional[str]]:
        try:
            existing_wallet = await self.db.wallets.find_one({"telegram_id": telegram_id}, {"_id": 0})
            if existing_wallet:
                return True, existing_wallet["address"], None

            account = Account.create()
            address = account.address
            private_key = account.key.hex()

            await self.db.wallets.insert_one(
                {
                    "telegram_id": telegram_id,
                    "address": address,
                    "private_key_encrypted": encrypt_private_key(private_key),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "network": "bsc_mainnet",
                    "usdt_contract": USDT_CONTRACT_ADDRESS,
                }
            )
            return True, address, None
        except Exception as e:  # noqa: BLE001
            logger.error("wallet generation failed: %s", e)
            return False, "", str(e)

    async def get_user_wallet(self, telegram_id: int) -> Optional[Dict]:
        return await self.db.wallets.find_one({"telegram_id": telegram_id}, {"_id": 0})

    async def get_wallet_balance_from_blockchain(self, address: str) -> float:
        if not usdt_contract:
            return 0.0
        try:
            balance_wei = usdt_contract.functions.balanceOf(Web3.to_checksum_address(address)).call()
            return float(balance_wei) / 1e18
        except Exception as e:  # noqa: BLE001
            logger.error("failed to read wallet balance: %s", e)
            return 0.0

    async def sync_balance_from_blockchain(self, telegram_id: int) -> Tuple[bool, float]:
        wallet = await self.get_user_wallet(telegram_id)
        if not wallet:
            return False, 0.0

        chain_balance = await self.get_wallet_balance_from_blockchain(wallet["address"])
        await self.db.users.update_one({"telegram_id": telegram_id}, {"$set": {"balance": chain_balance}})
        return True, chain_balance


class DepositMonitor:
    def __init__(self, db, balance_mgr):
        self.db = db
        self.balance_mgr = balance_mgr

    async def check_pending_deposits(self) -> List[Dict]:
        if not web3 or not usdt_contract:
            return []

        latest_block = web3.eth.block_number
        wallets = await self.db.wallets.find({}, {"_id": 0}).to_list(1000)
        deposits_found = []

        for wallet in wallets:
            address = wallet["address"]
            telegram_id = wallet["telegram_id"]
            last_block = wallet.get("last_processed_block", max(0, latest_block - 1000))

            transfer_filter = usdt_contract.events.Transfer.create_filter(
                from_block=last_block,
                to_block="latest",
                argument_filters={"to": Web3.to_checksum_address(address)},
            )

            for event in transfer_filter.get_all_entries():
                tx_hash = event["transactionHash"].hex()
                if await self.db.transactions.find_one({"game_id": tx_hash}):
                    continue

                amount = float(event["args"]["value"]) / 1e18
                confirmations = latest_block - event["blockNumber"]
                if confirmations < MIN_CONFIRMATIONS:
                    continue

                success, _, _ = await self.balance_mgr.deposit(
                    telegram_id=telegram_id,
                    amount=amount,
                    description=f"USDT deposit (TX: {tx_hash[:10]}...)",
                )
                if success:
                    await self.db.wallets.update_one(
                        {"telegram_id": telegram_id}, {"$set": {"last_processed_block": event["blockNumber"]}}
                    )
                    deposits_found.append(
                        {
                            "telegram_id": telegram_id,
                            "amount": amount,
                            "tx_hash": tx_hash,
                            "confirmations": confirmations,
                        }
                    )

        return deposits_found


class WithdrawalProcessor:
    def __init__(self, db, balance_mgr):
        self.db = db
        self.balance_mgr = balance_mgr

    async def process_withdrawal(
        self, telegram_id: int, amount: float, destination_address: str
    ) -> Tuple[bool, str, Optional[str]]:
        if not web3 or not usdt_contract:
            return False, "Blockchain integration is disabled", None

        user_balance = await self.balance_mgr.get_balance(telegram_id)
        if user_balance < amount:
            return False, "Insufficient balance", None

        wallet = await self.db.wallets.find_one({"telegram_id": telegram_id}, {"_id": 0})
        if not wallet:
            return False, "Wallet not found", None

        try:
            private_key = decrypt_private_key(wallet["private_key_encrypted"])
            account = Account.from_key(private_key)

            tx = usdt_contract.functions.transfer(
                Web3.to_checksum_address(destination_address), int(amount * 1e18)
            ).build_transaction(
                {
                    "from": account.address,
                    "nonce": web3.eth.get_transaction_count(account.address),
                    "gas": 100000,
                    "gasPrice": web3.eth.gas_price,
                    "chainId": CHAIN_ID,
                }
            )
            signed = web3.eth.account.sign_transaction(tx, private_key)
            tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction).hex()

            success, message, _ = await self.balance_mgr.withdraw(telegram_id, amount)
            if not success:
                return False, message, None

            await self.db.withdrawals.insert_one(
                {
                    "telegram_id": telegram_id,
                    "amount": amount,
                    "destination_address": destination_address,
                    "tx_hash": tx_hash,
                    "status": "pending",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            return True, "Withdrawal processing", tx_hash
        except Exception as e:  # noqa: BLE001
            logger.error("withdrawal failed: %s", e)
            return False, str(e), None


wallet_manager = None
deposit_monitor = None
withdrawal_processor = None


def initialize_blockchain_services(db, balance_mgr) -> bool:
    """Initialize blockchain services if BLOCKCHAIN_ENABLED=true and RPC is valid."""
    global web3, usdt_contract, wallet_manager, deposit_monitor, withdrawal_processor

    if not BLOCKCHAIN_ENABLED:
        logger.info("Blockchain integration disabled (BLOCKCHAIN_ENABLED=false)")
        return False

    if not BLOCKCHAIN_RPC_URL:
        logger.warning("BLOCKCHAIN_ENABLED=true but BLOCKCHAIN_RPC_URL is empty")
        return False

    try:
        web3 = Web3(Web3.HTTPProvider(BLOCKCHAIN_RPC_URL, request_kwargs={"timeout": 10}))
        web3.middleware_onion.inject(geth_poa_middleware, layer=0)
        if not web3.is_connected():
            logger.warning("Could not connect to blockchain RPC")
            return False

        usdt_contract = web3.eth.contract(
            address=Web3.to_checksum_address(USDT_CONTRACT_ADDRESS), abi=USDT_ABI
        )

        wallet_manager = BlockchainWalletManager(db)
        deposit_monitor = DepositMonitor(db, balance_mgr)
        withdrawal_processor = WithdrawalProcessor(db, balance_mgr)
        logger.info("Blockchain integration enabled")
        return True
    except Exception as e:  # noqa: BLE001
        logger.error("Blockchain init failed: %s", e)
        return False
