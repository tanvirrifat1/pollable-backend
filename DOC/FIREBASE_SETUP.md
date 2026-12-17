# Firebase Push Notification Setup Guide

## Overview
This guide explains how to set up Firebase Cloud Messaging (FCM) for push notifications in the Votely backend.

## Prerequisites
- Firebase project created on [Firebase Console](https://console.firebase.google.com)
- Firebase Admin SDK credentials
- Python 3.8+
- `firebase-admin` package (add to requirements.txt)

## Step 1: Create Firebase Project

1. Go to [Firebase Console](https://console.firebase.google.com)
2. Click "Create a new project"
3. Enter project name: "Votely" (or your preferred name)
4. Continue through the setup wizard
5. Enable Google Analytics (optional)
6. Create the project

## Step 2: Generate Service Account Key

1. In Firebase Console, go to Project Settings (gear icon)
2. Click "Service Accounts" tab
3. Click "Generate new private key" button
4. Save the JSON file securely (e.g., `firebase-key.json`)
5. **IMPORTANT**: Never commit this file to version control

## Step 3: Configure Environment Variables

Add the following to your `.env` file:

```env
# Firebase Configuration
FIREBASE_ENABLED=True
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-key.json
```

For local development:
```bash
export FIREBASE_CREDENTIALS_PATH=/home/backend/siam/polling_app/votely_backend/firebase-key.json
```

## Step 4: Install Firebase Admin SDK

```bash
pip install firebase-admin
```

Add to `requirements.txt`:
```
firebase-admin>=6.0.0
```

## Step 5: Update Django Settings

The Firebase integration is already configured in `social/firebase.py`. Just ensure your environment variables are set correctly.

## Step 6: Register Device Tokens

### Web Clients

1. Install Firebase SDK in your frontend:
```bash
npm install firebase
```

2. Initialize Firebase in your frontend:
```javascript
import { initializeApp } from 'firebase/app';
import { getMessaging, getToken, onMessage } from 'firebase/messaging';

const firebaseConfig = {
  apiKey: "YOUR_API_KEY",
  authDomain: "YOUR_PROJECT.firebaseapp.com",
  projectId: "YOUR_PROJECT_ID",
  storageBucket: "YOUR_BUCKET",
  messagingSenderId: "YOUR_SENDER_ID",
  appId: "YOUR_APP_ID"
};

const app = initializeApp(firebaseConfig);
const messaging = getMessaging(app);

// Get token
getToken(messaging, { vapidKey: 'YOUR_PUBLIC_KEY' })
  .then(token => {
    // Send this token to backend
    registerDeviceToken(token, 'web');
  });

// Listen for messages
onMessage(messaging, (payload) => {
  console.log('Message received:', payload);
  // Handle notification
});
```

### Mobile Clients (iOS/Android)

Use Flutter Firebase or native Firebase SDKs to get device tokens and send them to the backend.

## Step 7: Device Token Registration API

### Register Device Token

**Endpoint:** `POST /api/v1/social/device-token/register/`

**Request Body:**
```json
{
  "token": "YOUR_DEVICE_TOKEN",
  "device_type": "web",  // or "ios", "android"
  "device_name": "Chrome on MacBook"  // optional
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "device-token-uuid",
    "token": "YOUR_DEVICE_TOKEN",
    "device_type": "web",
    "device_name": "Chrome on MacBook",
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

### Unregister Device Token

**Endpoint:** `POST /api/v1/social/device-token/unregister/`

**Request Body:**
```json
{
  "token": "YOUR_DEVICE_TOKEN"
}
```

## Step 8: Using Notifications in Your App

### Create a Notification

Notifications are automatically created when certain events occur:
- User follows another user
- Someone comments on a poll
- Someone reacts to a poll
- New message received

### Manual Notification Creation

```python
from social.utils import create_notification
from social.firebase import send_push_notification

# Create and send notification
create_notification(
    user=target_user,
    title="New Follow",
    body="John Doe followed you",
    notification_type='follow',
    send_push=True
)
```

### Check Unread Notifications

**Endpoint:** `GET /api/v1/social/notifications/unread-count/`

**Response:**
```json
{
  "success": true,
  "data": {
    "unread_count": 5
  }
}
```

### Get Notifications

**Endpoint:** `GET /api/v1/social/notifications/?page=1&page_size=20&unread_only=false`

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": "notification-uuid",
      "title": "John Doe followed you",
      "body": "Check out their profile",
      "notification_type": "follow",
      "is_read": false,
      "is_deleted": false,
      "activity": {
        "id": "activity-uuid",
        "actor": {
          "id": "user-uuid",
          "username": "johndoe",
          "name": "John Doe",
          "image": "profile-image-url"
        },
        "type": "follow",
        "created_at": "2024-01-15T10:30:00Z"
      },
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 42,
    "pages": 3
  }
}
```

### Mark Notification as Read

**Endpoint:** `POST /api/v1/social/notifications/{notification_id}/read/`

**Response:**
```json
{
  "success": true,
  "message": "Notification marked as read"
}
```

### Mark All as Read

**Endpoint:** `POST /api/v1/social/notifications/mark-all-read/`

**Response:**
```json
{
  "success": true,
  "data": {
    "marked_count": 5
  }
}
```

## Step 9: WebSocket Notifications (Real-time)

Connect to the WebSocket endpoint for real-time notifications:

**WebSocket URL:** `ws://localhost:8500/ws/notifications/`

### WebSocket Actions

#### Get Unread Notifications
```json
{
  "action": "get_unread"
}
```

**Response:**
```json
{
  "type": "unread_notifications",
  "data": [
    { "notification": "data..." }
  ]
}
```

#### Get Latest Notifications
```json
{
  "action": "get_latest",
  "limit": 10
}
```

#### Mark as Read
```json
{
  "action": "mark_as_read",
  "notification_id": "uuid"
}
```

#### Delete Notification
```json
{
  "action": "delete_notification",
  "notification_id": "uuid"
}
```

#### Mark All as Read
```json
{
  "action": "mark_all_as_read"
}
```

### Incoming Messages

#### New Notification
```json
{
  "type": "new_notification",
  "data": {
    "notification": "data..."
  }
}
```

#### Connection Established
```json
{
  "type": "connection_established",
  "message": "Connected to notifications"
}
```

## Step 10: Verify Firebase Setup

Run the following command to test Firebase initialization:

```python
from social.firebase import initialize_firebase
result = initialize_firebase()
print("Firebase initialized:", result)
```

## Troubleshooting

### Firebase Credentials Not Found
- Ensure `FIREBASE_CREDENTIALS_PATH` environment variable is set
- Verify the file path exists and is readable
- Check file permissions: `chmod 600 firebase-key.json`

### Push Notifications Not Sending
- Verify device token is valid: Check DeviceToken table in database
- Check server logs for errors: `docker logs votely_backend` (if using Docker)
- Verify Firebase project has FCM enabled
- Check token expiration: Inactive tokens are automatically deactivated

### WebSocket Connection Issues
- Ensure Redis is running: `redis-cli ping` should return PONG
- Verify ASGI server is running with Channels
- Check WebSocket URL format: `ws://host:port/ws/notifications/`
- Verify authentication middleware is configured

## Environment Variables Reference

```env
# Firebase
FIREBASE_ENABLED=True
FIREBASE_CREDENTIALS_PATH=/path/to/firebase-key.json

# Django Channels
CHANNEL_LAYERS_BACKEND=channels_redis.core.RedisChannelLayer
CHANNEL_LAYERS_CONFIG_HOSTS=[["127.0.0.1", 6379]]

# Database
DATABASE_URL=sqlite:///db.sqlite3  # or PostgreSQL URL

# Secret Key
SECRET_KEY=your-secret-key-here

# Debug Mode
DEBUG=False  # Set to True for development only

# Allowed Hosts
ALLOWED_HOSTS=localhost,127.0.0.1

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8500
```

## Security Considerations

1. **Never commit `firebase-key.json` to version control**
   - Add to `.gitignore`: `firebase-key.json`

2. **Use environment variables for all sensitive data**
   - Do not hardcode credentials in code

3. **Use HTTPS in production**
   - WebSocket should use `wss://` protocol

4. **Validate device tokens regularly**
   - Invalid tokens are automatically deactivated

5. **Implement rate limiting**
   - Prevent notification spam with rate limiting

6. **Use strong JWT tokens**
   - Ensure authentication tokens are properly secured

## Production Deployment

1. Generate Firebase credentials for production
2. Set environment variables on production server
3. Ensure Redis is deployed and accessible
4. Configure HTTPS/WSS
5. Use PostgreSQL instead of SQLite
6. Enable CORS for your production domain
7. Monitor Firebase quota usage
8. Set up log aggregation for debugging

## Additional Resources

- [Firebase Cloud Messaging Documentation](https://firebase.google.com/docs/cloud-messaging)
- [Firebase Admin SDK for Python](https://firebase.google.com/docs/admin/setup)
- [Django Channels Documentation](https://channels.readthedocs.io/)
- [Firebase Console](https://console.firebase.google.com)

## Support

For issues or questions:
1. Check Firebase Console for error messages
2. Review application logs
3. Verify environment configuration
4. Test with curl or Postman
5. Contact development team
