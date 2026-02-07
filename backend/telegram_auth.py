import hashlib
import hmac
from typing import Optional
from urllib.parse import parse_qs
import os

def validate_telegram_init_data(init_data: str, bot_token: str) -> bool:
    """Validate Telegram WebApp initData
    
    For development/testing, if no bot_token is set, we'll allow any telegram_id.
    In production, this MUST validate against real bot token.
    """
    # Development mode - skip validation if no bot token
    if not bot_token or bot_token == "YOUR_BOT_TOKEN_HERE":
        return True
    
    try:
        parsed = parse_qs(init_data)
        hash_value = parsed.get('hash', [''])[0]
        
        # Remove hash from data
        data_check_string_parts = []
        for key, values in sorted(parsed.items()):
            if key != 'hash':
                for value in values:
                    data_check_string_parts.append(f"{key}={value}")
        
        data_check_string = "\n".join(data_check_string_parts)
        
        # Create secret key
        secret_key = hmac.new(
            "WebAppData".encode(),
            bot_token.encode(),
            hashlib.sha256
        ).digest()
        
        # Calculate hash
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return calculated_hash == hash_value
    except Exception:
        return False

def get_bot_token() -> str:
    """Get bot token from environment"""
    return os.environ.get('TELEGRAM_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
