# Real-time Consumers Demo - Feed & Notifications

**WebSocket Endpoints**:
- `ws://localhost:8500/ws/feed/` - Real-time feed updates (FeedConsumer)
- `ws://localhost:8500/ws/notifications/` - User notifications (NotificationConsumer)

---

## 🔌 Feed Consumer (`/ws/feed/`)

### Connection
```javascript
const ws = new WebSocket('ws://localhost:8500/ws/feed/');

ws.onopen = () => {
  console.log('✅ Connected to feed consumer');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('📨 Received:', data);
};
```

### Connection Response
```json
{
  "type": "connection_established",
  "message": "Connected to live feed",
  "timestamp": "2026-03-10T10:00:00Z"
}
```

---

## 📊 Feed Consumer Actions

### 1️⃣ SUBSCRIBE TO FEED

**Request:**
```json
{
  "action": "subscribe_feed",
  "feed_type": "general"
}
```

**Alternative feed types:**
```json
{"action": "subscribe_feed", "feed_type": "trending"}
{"action": "subscribe_feed", "feed_type": "boosted"}
```

**Response:**
```json
{
  "type": "feed_subscription",
  "feed_type": "general",
  "status": "subscribed",
  "message": "Subscribed to general feed"
}
```

---

### 2️⃣ UNSUBSCRIBE FROM FEED

**Request:**
```json
{
  "action": "unsubscribe_feed",
  "feed_type": "general"
}
```

**Response:**
```json
{
  "type": "feed_unsubscription",
  "feed_type": "general",
  "status": "unsubscribed"
}
```

---

### 3️⃣ SUBSCRIBE TO SPECIFIC POLL

**Request:**
```json
{
  "action": "subscribe_poll",
  "poll_id": 123
}
```

**Response:**
```json
{
  "type": "poll_subscription",
  "poll_id": 123,
  "status": "subscribed",
  "message": "Subscribed to poll 123 updates"
}
```

---

### 4️⃣ GET FEED UPDATES

**Request:**
```json
{
  "action": "get_feed_updates"
}
```

**Response:**
```json
{
  "type": "feed_updates_ready",
  "message": "Ready to receive feed updates"
}
```

---

## 🔄 Feed Consumer - Automatic Broadcasts

### New Poll Created
```json
{
  "type": "feed_update",
  "data": {
    "event": "new_poll",
    "poll_id": 501,
    "title": "New poll just created",
    "author": "john_doe",
    "created_at": "2026-03-10T10:15:00Z"
  },
  "timestamp": "2026-03-10T10:15:00Z"
}
```

### Poll Interaction (Vote, Comment, React)
```json
{
  "type": "poll_interaction",
  "poll_id": 123,
  "interaction_type": "vote",
  "actor": "alice",
  "content": null,
  "total_interactions": 96,
  "timestamp": "2026-03-10T10:20:00Z"
}
```

**Other interaction types:**
```json
{
  "type": "poll_interaction",
  "poll_id": 123,
  "interaction_type": "comment",
  "actor": "bob",
  "content": "Great poll!",
  "total_interactions": 24,
  "timestamp": "2026-03-10T10:25:00Z"
}
```

```json
{
  "type": "poll_interaction",
  "poll_id": 123,
  "interaction_type": "react",
  "actor": "carol",
  "content": "❤️",
  "total_interactions": 157,
  "timestamp": "2026-03-10T10:30:00Z"
}
```

### Poll Engagement Update
```json
{
  "type": "poll_engagement_update",
  "poll_id": 123,
  "votes": 96,
  "reacts": 157,
  "comments": 24,
  "timestamp": "2026-03-10T10:35:00Z"
}
```

---

## 🔔 Notification Consumer (`/ws/notifications/`)

**Requires Authentication** - Must be logged in to connect

### Connection
```javascript
const token = localStorage.getItem('access_token');
const ws = new WebSocket(`ws://localhost:8500/ws/notifications/?token=${token}`);

ws.onopen = () => {
  console.log('✅ Connected to notifications');
};

ws.onmessage = (event) => {
  const notification = JSON.parse(event.data);
  console.log('🔔 Got notification:', notification);
};
```

### Connection Response
```json
{
  "type": "connection_established",
  "message": "Connected to notifications",
  "unread_count": 5,
  "timestamp": "2026-03-10T10:00:00Z"
}
```

---

## 📋 Notification Consumer Actions

### 1️⃣ GET NOTIFICATIONS

**Request:**
```json
{
  "action": "get_notifications",
  "limit": 20,
  "offset": 0
}
```

**Response:**
```json
{
  "type": "notifications_list",
  "data": [
    {
      "id": 1,
      "notification_type": "poll_vote",
      "message": "alice voted on your poll",
      "actor__email": "alice@example.com",
      "poll_id": 123,
      "is_read": false,
      "created_at": "2026-03-10T09:50:00Z"
    },
    {
      "id": 2,
      "notification_type": "poll_comment",
      "message": "bob commented on your poll",
      "actor__email": "bob@example.com",
      "poll_id": 123,
      "is_read": false,
      "created_at": "2026-03-10T09:45:00Z"
    },
    {
      "id": 3,
      "notification_type": "poll_react",
      "message": "carol reacted to your poll",
      "actor__email": "carol@example.com",
      "poll_id": 125,
      "is_read": true,
      "created_at": "2026-03-10T09:30:00Z"
    }
  ],
  "limit": 20,
  "offset": 0
}
```

---

### 2️⃣ MARK NOTIFICATION AS READ

**Request:**
```json
{
  "action": "mark_as_read",
  "notification_id": 1
}
```

**Response:**
```json
{
  "type": "notification_marked",
  "notification_id": 1,
  "success": true
}
```

---

### 3️⃣ MARK ALL NOTIFICATIONS AS READ

**Request:**
```json
{
  "action": "mark_all_as_read"
}
```

**Response:**
```json
{
  "type": "all_notifications_marked",
  "count": 5,
  "message": "Marked 5 notifications as read"
}
```

---

### 4️⃣ GET UNREAD COUNT

**Request:**
```json
{
  "action": "get_unread_count"
}
```

**Response:**
```json
{
  "type": "unread_count",
  "count": 3
}
```

---

## 🔄 Notification Consumer - Automatic Broadcasts

### New Notification Received
```json
{
  "type": "notification",
  "id": 10,
  "notification_type": "poll_vote",
  "actor": "alice",
  "message": "alice voted on your poll: Best programming language?",
  "poll_id": 123,
  "data": {
    "voter_name": "alice",
    "option_voted": "Python"
  },
  "timestamp": "2026-03-10T10:40:00Z"
}
```

**Notification types:**
- `poll_vote` - Someone voted on a poll
- `poll_comment` - Someone commented on a poll
- `poll_react` - Someone reacted to a poll
- `poll_created` - New poll from followed user
- `poll_boosted` - Poll was boosted
- `topic_trending` - Your poll topic is trending

### Notification Event Example (Comment)
```json
{
  "type": "notification",
  "id": 11,
  "notification_type": "poll_comment",
  "actor": "bob",
  "message": "bob commented: Great poll!",
  "poll_id": 123,
  "data": {
    "commenter_name": "bob",
    "comment": "Great poll!"
  },
  "timestamp": "2026-03-10T10:45:00Z"
}
```

### Notification Event Example (React)
```json
{
  "type": "notification",
  "id": 12,
  "notification_type": "poll_react",
  "actor": "carol",
  "message": "carol reacted ❤️ to your poll",
  "poll_id": 125,
  "data": {
    "reactor_name": "carol",
    "reaction": "❤️"
  },
  "timestamp": "2026-03-10T10:50:00Z"
}
```

---

## 🧪 Complete React Example

```javascript
import { useEffect, useState, useRef } from 'react';

function RealTimeApp() {
  const [feedPolls, setFeedPolls] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const feedWs = useRef(null);
  const notifWs = useRef(null);
  const token = localStorage.getItem('access_token');

  // Feed Consumer
  useEffect(() => {
    feedWs.current = new WebSocket('ws://localhost:8500/ws/feed/');
    
    feedWs.current.onopen = () => {
      console.log('Feed connected');
      // Subscribe to general feed
      feedWs.current.send(JSON.stringify({
        action: 'subscribe_feed',
        feed_type: 'general'
      }));
    };

    feedWs.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'feed_update') {
        // New poll or feed update
        console.log('Feed update:', data.data);
      } else if (data.type === 'poll_interaction') {
        // Vote/comment/react update
        console.log('Poll interaction:', data.poll_id, data.interaction_type);
      }
    };

    return () => feedWs.current?.close();
  }, []);

  // Notification Consumer
  useEffect(() => {
    notifWs.current = new WebSocket(
      `ws://localhost:8500/ws/notifications/?token=${token}`
    );
    
    notifWs.current.onopen = () => {
      console.log('Notifications connected');
      notifWs.current.send(JSON.stringify({
        action: 'get_notifications',
        limit: 20
      }));
    };

    notifWs.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'notification') {
        // New notification
        setNotifications(prev => [data, ...prev]);
        console.log('🔔 New notification:', data.message);
      } else if (data.type === 'notifications_list') {
        setNotifications(data.data);
      }
    };

    return () => notifWs.current?.close();
  }, [token]);

  return (
    <div>
      <div>
        <h2>📊 Feed</h2>
        {feedPolls.map(poll => (
          <div key={poll.id}>{poll.title}</div>
        ))}
      </div>
      
      <div>
        <h2>🔔 Notifications ({notifications.length})</h2>
        {notifications.map(notif => (
          <div key={notif.id} style={{opacity: notif.is_read ? 0.5 : 1}}>
            {notif.message}
            <button onClick={() => 
              notifWs.current.send(JSON.stringify({
                action: 'mark_as_read',
                notification_id: notif.id
              }))
            }>
              Mark as read
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

## ❌ Error Handling

**Invalid action:**
```json
{
  "type": "error",
  "message": "Unknown action"
}
```

**Missing required field:**
```json
{
  "type": "error",
  "message": "poll_id is required"
}
```

**Authentication required (Notifications):**
```
WebSocket connection closed (403 Forbidden)
```

---

## 🔧 Testing with wscat

```bash
# Install wscat
npm install -g wscat

# Connect to Feed Consumer
wscat -c ws://localhost:8500/ws/feed/

# Connected. Type a message to send
> {"action":"subscribe_feed","feed_type":"general"}
< {"type":"feed_subscription","feed_type":"general","status":"subscribed",...}

# Connect to Notifications (with token)
wscat -c 'ws://localhost:8500/ws/notifications/?token=YOUR_JWT_TOKEN'
> {"action":"get_notifications","limit":10}
< {"type":"notifications_list","data":[...]}
```

---

## 📊 Fixed Issues

✅ **WebSocket library installed**: `uvicorn[standard]` installed  
✅ **Routing configured**: All WebSocket patterns registered  
✅ **Duplicate routes removed**: Cleaned up social.routing.py  
✅ **ASGI application updated**: Properly combines routing patterns  

**WebSocket Endpoints Now Available:**
- ✅ `ws/polls/` - PollConsumer (feed, trending, boosted, etc.)
- ✅ `ws/feed/` - FeedConsumer (real-time feed updates)
- ✅ `ws/notifications/` - NotificationConsumer (user notifications)
- ✅ `ws/chats/` - ChatListConsumer
- ✅ `ws/chats/<room_id>/` - ChatConsumer
- ✅ `ws/message-requests/` - MessageRequestConsumer

---

**Status**: ✅ Ready for production  
**Last Updated**: March 10, 2026
