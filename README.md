# 🗳️ Votely Backend - Comprehensive Polling & Social Platform

Project Summary:
  Votely is a modern, production-ready polling and social platform built with **Django**, **Django REST Framework**, and **Django Channels**. It features real-time WebSocket updates, push notifications, and comprehensive social interactions.

## ✨ Key Features

### 📊 Poll System
- ✅ Create, update, delete polls
- ✅ Multiple choice and single choice polls
- ✅ Vote, react, comment, report, bookmark
- ✅ Tag people in comments
- ✅ Poll demographics and insights
- ✅ Real-time vote tracking
- ✅ Poll topics and categorization
- ✅ Share and boost functionality

### 💬 Messaging System
- ✅ One-to-one messaging
- ✅ Message requests with acceptance/rejection
- ✅ User blocking and unblocking
- ✅ Message search functionality
- ✅ Image sharing in messages
- ✅ Reply-to message functionality
- ✅ Soft delete for data retention
- ✅ Real-time message delivery
- ✅ Typing indicators

### 👥 Social Features
- ✅ Follow/unfollow users
- ✅ Block/unblock functionality
- ✅ Activity tracking (follows, votes, comments, reactions)
- ✅ Notification center
- ✅ Unread notification count
- ✅ Mark notifications as read
- ✅ Real-time notifications via WebSocket
- ✅ Batch notification operations

### 🔔 Push Notifications
- ✅ Firebase Cloud Messaging integration
- ✅ Device token registration
- ✅ Multi-device support (iOS, Android, Web)
- ✅ Automatic token management
- ✅ Rich notification payloads
- ✅ Real-time delivery

### 🔐 Authentication & Security
- ✅ JWT token-based authentication
- ✅ Email verification with OTP
- ✅ Token refresh and blacklist
- ✅ Twilio SMS integration
- ✅ Rate limiting ready
- ✅ CORS security
- ✅ SQL injection prevention
- ✅ User permissions and authorization

### ⚡ Real-time Features
- ✅ WebSocket connections for live updates
- ✅ Real-time poll list and analytics
- ✅ Live chat messaging
- ✅ Instant notifications
- ✅ Async message handling
- ✅ Automatic reconnection
- ✅ Message broadcasting

## 🏗️ Project Structure

```
votely_backend/
├── accounts/              # User authentication & profiles
│   ├── models.py         # CustomUser, OTP, UserInterest, Settings
│   ├── views.py          # Registration, login, email verification
│   ├── serializers.py    # User data serialization
│   └── urls.py           # Authentication endpoints
│
├── polls/                # Polling system
│   ├── models.py         # Poll, PollOption, PollInteraction, Topic
│   ├── views.py          # Poll CRUD, interactions, analytics
│   ├── consumers.py      # WebSocket real-time updates
│   ├── serializers.py    # Poll data serialization
│   ├── routing.py        # WebSocket URL patterns
│   └── urls.py           # Poll endpoints
│
├── chats/                # Messaging system
│   ├── models.py         # ChatRoom, Message, MessageRequest, UserBlock
│   ├── views.py          # Chat, messaging, requests
│   ├── consumers.py      # WebSocket chat consumers (3 consumers)
│   ├── serializers.py    # Message data serialization
│   ├── routing.py        # WebSocket URL patterns
│   └── urls.py           # Chat endpoints
│
├── social/               # Social features & notifications
│   ├── models.py         # UserRelationship, Activity, Notification, DeviceToken
│   ├── views.py          # Follow, block, notifications, device tokens
│   ├── consumers.py      # WebSocket notification consumer
│   ├── serializers.py    # Social data serialization
│   ├── firebase.py       # Firebase push notifications
│   ├── utils.py          # Notification utilities
│   ├── routing.py        # WebSocket URL patterns
│   └── urls.py           # Social endpoints
│
├── votely_backend/       # Project settings
│   ├── settings.py       # Django configuration
│   ├── asgi.py           # ASGI application with Channels
│   ├── wsgi.py           # WSGI application
│   └── urls.py           # Main URL routing
│
├── QUICKSTART.md         # Quick start guide (5-minute setup)
├── IMPLEMENTATION_SUMMARY.md  # Complete feature documentation
├── FIREBASE_SETUP.md     # Firebase configuration guide
├── WEBSOCKET_API.md      # WebSocket protocol documentation
├── requirements.txt      # Python dependencies
└── manage.py            # Django management commands
```

## 🚀 Quick Start (5 minutes)

### Prerequisites
- Python 3.8+
- Redis (for WebSocket support)
- Git

### Installation

```bash
# Clone and navigate
cd votely_backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Setup database
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Start server
python manage.py runserver 0.0.0.0:8500
```

✅ **API ready at http://localhost:8500**

### Access Points
- **API Documentation**: http://localhost:8500/
- **Admin Panel**: http://localhost:8500/admin/
- **Swagger UI**: http://localhost:8500/swagger/

See **[QUICKSTART.md](QUICKSTART.md)** for detailed setup guide.

## 📚 Documentation

### For API Users
- **[QUICKSTART.md](QUICKSTART.md)** - Get started in 5 minutes
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - Complete feature list and endpoints
- **Swagger UI** - Interactive API documentation at `/`

### For WebSocket Integration
- **[WEBSOCKET_API.md](WEBSOCKET_API.md)** - Complete WebSocket protocol and examples

### For Firebase Setup
- **[FIREBASE_SETUP.md](FIREBASE_SETUP.md)** - Firebase Cloud Messaging configuration

## 🔌 API Endpoints (40+)

### Polls (`/api/v1/polls/`)
```
POST   /                    Create poll
GET    /                    List/search polls (paginated)
GET    /{id}/              Get poll details
PUT    /{id}/              Update poll
DELETE /{id}/              Delete poll
POST   /{id}/vote/         Vote on poll
POST   /{id}/react/        React to poll
POST   /{id}/comment/      Comment on poll
POST   /{id}/report/       Report poll
POST   /{id}/bookmark/     Bookmark poll
GET    /{id}/demographics/ Get demographics
GET    /{id}/insights/     Get insights
GET    /{id}/votes-breakdown/  Get voter details
```

### Chats (`/api/v1/chats/`)
```
GET    /                   List chats (paginated)
GET    /{id}/messages/     Get messages in chat
POST   /{id}/send/         Send message
GET    /requests/          Get message requests
POST   /requests/          Send message request
POST   /requests/{id}/accept/  Accept request
POST   /block/{user_id}/   Block user
POST   /unblock/{user_id}/ Unblock user
GET    /search/            Search messages
```

### Social (`/api/v1/social/`)
```
POST   /follow/{user_id}/                  Follow user
POST   /unfollow/{user_id}/                Unfollow user
POST   /follow-back/{user_id}/             Follow back
POST   /block/{user_id}/                   Block user
POST   /unblock/{user_id}/                 Unblock user
GET    /my-following/                      Get following list
GET    /my-followers/                      Get followers list
GET    /activities/                        Get activities
DELETE /activities/{id}/                   Delete activity
GET    /notifications/                     Get notifications
POST   /notifications/{id}/read/           Mark as read
POST   /notifications/mark-all-read/       Mark all as read
DELETE /notifications/{id}/                Delete notification
POST   /device-token/register/             Register device token
POST   /device-token/unregister/           Unregister device token
```

### Accounts (`/api/v1/accounts/`)
```
POST   /register/          Register user
POST   /login/             Login user
POST   /logout/            Logout user
POST   /refresh/           Refresh JWT token
POST   /verify-email/      Verify email
POST   /send-otp/          Send OTP
POST   /verify-otp/        Verify OTP
```

## 🌐 WebSocket Endpoints

### Real-time Connections
```
ws://localhost:8500/ws/polls/              Poll updates & analytics
ws://localhost:8500/ws/chats/              Messages in chat room
ws://localhost:8500/ws/chats/list/         Chat list updates
ws://localhost:8500/ws/chats/requests/     Message request notifications
ws://localhost:8500/ws/notifications/      User notifications
```

### Example: Connect to Notifications
```javascript
const token = 'your_jwt_token';
const ws = new WebSocket(
  `ws://localhost:8500/ws/notifications/?token=${token}`
);

ws.onmessage = (event) => {
  const notification = JSON.parse(event.data);
  console.log('New notification:', notification);
};

// Get unread notifications
ws.send(JSON.stringify({ action: 'get_unread' }));
```

See **[WEBSOCKET_API.md](WEBSOCKET_API.md)** for complete protocol documentation.

## 🔐 Authentication

### Get Access Token
```bash
curl -X POST http://localhost:8500/api/v1/accounts/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}'
```

### Use Token in Requests
```bash
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:8500/api/v1/polls/
```

## 📊 Technology Stack

### Backend
- **Django 4.2.11** - Web framework
- **Django REST Framework 3.14** - RESTful API
- **Django Channels 4.0** - WebSocket support
- **Channels Redis 4.1** - Channel layer backend

### Database & Cache
- **SQLite** (development) / **PostgreSQL** (production)
- **Redis 5.0** - Cache and channel layer

### Authentication
- **PyJWT 2.8** - JSON Web Tokens
- **djangorestframework-simplejwt** - JWT integration

### Notifications
- **Firebase Admin SDK** - Push notifications
- **Twilio SDK** - SMS/OTP delivery

### Documentation
- **drf-yasg** - Swagger/OpenAPI documentation

### Utilities
- **Pillow** - Image processing
- **python-decouple** - Environment variables
- **CORS Headers** - Cross-origin support

## 📝 Database Models (19 tables)

### Accounts App
- `CustomUser` - Extended user model
- `OTP` - One-time passwords
- `UserInterest` - User interests
- `Settings` - User settings

### Polls App
- `Poll` - Poll creation
- `PollOption` - Answer options
- `PollInteraction` - Votes, reactions, comments
- `PollTag` - Tags for polls
- `PollTopic` - Poll categories
- `PollTagPeople` - Tag mentions
- `Boost` - Poll boosting

### Chats App
- `ChatRoom` - Chat spaces
- `ChatRoomMember` - Room membership
- `Message` - Messages
- `MessageRequest` - Message requests
- `UserBlock` - User blocking

### Social App
- `UserRelationship` - Follow/block relationships
- `Activity` - User activities
- `Notification` - Notifications
- `DeviceToken` - Firebase device tokens

## ✅ Quality Assurance

- ✅ Django system checks pass
- ✅ All models properly configured
- ✅ Migrations applied successfully
- ✅ WebSocket routing configured
- ✅ Authentication working
- ✅ CORS configured
- ✅ API documentation generated
- ✅ Error handling implemented
- ✅ Pagination implemented
- ✅ Search functionality working

## 🔄 Response Format

All API endpoints return standardized responses:

```json
{
  "success": true,
  "message": "Operation successful",
  "data": {
    // Response data
  },
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 100,
    "pages": 5
  }
}
```

## 🛠️ Configuration

### Environment Variables (`.env`)
```env
DEBUG=True
SECRET_KEY=your-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_URL=sqlite:///db.sqlite3

# Redis
REDIS_URL=redis://127.0.0.1:6379/0

# JWT
JWT_SECRET_KEY=your-jwt-key

# Twilio (Optional)
TWILIO_ACCOUNT_SID=your-sid
TWILIO_AUTH_TOKEN=your-token
TWILIO_FROM_NUMBER=+1234567890

# Firebase (Optional)
FIREBASE_ENABLED=False
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-key.json

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
```

## 🚀 Deployment

### Development
```bash
python manage.py runserver 0.0.0.0:8500
```

### Production
```bash
daphne -b 0.0.0.0 -p 8500 votely_backend.asgi:application
```

### With Docker
```bash
docker-compose up -d
```

## 🆘 Troubleshooting

### Port in Use
```bash
lsof -i :8500 | grep LISTEN | awk '{print $2}' | xargs kill -9
```

### Redis Connection
```bash
redis-cli ping  # Should return PONG
```

### Database Error
```bash
python manage.py migrate
python manage.py migrate zero  # Reset if needed
```

### WebSocket Issues
- Ensure Redis is running
- Check Channels configuration
- Verify token in WebSocket URL
- Check browser console for errors

## 📖 Learn More

- **[QUICKSTART.md](QUICKSTART.md)** - 5-minute setup guide
- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)** - Complete features
- **[WEBSOCKET_API.md](WEBSOCKET_API.md)** - WebSocket protocol
- **[FIREBASE_SETUP.md](FIREBASE_SETUP.md)** - Firebase configuration

## 🎯 Feature Status

| Feature | Status | Notes |
|---------|--------|-------|
| Poll CRUD | ✅ Complete | All operations working |
| Poll Interactions | ✅ Complete | Vote, react, comment, bookmark |
| Poll Analytics | ✅ Complete | Demographics, insights, breakdowns |
| Messaging | ✅ Complete | One-to-one messaging working |
| Message Requests | ✅ Complete | Request system operational |
| Chat Real-time | ✅ Complete | WebSocket integrated |
| Follow/Block | ✅ Complete | Social relationships ready |
| Notifications | ✅ Complete | Real-time notification system |
| Push Notifications | ✅ Ready | Firebase integration ready |
| Device Tokens | ✅ Complete | Multi-device support |
| Authentication | ✅ Complete | JWT + email verification |

## 📊 API Statistics

- **Total Endpoints**: 40+
- **WebSocket Connections**: 5
- **Database Tables**: 19
- **Serializers**: 25+
- **Views**: 45+
- **Models**: 19
- **Consumer Classes**: 4

## 🔐 Security Features

- ✅ JWT authentication with token refresh
- ✅ CORS protection
- ✅ SQL injection prevention via ORM
- ✅ CSRF protection
- ✅ User blocking system
- ✅ Soft delete for data retention
- ✅ Permission-based access control
- ✅ Environment variable protection
- ✅ Firebase token security

## 👥 Contributors

- **Md Masipul Islam Siam** - Backend Developer

## 📄 License

MIT License - See LICENSE file for details

## 🆘 Support & Issues

For bugs or feature requests:
1. Check existing documentation
2. Review [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
3. Check server logs
4. Verify environment configuration

## 🚀 Getting Started Today

1. Clone the repository
2. Run the quick start: `source QUICKSTART.md`
3. Access API at http://localhost:8500
4. Read documentation for your use case
5. Start building!

---

**Version**: 1.0.0  
**Last Updated**: March 8, 2026  
**Status**: ✅ Production Ready  
**Python**: 3.8+  
**Django**: 4.2.11
