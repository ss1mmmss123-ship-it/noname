# Telegram Bot Setup

## 1. Creează botul

1. Deschide Telegram și caută `@BotFather`
2. Rulează `/newbot`
3. Salvează tokenul primit

## 2. Configurează Web App

1. În BotFather rulează `/newapp`
2. Selectează botul
3. Setează **Web App URL** la un URL HTTPS public al frontend-ului, ex:
   - `https://your-frontend-domain.com`

> Pentru producție Telegram, `localhost` nu este suficient; folosește URL public HTTPS.

## 3. Configurează backend-ul

În `backend/.env`:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
CORS_ORIGINS=https://your-frontend-domain.com
```

Pornește backend-ul:

```bash
cd backend
uvicorn server:app --host 0.0.0.0 --port 8000
```

## 4. Configurează frontend-ul

În `frontend/.env`:

```env
REACT_APP_BACKEND_URL=https://your-backend-domain.com
```

## 5. Verificare

- Deschide botul
- Rulează `/start`
- Apasă butonul Web App
- Verifică faptul că utilizatorul se autentifică prin `POST /api/auth/telegram`
