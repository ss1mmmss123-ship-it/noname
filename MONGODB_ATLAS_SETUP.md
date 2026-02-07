# MongoDB Atlas Setup Guide

Complete step-by-step guide to set up MongoDB Atlas for your Durak game.

## Why MongoDB Atlas?

- **Free Tier**: 512MB storage (perfect for starting)
- **Cloud Hosted**: No need to manage servers
- **Reliable**: 99.995% uptime SLA
- **Scalable**: Easy to upgrade as you grow
- **Secure**: Built-in security features

## Step-by-Step Setup

### 1. Create MongoDB Atlas Account

1. Go to [https://www.mongodb.com/cloud/atlas/register](https://www.mongodb.com/cloud/atlas/register)
2. Sign up with:
   - Email and password, OR
   - Google account, OR
   - GitHub account
3. Verify your email address

### 2. Create Your First Cluster

1. After login, you'll see "Create a deployment"
2. Click **"+ Create"** or **"Build a Database"**
3. Choose deployment type:
   - Select **"Shared"** (Free tier)
4. Cloud Provider & Region:
   - **Provider**: AWS, Google Cloud, or Azure (any works)
   - **Region**: Choose closest to your users
     - Europe: `eu-central-1` (Frankfurt)
     - US: `us-east-1` (Virginia)
     - Asia: `ap-southeast-1` (Singapore)
5. Cluster Tier:
   - **M0 Sandbox** (Free Forever)
   - 512 MB Storage
   - Shared RAM
6. Cluster Name:
   - Enter: `DurakGame` or `durak-cluster`
7. Click **"Create Deployment"**

⏱️ Wait 3-5 minutes for cluster creation...

### 3. Set Up Database Access (Create User)

1. You'll see "Security Quickstart"
2. **Create Database User**:
   - **Username**: `durak_admin` (or your choice)
   - **Password**: Click "Autogenerate Secure Password" and **SAVE IT**
     - Or create your own strong password
   - **Built-in Role**: Select "Read and write to any database"
3. Click **"Create User"**

📝 **IMPORTANT**: Save your username and password securely!

### 4. Set Up Network Access

1. Still in Security Quickstart
2. **Add IP Address**:
   - For development: Click **"Add My Current IP Address"**
   - For production: Click **"Allow Access from Anywhere"**
     - This adds `0.0.0.0/0` (all IPs)
     - ⚠️ Make sure your database user has a strong password!
3. Click **"Add Entry"**
4. Click **"Finish and Close"**

### 5. Get Your Connection String

1. Go to **"Database"** in left sidebar
2. Find your cluster (e.g., "DurakGame")
3. Click **"Connect"** button
4. Choose **"Connect your application"**
5. Select:
   - **Driver**: Python
   - **Version**: 3.12 or later
6. Copy the connection string:

```
mongodb+srv://durak_admin:<password>@durakgame.xxxxx.mongodb.net/?retryWrites=true&w=majority
```

### 6. Configure Connection String

1. Replace `<password>` with your actual password
2. Optionally add database name:
   ```
   mongodb+srv://durak_admin:YourPassword123@durakgame.xxxxx.mongodb.net/durak_game?retryWrites=true&w=majority
   ```

Example:
```
mongodb+srv://durak_admin:SuperSecret123!@durakgame.ab12cd.mongodb.net/durak_game?retryWrites=true&w=majority
```

### 7. Update Your Backend

1. Open `/app/backend/.env`
2. Replace the MongoDB connection:

```bash
# Before (local MongoDB)
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"

# After (MongoDB Atlas)
MONGO_URL="mongodb+srv://durak_admin:YourPassword123@durakgame.xxxxx.mongodb.net/?retryWrites=true&w=majority"
DB_NAME="durak_game"
```

3. Save the file

### 8. Restart Backend

```bash
sudo supervisorctl restart backend
```

### 9. Verify Connection

Check backend logs:

```bash
tail -f /var/log/supervisor/backend.*.log
```

You should see no connection errors. If successful, you'll see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

## Testing the Connection

### Test with curl:

```bash
API_URL=$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d '=' -f2)

# Create a test user
curl -X POST "$API_URL/api/auth/telegram" \
  -H "Content-Type: application/json" \
  -d '{
    "telegram_id": 999,
    "username": "testuser",
    "first_name": "Test",
    "last_name": "User",
    "photo_url": null,
    "auth_date": 1234567890,
    "hash": "test"
  }'
```

If successful, you'll see:
```json
{
  "success": true,
  "user": {
    "telegram_id": 999,
    "username": "testuser",
    ...
  }
}
```

### View Your Data in Atlas

1. Go to MongoDB Atlas dashboard
2. Click **"Browse Collections"** on your cluster
3. You should see:
   - Database: `durak_game`
   - Collections: `users`, `games`
4. Click on collections to view data

## Common Issues & Solutions

### Issue 1: Authentication Failed

**Error**: `Authentication failed`

**Solution**:
- Check username and password are correct
- Ensure password doesn't have special characters `@ : /` (or URL encode them)
- Verify user was created in Database Access

### Issue 2: Connection Timeout

**Error**: `connection timeout` or `connection refused`

**Solution**:
- Check Network Access in Atlas
- Add your server's IP address
- Or use `0.0.0.0/0` for development

### Issue 3: Special Characters in Password

If your password contains special characters, URL encode them:

| Character | Encoded |
|-----------|---------|
| @         | %40     |
| :         | %3A     |
| /         | %2F     |
| ?         | %3F     |
| #         | %23     |
| &         | %26     |

Example:
```
Password: Pass@word#123
Encoded:  Pass%40word%23123
```

### Issue 4: Database Not Created

**Issue**: Database/collections don't appear in Atlas

**Solution**:
- Databases and collections are created automatically on first write
- Make a test API call (create user, join matchmaking)
- Refresh Atlas dashboard

## Connection String Formats

### Standard Format (with database)
```
mongodb+srv://username:password@cluster.xxxxx.mongodb.net/durak_game?retryWrites=true&w=majority
```

### Standard Format (without database)
```
mongodb+srv://username:password@cluster.xxxxx.mongodb.net/?retryWrites=true&w=majority
```

Then set `DB_NAME` in `.env`:
```
DB_NAME="durak_game"
```

### With Additional Options
```
mongodb+srv://username:password@cluster.xxxxx.mongodb.net/durak_game?retryWrites=true&w=majority&maxPoolSize=50&connectTimeoutMS=10000
```

## Best Practices

### Security
1. **Strong Passwords**: Use generated passwords (16+ characters)
2. **IP Whitelist**: In production, only allow your server's IP
3. **Separate Users**: Create different users for dev/prod
4. **Rotate Credentials**: Change passwords periodically

### Performance
1. **Indexes**: Atlas creates default indexes
2. **Connection Pooling**: Already configured in backend
3. **Monitor**: Use Atlas monitoring dashboard

### Backup
1. **Free Tier**: No automated backups
2. **Manual Export**: Use `mongodump` if needed
3. **Upgrade**: Paid tiers include automatic backups

## Monitoring Your Database

### Atlas Dashboard

1. **Metrics**: View real-time performance
   - Operations per second
   - Connections
   - Network traffic
2. **Alerts**: Set up email alerts
3. **Logs**: View recent operations

### View Collections

```bash
# From Atlas UI:
Database > Browse Collections

# You'll see:
- users (player profiles)
- games (active and finished games)
```

### Check Data

1. Click on a collection
2. View documents
3. Use filters to search
4. Edit documents manually if needed

## Upgrading Your Cluster

When you need more:

1. **M2** - $9/month - 2GB storage
2. **M5** - $25/month - 5GB storage
3. **M10** - $57/month - 10GB storage + backups

To upgrade:
1. Go to cluster
2. Click "..." menu
3. Select "Edit Configuration"
4. Choose new tier
5. Apply changes

## Alternative: MongoDB Compass

Desktop GUI for MongoDB:

1. Download [MongoDB Compass](https://www.mongodb.com/products/compass)
2. Connect using your connection string
3. Visual interface for:
   - Viewing data
   - Running queries
   - Creating indexes
   - Analyzing performance

## Support Resources

- [MongoDB Atlas Documentation](https://docs.atlas.mongodb.com/)
- [Connection Troubleshooting](https://docs.atlas.mongodb.com/troubleshoot-connection/)
- [MongoDB University](https://university.mongodb.com/) - Free courses
- [Community Forums](https://www.mongodb.com/community/forums/)

## Quick Reference

### Connection String Template
```
mongodb+srv://<username>:<password>@<cluster>.mongodb.net/<database>?retryWrites=true&w=majority
```

### Backend .env Configuration
```bash
MONGO_URL="mongodb+srv://user:pass@cluster.mongodb.net/?retryWrites=true&w=majority"
DB_NAME="durak_game"
CORS_ORIGINS="*"
TELEGRAM_BOT_TOKEN=your_bot_token_here
```

### Restart Command
```bash
sudo supervisorctl restart backend
```

### View Logs
```bash
tail -f /var/log/supervisor/backend.*.log
```

---

**You're all set! Your game now uses MongoDB Atlas! 🎮🚀**
