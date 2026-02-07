# Durak Telegram Mini App

A full-stack web application for the classic Russian card game "Durak" designed as a Telegram Mini App.

## 🎮 Game Features

- **2-Player PvP**: Real-time matchmaking and gameplay
- **Authentic Durak Rules**: Standard 36-card deck with proper game logic
- **Elegant UI**: Classic card table design with emerald felt and gold accents
- **Player Statistics**: Track wins, losses, and win rate
- **Mobile-First**: Optimized for Telegram mobile experience
- **Server-Side Validation**: Anti-cheat measures with backend game state authority

## 🛠️ Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **MongoDB** - NoSQL database for users and games
- **Motor** - Async MongoDB driver
- **Pydantic** - Data validation

### Frontend
- **React 19** - UI framework
- **Tailwind CSS** - Styling
- **Framer Motion** - Animations
- **Telegram WebApp SDK** - Telegram integration
- **Axios** - HTTP client
- **Sonner** - Toast notifications

### Telegram Bot
- Instructions provided for bot setup
- WebApp button integration

## 📱 Telegram Mini App Setup

### Step 1: Create Telegram Bot

1. Open Telegram and search for [@BotFather](https://t.me/BotFather)
2. Send `/newbot` command
3. Follow the prompts:
   - Choose a name (e.g., "Durak Game")
   - Choose a username (e.g., "DurakPvPBot")
4. Save your **Bot Token** - you'll need this!

### Step 2: Configure Web App

1. Send `/newapp` to BotFather
2. Select your bot
3. Provide:
   - **Title**: Durak Card Game
   - **Description**: Play the classic Russian card game Durak with friends!
   - **Photo**: Upload a 640x360 PNG game icon
   - **Demo GIF**: (Optional) Upload a game demo
   - **Web App URL**: Your deployed frontend URL
     ```
     https://durak-pvp-game.preview.emergentagent.com
     ```

### Step 3: Add Bot Token to Backend

1. Edit `/app/backend/.env`:
   ```bash
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   ```

2. Restart the backend:
   ```bash
   sudo supervisorctl restart backend
   ```

### Step 4: Test Your Mini App

1. Open your bot in Telegram
2. Send `/start` command
3. Click the "Play Durak" button that appears
4. The game should open in Telegram's WebApp viewer

## 📦 MongoDB Atlas Setup

### Create Free Cluster

1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Sign up or log in
3. Click "Build a Database"
4. Choose **FREE** tier (M0)
5. Select a cloud provider and region close to your users
6. Name your cluster (e.g., "DurakGame")

### Configure Access

1. **Database Access**:
   - Go to "Database Access" in left menu
   - Click "Add New Database User"
   - Choose "Password" authentication
   - Create username and secure password
   - Set privileges to "Read and write to any database"

2. **Network Access**:
   - Go to "Network Access" in left menu
   - Click "Add IP Address"
   - Click "Allow Access from Anywhere" (for development)
   - For production, add your server's IP

### Get Connection String

1. Go to "Database" in left menu
2. Click "Connect" on your cluster
3. Choose "Connect your application"
4. Copy the connection string:
   ```
   mongodb+srv://username:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```
5. Replace `<password>` with your actual password
6. Replace `username` if needed

### Update Backend Configuration

1. Edit `/app/backend/.env`:
   ```bash
   MONGO_URL="mongodb+srv://username:password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
   DB_NAME="durak_game"
   ```

2. Restart backend:
   ```bash
   sudo supervisorctl restart backend
   ```

## 🚀 Local Development

### Prerequisites
- Python 3.9+
- Node.js 16+
- MongoDB (local or Atlas)

### Backend Setup

```bash
cd /app/backend

# Install dependencies
pip install -r requirements.txt

# Configure .env file
# Edit .env with your MongoDB URL and bot token

# Backend runs automatically via supervisor
# Check status: sudo supervisorctl status backend
# View logs: tail -f /var/log/supervisor/backend.*.log
```

### Frontend Setup

```bash
cd /app/frontend

# Install dependencies
yarn install

# Frontend runs automatically via supervisor
# Check status: sudo supervisorctl status frontend
# View logs: tail -f /var/log/supervisor/frontend.*.log
```

## 🎮 Game Rules

### Objective
Avoid being the last player with cards. The last player is the "Durak" (fool).

### Setup
- 36-card deck (6 through Ace, all suits)
- Each player gets 6 cards
- Bottom card determines trump suit

### Gameplay
1. **Attack**: Play a card to attack
2. **Defend**: Beat attack card with higher same suit or trump
3. **Take**: If can't defend, take all cards
4. **Pass**: After successful defense, attacker can pass

### Card Ranking
6 < 7 < 8 < 9 < 10 < J < Q < K < A

Trump cards beat all non-trump cards.

### Winning
First player to run out of cards (when deck is empty) wins!

## 📚 API Endpoints

### Authentication
- `POST /api/auth/telegram` - Authenticate Telegram user

### Matchmaking
- `POST /api/matchmaking/join` - Join matchmaking queue
- `GET /api/matchmaking/status/{telegram_id}` - Check matchmaking status
- `POST /api/matchmaking/leave` - Leave queue

### Game
- `GET /api/game/{game_id}` - Get game state
- `POST /api/game/{game_id}/attack` - Play attack card
- `POST /api/game/{game_id}/defend` - Play defense card
- `POST /api/game/{game_id}/take` - Take cards from table
- `POST /api/game/{game_id}/pass` - Pass turn

### Statistics
- `GET /api/stats/{telegram_id}` - Get user statistics

## 🗄️ Database Schema

### Users Collection
```json
{
  "telegram_id": 123456789,
  "username": "player1",
  "first_name": "John",
  "last_name": "Doe",
  "photo_url": "https://...",
  "games_played": 10,
  "games_won": 6,
  "games_lost": 4,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Games Collection
```json
{
  "game_id": "uuid",
  "players": [
    {
      "telegram_id": 123456789,
      "username": "player1",
      "first_name": "John",
      "hand": [{"suit": "hearts", "rank": "A"}],
      "is_attacker": true
    }
  ],
  "deck": [{"suit": "spades", "rank": "K"}],
  "trump_card": {"suit": "diamonds", "rank": "7"},
  "trump_suit": "diamonds",
  "table": [
    {
      "attack_card": {"suit": "hearts", "rank": "9"},
      "defense_card": {"suit": "hearts", "rank": "K"}
    }
  ],
  "state": "in_progress",
  "current_turn": 0,
  "waiting_for_defense": false,
  "winner_id": null,
  "loser_id": null,
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:10:00Z"
}
```

## 🔒 Security Features

- Server-side game state authority
- Telegram initData validation (production)
- Hidden opponent hands in API responses
- Move validation on backend
- Anti-cheat measures

## 🎨 Design System

### Theme: "The Emerald Room"
- **Primary**: Deep emerald green (#064E3B)
- **Secondary**: Antique gold (#B45309)
- **Accent**: Crimson (#9F1239)
- **Background**: Dark forest (#022C22)

### Typography
- **Headings**: Playfair Display (serif)
- **Body**: Manrope (sans-serif)

### Features
- Felt texture overlay
- Card lift animations
- Smooth transitions
- Mobile-first responsive design

## 🛡️ Troubleshooting

### Backend not starting
```bash
# Check logs
tail -n 100 /var/log/supervisor/backend.err.log

# Restart backend
sudo supervisorctl restart backend
```

### Frontend not loading
```bash
# Check logs
tail -n 100 /var/log/supervisor/frontend.err.log

# Restart frontend
sudo supervisorctl restart frontend
```

### MongoDB connection issues
- Verify connection string in `/app/backend/.env`
- Check Network Access whitelist in MongoDB Atlas
- Ensure password doesn't contain special characters (or URL encode them)

### Telegram WebApp not opening
- Verify Web App URL in BotFather is correct
- Check that frontend is accessible via HTTPS
- Clear Telegram cache and try again

## 🚀 Deployment

The app is already configured for deployment on Emergent platform:

- **Frontend URL**: `https://durak-pvp-game.preview.emergentagent.com`
- **Backend URL**: Automatically routed via `/api` prefix
- **MongoDB**: Use MongoDB Atlas connection string

### Production Checklist

- [ ] Set up MongoDB Atlas cluster
- [ ] Update `MONGO_URL` in backend `.env`
- [ ] Create Telegram bot with BotFather
- [ ] Configure Web App URL in BotFather
- [ ] Add bot token to backend `.env`
- [ ] Test end-to-end gameplay
- [ ] Monitor logs for errors

## 🎯 Roadmap

### Future Enhancements
- [ ] WebSocket for real-time updates (instead of polling)
- [ ] Spectator mode
- [ ] Game history and replays
- [ ] Achievements and badges
- [ ] Leaderboard
- [ ] Friend challenges
- [ ] Sound effects toggle
- [ ] Multiple game modes
- [ ] Tournaments
- [ ] In-game chat

### Monetization (Placeholder)
- Coins system integration ready
- Paid matches framework
- Ad placement positions defined

## 📝 License

MIT License - Feel free to use and modify

## 👥 Support

For issues or questions:
- Check troubleshooting section
- Review MongoDB Atlas setup
- Verify Telegram bot configuration
- Check backend/frontend logs

---

**Built with ♥️ as a Telegram Mini App**

**Game On! 🎲**
