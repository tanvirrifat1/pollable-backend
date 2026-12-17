# WebSocket API Documentation

## Overview
Votely uses Django Channels with Redis for real-time communication. This document covers all WebSocket endpoints and protocols.

## General WebSocket Protocol

### Connection
```javascript
// JavaScript/Web
const token = localStorage.getItem('access_token');
const ws = new WebSocket(`ws://localhost:8500/ws/notifications/?token=${token}`);

// Connection established
ws.onopen = () => console.log('Connected');

// Receive messages
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Message:', data);
};

// Connection closed
ws.onclose = () => console.log('Disconnected');

// Error handling
ws.onerror = (error) => console.error('WebSocket error:', error);
```

### Message Format
All WebSocket messages follow this format:

```json
{
  "type": "message_type",
  "action": "action_name",
  "data": {
    "key": "value"
  }
}
```

## 1. Polls WebSocket

### Connection URL
```
ws://localhost:8500/ws/polls/
wss://api.votely.com/ws/polls/  (production with SSL)
```

### Authentication
Required JWT token in URL query parameter or cookie:
```
ws://localhost:8500/ws/polls/?token=YOUR_JWT_TOKEN
```

### Available Actions

#### 1.1 Get All Polls
**Send:**
```json
{
  "action": "get_all_polls",
  "data": {
    "page": 1,
    "page_size": 20,
    "filter": "active"
  }
}
```

**Receive:**
```json
{
  "type": "all_polls",
  "data": [
    {
      "id": "poll-uuid",
      "title": "What's your favorite programming language?",
      "description": "Choose from the options below",
      "creator": {
        "id": "user-uuid",
        "username": "johndoe",
        "name": "John Doe",
        "image": "url"
      },
      "options": [
        {"id": "option-uuid", "text": "Python", "vote_count": 45},
        {"id": "option-uuid", "text": "JavaScript", "vote_count": 38}
      ],
      "status": "active",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 150,
    "pages": 8
  }
}
```

#### 1.2 Get My Drafts
**Send:**
```json
{
  "action": "get_my_drafts",
  "data": {
    "page": 1,
    "page_size": 20
  }
}
```

**Receive:**
```json
{
  "type": "my_drafts",
  "data": [
    {
      "id": "poll-uuid",
      "title": "Draft poll...",
      "status": "draft",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {}
}
```

#### 1.3 Get Poll Demographics
**Send:**
```json
{
  "action": "get_poll_demographics",
  "data": {
    "poll_id": "poll-uuid"
  }
}
```

**Receive:**
```json
{
  "type": "demographics",
  "data": {
    "age_groups": {
      "16-24": 35,
      "25-34": 42,
      "35-44": 18,
      "45+": 5
    },
    "gender": {
      "male": 55,
      "female": 44,
      "other": 1
    },
    "location": {
      "US": 60,
      "UK": 15,
      "Canada": 10
    },
    "total_votes": 100
  }
}
```

#### 1.4 Get Poll Insights
**Send:**
```json
{
  "action": "get_insights",
  "data": {
    "poll_id": "poll-uuid"
  }
}
```

**Receive:**
```json
{
  "type": "insights",
  "data": {
    "engagement_rate": 78.5,
    "trending_score": 92,
    "sentiment": {
      "positive": 65,
      "neutral": 25,
      "negative": 10
    },
    "top_comment": "Great poll!",
    "engagement_by_hour": [5, 12, 28, 35, 40, 32, 18]
  }
}
```

#### 1.5 Get Vote Breakdown
**Send:**
```json
{
  "action": "get_vote_breakdown",
  "data": {
    "poll_id": "poll-uuid",
    "page": 1,
    "page_size": 10
  }
}
```

**Receive:**
```json
{
  "type": "vote_breakdown",
  "data": {
    "options": [
      {
        "id": "option-uuid",
        "text": "Python",
        "vote_count": 45,
        "percentage": 45.0,
        "voters": [
          {
            "user_id": "user-uuid",
            "username": "johndoe",
            "image": "url",
            "voted_at": "2024-01-15T10:30:00Z"
          }
        ]
      }
    ],
    "pagination": {"page": 1, "page_size": 10, "total": 45}
  }
}
```

#### 1.6 Get Comment People
**Send:**
```json
{
  "action": "get_comment_people",
  "data": {
    "poll_id": "poll-uuid",
    "page": 1,
    "page_size": 20
  }
}
```

**Receive:**
```json
{
  "type": "comment_people",
  "data": [
    {
      "user_id": "user-uuid",
      "username": "johndoe",
      "name": "John Doe",
      "image": "url",
      "comment": "Great poll!",
      "commented_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {"page": 1, "page_size": 20, "total": 42}
}
```

#### 1.7 Get React People
**Send:**
```json
{
  "action": "get_react_people",
  "data": {
    "poll_id": "poll-uuid",
    "page": 1,
    "page_size": 20
  }
}
```

**Receive:**
```json
{
  "type": "react_people",
  "data": [
    {
      "user_id": "user-uuid",
      "username": "johndoe",
      "name": "John Doe",
      "image": "url",
      "reaction": "👍",
      "reacted_at": "2024-01-15T10:30:00Z"
    }
  ],
  "pagination": {"page": 1, "page_size": 20, "total": 38}
}
```

## 2. Chats WebSocket

### Connection URLs
- Main Chat: `ws://localhost:8500/ws/chats/`
- Chat List: `ws://localhost:8500/ws/chats/list/`
- Message Requests: `ws://localhost:8500/ws/chats/requests/`

### 2.1 Main Chat Consumer (`ws/chats/`)

#### Send Message
**Send:**
```json
{
  "action": "chat_message",
  "data": {
    "room_id": "chatroom-uuid",
    "message": "Hello!",
    "message_type": "text"
  }
}
```

**Broadcast to Room:**
```json
{
  "type": "chat_message",
  "data": {
    "id": "message-uuid",
    "sender": {
      "id": "user-uuid",
      "username": "johndoe",
      "name": "John Doe"
    },
    "message": "Hello!",
    "message_type": "text",
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

#### Send Image
**Send:**
```json
{
  "action": "chat_message",
  "data": {
    "room_id": "chatroom-uuid",
    "message_type": "image",
    "image_url": "https://..."
  }
}
```

#### Typing Indicator
**Send:**
```json
{
  "action": "typing",
  "data": {
    "room_id": "chatroom-uuid"
  }
}
```

**Broadcast:**
```json
{
  "type": "user_typing",
  "data": {
    "user_id": "user-uuid",
    "username": "johndoe"
  }
}
```

### 2.2 Chat List Consumer (`ws/chats/list/`)

#### Get Chat List
**Send:**
```json
{
  "action": "get_chat_list",
  "data": {
    "page": 1,
    "page_size": 20
  }
}
```

**Receive:**
```json
{
  "type": "chat_list",
  "data": [
    {
      "room_id": "chatroom-uuid",
      "participant": {
        "id": "user-uuid",
        "username": "janedoe",
        "name": "Jane Doe",
        "image": "url"
      },
      "last_message": "See you soon!",
      "last_message_time": "2024-01-15T10:30:00Z",
      "unread_count": 2
    }
  ],
  "pagination": {}
}
```

#### New Chat Notification
**Broadcast:**
```json
{
  "type": "new_chat",
  "data": {
    "room_id": "chatroom-uuid",
    "participant": {
      "id": "user-uuid",
      "username": "johndoe"
    }
  }
}
```

### 2.3 Message Request Consumer (`ws/chats/requests/`)

#### Get Pending Requests
**Send:**
```json
{
  "action": "get_pending_requests",
  "data": {}
}
```

**Receive:**
```json
{
  "type": "pending_requests",
  "data": [
    {
      "request_id": "request-uuid",
      "sender": {
        "id": "user-uuid",
        "username": "johndoe",
        "name": "John Doe",
        "image": "url"
      },
      "status": "pending",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### Accept Request
**Send:**
```json
{
  "action": "accept_request",
  "data": {
    "request_id": "request-uuid"
  }
}
```

**Broadcast:**
```json
{
  "type": "request_accepted",
  "data": {
    "request_id": "request-uuid",
    "room_id": "chatroom-uuid"
  }
}
```

## 3. Notifications WebSocket

### Connection URL
```
ws://localhost:8500/ws/notifications/
```

### Available Actions

#### 3.1 Get Unread Notifications
**Send:**
```json
{
  "action": "get_unread"
}
```

**Receive:**
```json
{
  "type": "unread_notifications",
  "data": [
    {
      "id": "notification-uuid",
      "title": "John Doe followed you",
      "body": "Check out their profile",
      "notification_type": "follow",
      "is_read": false,
      "activity": {
        "id": "activity-uuid",
        "actor": {
          "id": "user-uuid",
          "username": "johndoe"
        }
      },
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

#### 3.2 Get Latest Notifications
**Send:**
```json
{
  "action": "get_latest",
  "data": {
    "limit": 10
  }
}
```

**Receive:**
```json
{
  "type": "latest_notifications",
  "data": [...]
}
```

#### 3.3 Mark as Read
**Send:**
```json
{
  "action": "mark_as_read",
  "data": {
    "notification_id": "notification-uuid"
  }
}
```

**Broadcast:**
```json
{
  "type": "notification_marked_read",
  "data": {
    "notification_id": "notification-uuid"
  }
}
```

#### 3.4 Mark All as Read
**Send:**
```json
{
  "action": "mark_all_as_read"
}
```

**Receive:**
```json
{
  "type": "all_marked_read",
  "data": {
    "count": 5
  }
}
```

#### 3.5 Delete Notification
**Send:**
```json
{
  "action": "delete_notification",
  "data": {
    "notification_id": "notification-uuid"
  }
}
```

**Broadcast:**
```json
{
  "type": "notification_deleted",
  "data": {
    "notification_id": "notification-uuid"
  }
}
```

### 3.6 New Notification (Incoming)
**Broadcast:**
```json
{
  "type": "new_notification",
  "data": {
    "id": "notification-uuid",
    "title": "New Follow",
    "body": "Jane Doe followed you",
    "notification_type": "follow",
    "activity": {...}
  }
}
```

## Error Handling

### WebSocket Errors
**Common error format:**
```json
{
  "type": "error",
  "message": "Invalid action",
  "error_code": "INVALID_ACTION"
}
```

### Error Codes
- `INVALID_ACTION` - Unknown action
- `INVALID_JSON` - Malformed JSON
- `UNAUTHORIZED` - Not authenticated
- `NOT_FOUND` - Resource not found
- `PERMISSION_DENIED` - No permission
- `RATE_LIMITED` - Too many requests
- `SERVER_ERROR` - Internal server error

## Connection Management

### Connection Lifecycle
1. Client connects with JWT token
2. Server authenticates and confirms connection
3. Client sends actions
4. Server processes and broadcasts updates
5. Client receives messages
6. Connection can be gracefully closed

### Reconnection Strategy
```javascript
const reconnect = (maxRetries = 5) => {
  let retries = 0;
  
  const connect = () => {
    ws = new WebSocket(url);
    ws.onopen = () => {
      console.log('Connected');
      retries = 0;
    };
    ws.onclose = () => {
      if (retries < maxRetries) {
        retries++;
        setTimeout(connect, 1000 * Math.pow(2, retries));
      }
    };
  };
  
  connect();
};
```

### Keepalive
The connection automatically stays alive. Implement heartbeat if needed:
```javascript
setInterval(() => {
  ws.send(JSON.stringify({
    "action": "ping"
  }));
}, 30000); // Every 30 seconds
```

## Rate Limiting

No explicit rate limiting on WebSocket. Implement on client side:
```javascript
let lastAction = 0;
const throttle = (action, data, delay = 300) => {
  if (Date.now() - lastAction < delay) return;
  lastAction = Date.now();
  ws.send(JSON.stringify({ action, data }));
};
```

## Performance Optimization

1. **Pagination**: Always use pagination for large lists
2. **Batch Operations**: Combine multiple operations when possible
3. **Compression**: WebSocket compression enabled
4. **Caching**: Client-side caching of frequently accessed data
5. **Debouncing**: Debounce rapid operations (typing, searching)

## Browser Support

✅ Chrome 43+
✅ Firefox 49+
✅ Safari 10.1+
✅ Edge 15+
✅ Opera 30+

## Security Considerations

1. **Always use WSS (WebSocket Secure)** in production
2. **Validate all received data** on client side
3. **Use JWT tokens** for authentication
4. **Implement CSRF protection** if needed
5. **Limit message size** enforced on server
6. **Rate limit actions** on server

## Testing WebSocket

### Using WebSocket Client
```javascript
// Simple test client
const ws = new WebSocket('ws://localhost:8500/ws/notifications/?token=YOUR_TOKEN');

ws.onopen = () => {
  console.log('Connected');
  ws.send(JSON.stringify({ action: 'get_unread' }));
};

ws.onmessage = (event) => {
  console.log('Received:', JSON.parse(event.data));
};

ws.onerror = (error) => {
  console.error('Error:', error);
};
```

### Using Postman
1. Open Postman
2. Create new WebSocket request
3. URL: `ws://localhost:8500/ws/notifications/?token=YOUR_TOKEN`
4. Connect
5. Send messages in JSON format

## Production Deployment

1. Use DNS/SSL certificate
2. Use WSS protocol
3. Configure proxy (Nginx)
4. Monitor connections
5. Set up logging
6. Implement metrics

---

**Last Updated**: March 8, 2026
**API Version**: 1.0.0
