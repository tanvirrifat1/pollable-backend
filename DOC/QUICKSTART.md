# Votely Backend - Quick Start Guide

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- Redis (for WebSocket support)
- Git
- Virtual environment (venv)

### System Requirements
- RAM: 2GB minimum (4GB recommended)
- Storage: 1GB
- Network: For Twilio SMS and Firebase (optional)

## 📦 Installation (5 minutes)

### 1. Clone Repository
```bash
cd /home/backend/siam/polling_app
git clone <repository-url> votely_backend
cd votely_backend
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
Create `.env` file in project root:
```env
# Core
DJANGO_SETTINGS_MODULE=votely_backend.settings
SECRET_KEY=your-super-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (default: SQLite for dev)
# DATABASE_URL=sqlite:///db.sqlite3
# For PostgreSQL: DATABASE_URL=postgresql://user:password@localhost:5432/votely

# Redis
REDIS_URL=redis://127.0.0.1:6379/0

# JWT
JWT_SECRET_KEY=your-jwt-secret-key

# Twilio (Optional - for SMS)
TWILIO_ENABLED=False
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_FROM_NUMBER=+1234567890

# Firebase (Optional - for push notifications)
FIREBASE_ENABLED=False
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-key.json

# Email
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173

# Server
SERVER_PORT=8500
```

### 5. Database Setup
```bash
# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser (admin account)
python manage.py createsuperuser
# Email: admin@votely.com
# Password: (enter a strong password)
```

### 6. Run Development Server
```bash
# Start Redis (in separate terminal)
redis-server

# Start Django server
python manage.py runserver 0.0.0.0:8500
```

✅ Server ready at http://localhost:8500

## 🔐 Authentication (10 minutes)

### 1. User Registration
```bash
curl -X POST http://localhost:8500/api/v1/accounts/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "johndoe",
    "password": "SecurePassword123!",
    "password2": "SecurePassword123!"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "User registered successfully. Check email for OTP.",
  "data": {
    "user_id": "uuid",
    "email": "user@example.com",
    "username": "johndoe"
  }
}
```

### 2. Verify OTP
```bash
curl -X POST http://localhost:8500/api/v1/accounts/verify-otp/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "otp": "123456"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Email verified successfully",
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }
}
```

### 3. Login
```bash
curl -X POST http://localhost:8500/api/v1/accounts/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword123!"
  }'
```

**Response:**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }
}
```

### 4. Using Token
Add token to requests:
```bash
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:8500/api/v1/polls/
```

## 📊 Using the API (Quick Examples)

### Create a Poll
```bash
curl -X POST http://localhost:8500/api/v1/polls/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Favorite Programming Language?",
    "description": "Choose your favorite language",
    "poll_type": "single_choice",
    "duration": 3600,
    "options": [
      {"text": "Python"},
      {"text": "JavaScript"},
      {"text": "Go"},
      {"text": "Rust"}
    ]
  }'
```

### Vote on a Poll
```bash
curl -X POST http://localhost:8500/api/v1/polls/{poll_id}/vote/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "option_id": "{option_uuid}"
  }'
```

### Send a Message
```bash
curl -X POST http://localhost:8500/api/v1/chats/{room_id}/send/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello!",
    "message_type": "text"
  }'
```

### Follow a User
```bash
curl -X POST http://localhost:8500/api/v1/social/follow/{user_id}/ \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Notifications
```bash
curl -X GET http://localhost:8500/api/v1/social/notifications/ \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🌐 WebSocket (Real-time)

### Connect to Notifications
```javascript
const token = 'YOUR_JWT_TOKEN';
const ws = new WebSocket(
  `ws://localhost:8500/ws/notifications/?token=${token}`
);

// Connection established
ws.onopen = () => {
  console.log('Connected to notifications');
  
  // Request unread notifications
  ws.send(JSON.stringify({
    action: 'get_unread'
  }));
};

// Receive notifications
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Notification:', data);
};

// Handle errors
ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

// Disconnection
ws.onclose = () => {
  console.log('Disconnected');
};
```

### Real-time Chat
```javascript
const chatWs = new WebSocket(
  `ws://localhost:8500/ws/chats/?token=${token}`
);

chatWs.send(JSON.stringify({
  action: 'chat_message',
  data: {
    room_id: 'room-uuid',
    message: 'Hello!',
    message_type: 'text'
  }
}));
```

## 📚 API Documentation

Open Swagger UI in browser:
```
http://localhost:8500/
```

All endpoints documented with:
- Request/response examples
- Parameter descriptions
- Error codes
- Authentication requirements

## 🧪 Testing API with Postman

1. **Import Collection**
   - Download from: `/postman-collection.json` (create if needed)
   - Import into Postman

2. **Set Environment Variables**
   - `base_url`: http://localhost:8500
   - `token`: Your JWT token
   - `user_id`: Your user ID

3. **Test Endpoints**
   - Polls: Create, Read, Vote, Comment
   - Chats: Send message, Start chat
   - Social: Follow, Get notifications
   - Accounts: Register, Login, Verify

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Kill process on port 8500
lsof -i :8500 | grep LISTEN | awk '{print $2}' | xargs kill -9
```

### Redis Connection Error
```bash
# Check Redis status
redis-cli ping
# Expected: PONG

# Start Redis if needed
redis-server
```

### Database Error
```bash
# Reset database
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

### Static Files Missing
```bash
python manage.py collectstatic --noinput
```

### Migration Issues
```bash
# Show migrations
python manage.py showmigrations

# Rollback to zero
python manage.py migrate zero

# Reapply
python manage.py migrate
```

## 📱 Mobile Integration

### Register Device Token for Push Notifications
```bash
curl -X POST http://localhost:8500/api/v1/social/device-token/register/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "token": "firebase_device_token_here",
    "device_type": "ios",
    "device_name": "iPhone 12"
  }'
```

## 🚨 Important Notes

1. **Always use HTTPS in production** (WSS for WebSocket)
2. **Change SECRET_KEY** before deploying
3. **Set DEBUG=False** in production
4. **Use PostgreSQL** instead of SQLite for production
5. **Configure CORS** for your domain
6. **Set up monitoring** and logging
7. **Use environment variables** for sensitive data
8. **Implement rate limiting** for production

## 📖 Documentation

- **API Reference**: http://localhost:8500/
- **WebSocket API**: See `WEBSOCKET_API.md`
- **Firebase Setup**: See `FIREBASE_SETUP.md`
- **Implementation Details**: See `IMPLEMENTATION_SUMMARY.md`

## 🤝 Common Workflows

### Workflow 1: Create Poll and Share
1. Register user
2. Create poll with options
3. Share poll link
4. Users vote
5. Check analytics

### Workflow 2: Start Chat Conversation
1. Register users
2. Send message request
3. Accept request
4. Start messaging
5. Real-time chat updates

### Workflow 3: Follow and Notifications
1. Follow user
2. Create poll or post
3. Followers notified
4. Check notification center
5. React to notifications

## 💡 Tips & Best Practices

1. **Use pagination** for large datasets
2. **Query with filters** to reduce data
3. **Close WebSocket** when not needed
4. **Cache token locally** on client
5. **Implement retry logic** for failed requests
6. **Monitor server logs** for errors
7. **Test with production data** before deploying
8. **Use API versioning** for compatibility

## 🆘 Getting Help

### Check Project Files
- `settings.py` - Configuration
- `models.py` - Database schemas
- `views.py` - API endpoints
- `serializers.py` - Data validation
- `consumers.py` - WebSocket handlers

### Server Logs
```bash
# View logs
tail -f logs/django.log

# Or check console output
# Look for errors in terminal where server runs
```

### Database Query
```bash
python manage.py shell
>>> from accounts.models import CustomUser
>>> CustomUser.objects.all().count()
```

## 🎓 Next Steps

1. ✅ Set up development environment
2. ✅ Understand API structure
3. ✅ Test basic endpoints
4. ✅ Explore WebSocket features
5. ⏳ Build frontend integration
6. ⏳ Set up Firebase for production
7. ⏳ Deploy to production server

---

**Version**: 1.0.0
**Last Updated**: March 8, 2026
**Status**: Ready to Use ✅
