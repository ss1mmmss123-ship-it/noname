# Durak Telegram Mini App (Independent Edition)

Aplicație full-stack independentă (fără SDK/servicii externe), compusă din:
- **Frontend React** (Telegram WebApp)
- **Backend FastAPI**
- **MongoDB**
- **Integrare blockchain opțională** (Web3, fără servicii externe)

## Structura proiectului

```text
noname/
├── backend/
│   ├── server.py
│   ├── game_logic.py
│   ├── models.py
│   ├── balance_manager.py
│   ├── websocket_manager.py
│   ├── telegram_auth.py
│   ├── blockchain_integration.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.js
│   │   ├── components/
│   │   ├── hooks/
│   │   └── lib/
│   ├── public/
│   ├── package.json
│   ├── craco.config.js
│   └── .env.example
├── TELEGRAM_BOT_SETUP.md
└── backend_test.py
```

## Cerințe

- Python 3.10+
- Node.js 18+ / Yarn 1.x
- MongoDB local sau Atlas

## Rulare locală

### 1) Backend (FastAPI)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```

### 2) Frontend (React)

```bash
cd frontend
cp .env.example .env
yarn install
yarn start
```

Frontend: `http://localhost:3000`  
Backend API: `http://localhost:8000/api`

## Variabile de mediu

### Backend (`backend/.env`)

- `MONGO_URL`
- `DB_NAME`
- `CORS_ORIGINS`
- `TELEGRAM_BOT_TOKEN`

### Frontend (`frontend/.env`)

- `REACT_APP_BACKEND_URL=http://localhost:8000`

## Integrare blockchain (opțional)

Există integrare blockchain Web3 în `backend/blockchain_integration.py`.

Activezi cu:
- `BLOCKCHAIN_ENABLED=true`
- `BLOCKCHAIN_RPC_URL=<rpc-url>`
- `USDT_CONTRACT_ADDRESS=<contract>`
- `CHAIN_ID=<chain-id>`
- `WALLET_ENCRYPTION_KEY=<secret>`

Dacă `BLOCKCHAIN_ENABLED=false`, aplicația rulează doar cu balans intern.

## Endpoints principale

- `POST /api/auth/telegram`
- `GET /api/balance/{telegram_id}`
- `POST /api/balance/deposit`
- `POST /api/balance/withdraw`
- `POST /api/matchmaking/join`
- `GET /api/matchmaking/status/{telegram_id}`

### Endpoints blockchain (doar dacă e activ)

- `GET /api/wallet/address/{telegram_id}`
- `POST /api/blockchain/check-deposits`
- `POST /api/balance/withdraw-usdt-real`
- `GET /api/balance/sync-from-blockchain/{telegram_id}`
- `GET /api/wallet/blockchain-balance/{telegram_id}`

## Telegram setup

Vezi `TELEGRAM_BOT_SETUP.md`.
