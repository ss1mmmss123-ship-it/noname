# QuickNode & Real USDT Integration Guide

## 🎯 Current System Status

**What's Working Now:**
- ✅ Multi-user system (separate balances per telegram_id)
- ✅ Simulated USDT deposits/withdrawals
- ✅ All UI shows "USDT" branding
- ✅ Staking with 10% commission
- ✅ Transaction logging per user
- ✅ Match history per user
- ✅ WebSocket real-time gameplay

**What's Ready for Blockchain:**
- ✅ Wallet generation placeholder
- ✅ QuickNode webhook placeholder
- ✅ Withdrawal processing placeholder
- ✅ All infrastructure coded, commented, documented

---

## 🔌 How to Enable Real USDT

### Step 1: Install Dependencies

```bash
cd /app/backend
pip install web3==6.15.1
pip freeze > requirements.txt
```

### Step 2: Get QuickNode Account

1. Go to [https://www.quicknode.com/](https://www.quicknode.com/)
2. Create account (free trial available)
3. Create endpoint:
   - **Network**: Ethereum Mainnet (or Polygon, BSC)
   - **Plan**: Choose based on traffic
4. Copy your **HTTP Provider URL**:
   ```
   https://your-endpoint.quicknode.pro/abc123xyz
   ```

### Step 3: Set Environment Variables

Add to `/app/backend/.env`:

```bash
# QuickNode Configuration
QUICKNODE_URL=https://your-endpoint.quicknode.pro/abc123xyz
USDT_CONTRACT_ADDRESS=0xdac17f958d2ee523a2206206994597c13d831ec7
WALLET_ENCRYPTION_KEY=your-secure-32-byte-key-here

# Security
PRIVATE_KEY_SALT=your-random-salt-here
```

### Step 4: Uncomment Web3 Code

In `/app/backend/blockchain_integration.py`:

1. **Uncomment imports:**
```python
from web3 import Web3
from eth_account import Account
```

2. **Uncomment Web3 initialization:**
```python
web3 = Web3(Web3.HTTPProvider(QUICKNODE_URL))
```

3. **Uncomment blockchain functions:**
   - `generate_user_wallet()` - Real wallet generation
   - `verify_transaction()` - Blockchain verification
   - `process_withdrawal()` - Send USDT transactions

### Step 5: Configure QuickNode Webhook

1. Go to QuickNode dashboard
2. **Create Webhook**:
   - **URL**: `https://your-app.com/api/webhook/quicknode/usdt-deposit`
   - **Network**: Ethereum Mainnet
   - **Event**: Token Transfer
   - **Contract**: `0xdac17f958d2ee523a2206206994597c13d831ec7` (USDT)
   - **Confirmations**: 12 blocks minimum
3. **Test webhook** with sample transaction

### Step 6: Restart Backend

```bash
sudo supervisorctl restart backend
```

---

## 📊 How It Works (Real USDT Flow)

### Deposit Flow

```
1. User clicks "Deposit" in app
   ↓
2. Backend generates wallet address for user
   GET /api/wallet/address/{telegram_id}
   Returns: "0xABC...123"
   ↓
3. User sends USDT to that address (via MetaMask, Trust Wallet, etc.)
   ↓
4. QuickNode detects USDT transfer
   ↓
5. QuickNode sends webhook to backend
   POST /api/webhook/quicknode/usdt-deposit
   ↓
6. Backend verifies transaction on blockchain
   ↓
7. Backend credits user's balance in database
   ↓
8. WebSocket notifies frontend
   ↓
9. Balance updates in real-time (pulse animation)
```

### Withdrawal Flow

```
1. User clicks "Withdraw" and enters amount + destination
   ↓
2. Frontend sends request
   POST /api/balance/withdraw-usdt
   {
     telegram_id: 111,
     amount: 50.00,
     destination_address: "0xUSER...WALLET"
   }
   ↓
3. Backend validates balance
   ↓
4. Backend signs USDT transfer transaction
   ↓
5. Backend broadcasts transaction to blockchain
   ↓
6. Backend deducts from database balance
   ↓
7. Returns transaction hash to user
   ↓
8. User can track on Etherscan
```

### Stake Flow (Already Working!)

```
1. User selects stake amount (e.g., $10 USDT)
   ↓
2. Backend locks stake (deducts from balance)
   ↓
3. Matchmaking finds opponent with same stake
   ↓
4. Game plays via WebSocket
   ↓
5. Winner determined
   ↓
6. Backend calculates payout:
   - Loser loses $10 (100%)
   - Commission: $1 (10%)
   - Winner gets: $10 + $9 = $19
   ↓
7. Balance updated in database
   ↓
8. Transaction logged
   ↓
9. WebSocket updates both players
```

---

## 🔐 Security Considerations

### Private Key Management

**Current (Demo):**
```python
"private_key_encrypted": "DEMO_KEY_ENCRYPTED"
```

**Production (Required):**
```python
from cryptography.fernet import Fernet

# Generate encryption key (store in environment variable)
encryption_key = Fernet.generate_key()

# Encrypt private key
cipher = Fernet(encryption_key)
encrypted_key = cipher.encrypt(private_key.encode())

# Store encrypted key in database
wallet_doc = {
    "private_key_encrypted": encrypted_key.decode()
}
```

**Better: Use AWS KMS or Google Cloud KMS**
- Never store unencrypted private keys
- Use Hardware Security Modules (HSM)
- Implement multi-signature wallets

### Withdrawal Security

**Requirements:**
1. ✅ Email verification (send code)
2. ✅ 2FA authentication
3. ✅ Withdrawal limits (daily/weekly)
4. ✅ Approval queue for large amounts
5. ✅ IP whitelisting
6. ✅ Withdrawal password (separate from login)

### Transaction Verification

**Always verify:**
- ✅ Transaction is confirmed (12+ blocks)
- ✅ Transaction is to correct address
- ✅ Amount matches expected value
- ✅ Transaction hasn't been processed before (prevent double-spend)
- ✅ Gas fees are reasonable

---

## 🧪 Testing Real USDT (Testnet)

### Use Ethereum Goerli Testnet First

1. **Change network in `.env`:**
```bash
QUICKNODE_URL=https://your-goerli-endpoint.quicknode.pro/...
USDT_CONTRACT_ADDRESS=0x... # Goerli testnet USDT
```

2. **Get testnet USDT:**
   - Goerli ETH faucet: https://goerlifaucet.com/
   - Testnet USDT faucet: https://faucet.polygon.technology/

3. **Test full flow:**
   - Generate wallet
   - Send testnet USDT
   - Verify webhook receives notification
   - Check balance updates
   - Test withdrawal
   - Verify transaction on Goerli Etherscan

4. **Only after successful testnet testing → Move to mainnet**

---

## 💰 USDT Contract Details

### Ethereum Mainnet
```
Contract: 0xdac17f958d2ee523a2206206994597c13d831ec7
Decimals: 6
Symbol: USDT
Network: Ethereum
Gas Token: ETH
```

### Polygon (Cheaper Gas Fees)
```
Contract: 0xc2132D05D31c914a87C6611C10748AEb04B58e8F
Decimals: 6
Symbol: USDT
Network: Polygon
Gas Token: MATIC
```

### Binance Smart Chain (Lowest Gas)
```
Contract: 0x55d398326f99059fF775485246999027B3197955
Decimals: 18
Symbol: USDT
Network: BSC
Gas Token: BNB
```

**Recommendation:** Start with **Polygon** for lower gas fees.

---

## 📈 Cost Estimation

### QuickNode Costs
- **Free Tier**: 3M requests/month
- **Build Plan**: $49/month - 50M requests
- **Scale Plan**: $299/month - 300M requests

### Gas Fees (Approximate)
- **Ethereum**: $5-$50 per transaction (high!)
- **Polygon**: $0.01-$0.10 per transaction
- **BSC**: $0.10-$0.50 per transaction

### Recommendations
1. Use **Polygon** or **BSC** for user transactions
2. Batch withdrawals to save gas
3. Charge small withdrawal fee to cover gas
4. Use gas price optimization

---

## 🚀 Deployment Checklist

### Before Launch
- [ ] Security audit of smart contract interactions
- [ ] Penetration testing
- [ ] Load testing (1000+ concurrent users)
- [ ] Private key encryption verified
- [ ] Backup & recovery procedures tested
- [ ] Multi-signature wallet for platform funds
- [ ] Insurance for user funds
- [ ] Legal compliance (KYC/AML if required)
- [ ] Terms of service finalized
- [ ] Customer support system ready

### Monitoring
- [ ] Set up blockchain transaction monitoring
- [ ] Alert on failed transactions
- [ ] Alert on unusual withdrawal patterns
- [ ] Monitor gas prices
- [ ] Track pending transactions
- [ ] Daily balance reconciliation

---

## 🆘 Troubleshooting

### "Transaction not confirming"
**Solution:** Increase gas price or wait longer (Ethereum can take minutes to hours during congestion)

### "Webhook not receiving notifications"
**Solution:** 
1. Check QuickNode webhook configuration
2. Verify endpoint URL is publicly accessible (HTTPS required)
3. Check firewall/security groups
4. Test with QuickNode's webhook tester

### "Balance mismatch between database and blockchain"
**Solution:**
1. Run reconciliation script daily
2. Query blockchain directly for true balance
3. Update database to match blockchain (blockchain is source of truth)

### "Gas fees too high"
**Solution:**
1. Switch to Polygon or BSC
2. Batch transactions
3. Use gas price oracles (https://ethgasstation.info/)
4. Schedule withdrawals during low-traffic times

---

## 📚 Additional Resources

- QuickNode Docs: https://www.quicknode.com/docs
- Web3.py Docs: https://web3py.readthedocs.io/
- Ethereum Gas Tracker: https://etherscan.io/gastracker
- USDT on Etherscan: https://etherscan.io/token/0xdac17f958d2ee523a2206206994597c13d831ec7
- Polygon Gas Tracker: https://polygonscan.com/gastracker

---

## ✅ Summary

**Current System:**
- Fully functional with simulated USDT
- All infrastructure ready for blockchain
- Only need to uncomment code and add API keys

**To Go Live with Real USDT:**
1. Get QuickNode account ($0-$49/month)
2. Install Web3.py (`pip install web3`)
3. Uncomment blockchain code
4. Configure webhook
5. Test on testnet first
6. Deploy security measures
7. Launch! 🚀

**Estimated Time to Real USDT:** 1-2 days of testing after infrastructure setup.
