# Telegram Bot Setup Instructions

## Quick Start Guide

Follow these steps to set up your Telegram bot and enable the Durak Mini App:

## Step 1: Create Your Bot

1. Open Telegram
2. Search for **@BotFather** (official Telegram bot)
3. Send the command: `/newbot`
4. Follow the prompts:
   - **Bot name**: Choose a display name (e.g., "Durak Card Game")
   - **Bot username**: Choose a unique username ending in "bot" (e.g., "DurakPvPBot")
5. **Save your Bot Token!** It looks like:
   ```
   123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   ```

## Step 2: Create Web App

1. Send the command: `/newapp` to BotFather
2. Select your bot from the list
3. Fill in the details:

   **Title**: `Durak Card Game`
   
   **Description**:
   ```
   Play the classic Russian card game Durak! 
   Compete against real players in this strategic 2-player card game. 
   Avoid being the last player with cards - don't be the Durak (fool)!
   ```
   
   **Photo**: Upload a 640x360 PNG image (game icon/screenshot)
   
   **Demo GIF/Video**: (Optional) Upload a short gameplay demo
   
   **Web App URL**: Your frontend URL
   ```
   https://durak-pvp-game.preview.emergentagent.com
   ```
   
   **Short name**: `durak` (used in direct links)

4. BotFather will confirm creation

## Step 3: Configure Backend

1. Add your bot token to the backend environment:

```bash
# Edit the backend .env file
cd /app/backend
echo 'TELEGRAM_BOT_TOKEN=your_bot_token_here' >> .env
```

2. Restart the backend:

```bash
sudo supervisorctl restart backend
```

## Step 4: Test Your Bot

1. Open your bot in Telegram
2. Send `/start`
3. You should see a message with a button to open the Web App
4. Click the button to launch the game!

## Optional: Customize Bot

### Set Bot Description

```
/setdescription
```
Then enter:
```
🃏 Durak - The Classic Card Game

Play the traditional Russian card game against real opponents! Avoid being the last player with cards.

🎮 2-Player PvP
🎲 Authentic Rules
🏆 Track Your Stats

Tap the button below to start playing!
```

### Set About Text

```
/setabouttext
```
Then enter:
```
Play Durak card game in Telegram! Classic rules, real opponents, fun gameplay.
```

### Set Bot Picture

```
/setuserpic
```
Upload a square profile picture (512x512 recommended)

### Set Commands

```
/setcommands
```
Then enter:
```
start - Start the bot and play Durak
help - Show game rules
stats - View your statistics
```

## Bot Commands Implementation

You can create a simple bot script to handle commands. Here's a basic example:

### Create Bot Script (Optional)

Create `/app/telegram_bot/bot.js`:

```javascript
require('dotenv').config();
const { Telegraf } = require('telegraf');

const bot = new Telegraf(process.env.TELEGRAM_BOT_TOKEN);

// Start command - show Web App button
bot.command('start', (ctx) => {
  ctx.reply(
    '🃏 Welcome to Durak Card Game!\n\n' +
    'Play the classic Russian card game against real players.\n\n' +
    'Tap the button below to start playing!',
    {
      reply_markup: {
        inline_keyboard: [
          [
            {
              text: '🎮 Play Durak',
              web_app: { url: 'https://durak-pvp-game.preview.emergentagent.com' }
            }
          ],
          [
            { text: '📚 How to Play', callback_data: 'rules' },
            { text: '🏆 My Stats', callback_data: 'stats' }
          ]
        ]
      }
    }
  );
});

// Help command
bot.command('help', (ctx) => {
  ctx.reply(
    '🃏 *Durak Game Rules*\n\n' +
    '*Objective:* Don\'t be the last player with cards!\n\n' +
    '*Setup:*\n' +
    '• 36-card deck (6-Ace)\n' +
    '• 6 cards per player\n' +
    '• Trump suit determined\n\n' +
    '*Gameplay:*\n' +
    '• Attacker plays card\n' +
    '• Defender must beat it\n' +
    '• Use higher same suit or trump\n\n' +
    '*Winning:* First to run out of cards wins!',
    { parse_mode: 'Markdown' }
  );
});

// Stats callback
bot.action('stats', (ctx) => {
  ctx.answerCbQuery();
  ctx.reply(
    'View your stats in the game!',
    {
      reply_markup: {
        inline_keyboard: [
          [
            {
              text: '🎮 Open Game',
              web_app: { url: 'https://durak-pvp-game.preview.emergentagent.com' }
            }
          ]
        ]
      }
    }
  );
});

// Rules callback
bot.action('rules', (ctx) => {
  ctx.answerCbQuery();
  bot.telegram.sendMessage(
    ctx.chat.id,
    '🃏 *How to Play Durak*\n\n' +
    '*Card Ranking:*\n' +
    '6 < 7 < 8 < 9 < 10 < J < Q < K < A\n\n' +
    '*Trump Cards:* Beat all non-trump cards\n\n' +
    '*Attack:* Play a card\n' +
    '*Defend:* Beat with higher same suit or trump\n' +
    '*Take:* Take cards if can\'t defend\n' +
    '*Pass:* After successful defense\n\n' +
    'The "Durak" (fool) is the last player with cards!',
    { parse_mode: 'Markdown' }
  );
});

bot.launch();

console.log('Bot is running...');

// Enable graceful stop
process.once('SIGINT', () => bot.stop('SIGINT'));
process.once('SIGTERM', () => bot.stop('SIGTERM'));
```

### Install Bot Dependencies (if using bot script)

```bash
mkdir -p /app/telegram_bot
cd /app/telegram_bot
npm init -y
npm install telegraf dotenv
```

### Run Bot (Optional)

```bash
cd /app/telegram_bot
node bot.js
```

## Testing Checklist

- [ ] Bot responds to `/start`
- [ ] Web App button appears
- [ ] Clicking button opens the game
- [ ] Game loads in Telegram WebApp viewer
- [ ] User authentication works
- [ ] Matchmaking functions
- [ ] Gameplay is smooth

## Troubleshooting

### Bot doesn't respond
- Check bot token is correct
- Verify bot script is running (if using)
- Send `/start` to the bot

### Web App doesn't open
- Verify URL is correct and HTTPS
- Check URL is set in BotFather
- Try clearing Telegram cache

### Authentication fails
- Check `TELEGRAM_BOT_TOKEN` in backend `.env`
- Restart backend after adding token
- Check backend logs for errors

## Production Tips

1. **Use a process manager** for bot script (PM2, systemd)
2. **Enable rate limiting** to prevent spam
3. **Add error handling** and logging
4. **Monitor bot uptime**
5. **Set up webhook** instead of polling (for production)

## Webhook Setup (Advanced)

For production, use webhooks instead of polling:

```javascript
// Set webhook
bot.telegram.setWebhook('https://your-backend.com/api/telegram-webhook');

// Handle webhook in FastAPI backend
app.post('/api/telegram-webhook', async (req, res) => {
  await bot.handleUpdate(req.body);
  res.sendStatus(200);
});
```

## Resources

- [Telegram Bot API](https://core.telegram.org/bots/api)
- [Telegram WebApps](https://core.telegram.org/bots/webapps)
- [BotFather Commands](https://core.telegram.org/bots#6-botfather)
- [Telegraf Documentation](https://telegraf.js.org/)

---

**Your bot is ready! Start playing Durak in Telegram! 🃏**
