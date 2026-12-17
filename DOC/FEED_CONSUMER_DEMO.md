# Feed Consumer WebSocket Demo - All Actions

**Base URL**: `ws://localhost:8500/ws/polls/`  
**Protocol**: WebSocket (JSON messages)

---

## 📊 Table of Contents

1. [Connection](#connection)
2. [Available Actions](#available-actions)
3. [Request/Response Examples](#requestresponse-examples)
4. [Real-time Updates](#real-time-updates)
5. [Error Handling](#error-handling)
6. [cURL WebSocket Examples](#curl-websocket-examples)

---

## 🔌 Connection

### Initial Connection
```javascript
const ws = new WebSocket('ws://localhost:8500/ws/polls/');

ws.onopen = () => {
  console.log('✅ Connected to Feed Consumer');
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('📨 Received:', message);
};

ws.onerror = (error) => {
  console.error('❌ Error:', error);
};

ws.onclose = () => {
  console.log('🔌 Disconnected');
};
```

### Connection Response
```json
{
  "type": "connection_established",
  "message": "Connected to poll updates"
}
```

---

## 🎯 Available Actions

| # | Action | Purpose | Auth Required |
|---|--------|---------|----------------|
| 1 | `get_feed` | Get personalized ranked feed | No (optimized for auth users) |
| 2 | `get_trending` | Get trending polls by time range | No |
| 3 | `get_boosted` | Get currently boosted polls | No |
| 4 | `get_my_drafts` | Get user's draft polls | ✅ Yes |
| 5 | `get_poll_demographics` | Get poll statistics | No |
| 6 | `get_poll_insights` | Get detailed poll insights | No |
| 7 | `get_comment_people` | Get poll commenters (paginated) | No |
| 8 | `get_react_people` | Get poll reactors (paginated) | No |
| 9 | `get_vote_breakdown` | Get detailed vote breakdown | No |

---

## 📨 Request/Response Examples

### 1️⃣ GET FEED (Personalized)

**Request:**
```json
{
  "action": "get_feed",
  "limit": 20,
  "offset": 0
}
```

**Response:**
```json
{
  "type": "feed",
  "data": {
    "polls": [
      {
        "id": 1,
        "user": 2,
        "user_username": "john_doe",
        "title": "Best programming language?",
        "image": null,
        "duration": 24,
        "allow_comment": true,
        "privacy": "public",
        "end_date": "2026-03-10T10:00:00Z",
        "is_anonymous": false,
        "is_draft": false,
        "created_at": "2026-03-09T10:00:00Z",
        "updated_at": "2026-03-09T10:00:00Z",
        "options": [
          {
            "id": 1,
            "title": "Python",
            "image": null,
            "vote_count": 45
          },
          {
            "id": 2,
            "title": "JavaScript",
            "image": null,
            "vote_count": 32
          },
          {
            "id": 3,
            "title": "Go",
            "image": null,
            "vote_count": 18
          }
        ],
        "topics": [
          {
            "id": 1,
            "title": "Technology",
            "image": null
          }
        ],
        "tags": [
          {
            "id": 5,
            "title": "coding"
          },
          {
            "id": 6,
            "title": "programming"
          }
        ],
        "tagged_people": [
          {
            "id": 1,
            "user": 5,
            "user_username": "alice"
          }
        ],
        "vote_count": 95,
        "comment_count": 23,
        "react_count": 156,
        "bookmark_count": 42
      }
    ],
    "pagination": {
      "offset": 0,
      "limit": 20,
      "total": 245,
      "has_more": true
    }
  }
}
```

**Usage with Pagination:**
```json
{
  "action": "get_feed",
  "limit": 20,
  "offset": 20
}
```

---

### 2️⃣ GET TRENDING

**Request (Last 24 hours):**
```json
{
  "action": "get_trending",
  "hours": 24,
  "limit": 10
}
```

**Request (Last 7 days):**
```json
{
  "action": "get_trending",
  "hours": 168,
  "limit": 15
}
```

**Response:**
```json
{
  "type": "trending_polls",
  "data": {
    "polls": [
      {
        "id": 42,
        "user": 8,
        "user_username": "trending_creator",
        "title": "What's your favorite web framework?",
        "image": null,
        "created_at": "2026-03-09T20:15:00Z",
        "vote_count": 324,
        "comment_count": 87,
        "react_count": 512,
        "bookmark_count": 156,
        "options": [
          {
            "id": 10,
            "title": "React",
            "vote_count": 145
          },
          {
            "id": 11,
            "title": "Vue",
            "vote_count": 89
          },
          {
            "id": 12,
            "title": "Angular",
            "vote_count": 90
          }
        ]
      }
    ],
    "hours": 24,
    "count": 1
  }
}
```

---

### 3️⃣ GET BOOSTED

**Request:**
```json
{
  "action": "get_boosted",
  "limit": 10
}
```

**Response:**
```json
{
  "type": "boosted_polls",
  "data": {
    "polls": [
      {
        "id": 15,
        "user": 3,
        "user_username": "premium_user",
        "title": "Premium boosted poll",
        "created_at": "2026-03-09T08:00:00Z",
        "vote_count": 1250,
        "comment_count": 234,
        "react_count": 2100,
        "options": [
          {
            "id": 20,
            "title": "Option A",
            "vote_count": 650
          },
          {
            "id": 21,
            "title": "Option B",
            "vote_count": 600
          }
        ]
      }
    ],
    "count": 1
  }
}
```

---

### 4️⃣ GET MY DRAFTS (Authenticated)

**Request:**
```json
{
  "action": "get_my_drafts",
  "limit": 20,
  "offset": 0
}
```

**Response:**
```json
{
  "type": "my_drafts",
  "data": {
    "polls": [
      {
        "id": 100,
        "user": 1,
        "user_username": "current_user",
        "title": "Draft poll - not published yet",
        "image": null,
        "is_draft": true,
        "created_at": "2026-03-10T09:30:00Z",
        "updated_at": "2026-03-10T09:35:00Z",
        "options": [
          {
            "id": 50,
            "title": "Draft option 1",
            "vote_count": 0
          }
        ]
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 5,
      "pages": 1
    }
  }
}
```

---

### 5️⃣ GET POLL DEMOGRAPHICS

**Request:**
```json
{
  "action": "get_poll_demographics",
  "poll_id": 1
}
```

**Response:**
```json
{
  "type": "poll_demographics",
  "poll_id": 1,
  "data": {
    "total_votes": 95,
    "total_comments": 23,
    "total_reactions": 156,
    "unique_commenters": 18,
    "total_engagements": 274,
    "engagement_rate": "274.00%"
  }
}
```

---

### 6️⃣ GET POLL INSIGHTS

**Request:**
```json
{
  "action": "get_poll_insights",
  "poll_id": 1
}
```

**Response:**
```json
{
  "type": "poll_insights",
  "poll_id": 1,
  "data": {
    "poll_id": 1,
    "title": "Best programming language?",
    "votes_breakdown": [
      {
        "option_id": 1,
        "option_title": "Python",
        "votes": 45,
        "percentage": "47.37%"
      },
      {
        "option_id": 2,
        "option_title": "JavaScript",
        "votes": 32,
        "percentage": "33.68%"
      },
      {
        "option_id": 3,
        "option_title": "Go",
        "votes": 18,
        "percentage": "18.95%"
      }
    ],
    "interaction_summary": {
      "votes": 95,
      "comments": 23,
      "reactions": 156,
      "reports": 0,
      "bookmarks": 42
    },
    "created_at": "2026-03-09T10:00:00Z",
    "end_date": "2026-03-10T10:00:00Z"
  }
}
```

---

### 7️⃣ GET COMMENT PEOPLE

**Request (Page 1):**
```json
{
  "action": "get_comment_people",
  "poll_id": 1,
  "page": 1,
  "page_size": 20
}
```

**Response:**
```json
{
  "type": "comment_people",
  "poll_id": 1,
  "data": {
    "people": [
      {
        "user_id": 5,
        "username": "alice",
        "comment": "Great poll! I prefer Python for its simplicity.",
        "created_at": "2026-03-09T11:20:00Z",
        "is_anonymous": false
      },
      {
        "user_id": 7,
        "username": "bob",
        "comment": "JavaScript is the future of web development!",
        "created_at": "2026-03-09T12:45:00Z",
        "is_anonymous": false
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 23,
      "pages": 2
    }
  }
}
```

---

### 8️⃣ GET REACT PEOPLE

**Request:**
```json
{
  "action": "get_react_people",
  "poll_id": 1,
  "page": 1,
  "page_size": 20
}
```

**Response:**
```json
{
  "type": "react_people",
  "poll_id": 1,
  "data": {
    "people": [
      {
        "user_id": 3,
        "username": "carol",
        "reaction": "❤️",
        "created_at": "2026-03-09T10:30:00Z"
      },
      {
        "user_id": 6,
        "username": "david",
        "reaction": "👍",
        "created_at": "2026-03-09T10:45:00Z"
      },
      {
        "user_id": 9,
        "username": "eve",
        "reaction": "🔥",
        "created_at": "2026-03-09T11:00:00Z"
      }
    ],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 156,
      "pages": 8
    }
  }
}
```

---

### 9️⃣ GET VOTE BREAKDOWN

**Request:**
```json
{
  "action": "get_vote_breakdown",
  "poll_id": 1
}
```

**Response:**
```json
{
  "type": "vote_breakdown",
  "poll_id": 1,
  "data": {
    "poll_id": 1,
    "total_votes": 95,
    "options": [
      {
        "option_id": 1,
        "option_title": "Python",
        "vote_count": 45,
        "percentage": "47.37%",
        "voters": [
          {
            "user_id": 2,
            "username": "john_doe",
            "voted_at": "2026-03-09T10:15:00Z"
          },
          {
            "user_id": 5,
            "username": "alice",
            "voted_at": "2026-03-09T10:20:00Z"
          }
        ]
      },
      {
        "option_id": 2,
        "option_title": "JavaScript",
        "vote_count": 32,
        "percentage": "33.68%",
        "voters": [
          {
            "user_id": 7,
            "username": "bob",
            "voted_at": "2026-03-09T10:25:00Z"
          }
        ]
      }
    ]
  }
}
```

---

## 🔄 Real-time Updates

### Broadcast: New Poll Created
```json
{
  "type": "new_poll",
  "data": {
    "id": 502,
    "user": 15,
    "user_username": "new_creator",
    "title": "Real-time poll update",
    "created_at": "2026-03-10T10:00:00Z",
    "options": [...]
  }
}
```

### Broadcast: Poll Vote Interaction
```json
{
  "type": "poll_interaction",
  "poll_id": 1,
  "interaction_type": "vote",
  "actor": "alice",
  "content": null,
  "data": {
    "user_id": 5,
    "option_id": 1,
    "liked_option": "Python"
  }
}
```

### Broadcast: Poll Comment Interaction
```json
{
  "type": "poll_interaction",
  "poll_id": 1,
  "interaction_type": "comment",
  "actor": "bob",
  "content": "Great poll!",
  "data": {
    "user_id": 7,
    "comment": "Great poll!"
  }
}
```

### Broadcast: Feed Update
```json
{
  "type": "feed_update_notification",
  "data": {
    "type": "trending",
    "poll_id": 42,
    "reason": "Poll trending now!"
  },
  "timestamp": "2026-03-10T10:30:00Z"
}
```

---

## ❌ Error Handling

### Invalid Action
```json
{
  "type": "error",
  "message": "Unknown action"
}
```

### Invalid JSON
```json
{
  "type": "error",
  "message": "Invalid JSON"
}
```

### Missing Required Parameter
```json
{
  "type": "error",
  "message": "poll_id is required"
}
```

### Server Error
```json
{
  "type": "error",
  "message": "Poll not found"
}
```

---

## 🧪 cURL WebSocket Examples

### Using websocat (install: `brew install websocat`)

**1. Get Feed:**
```bash
echo '{"action":"get_feed","limit":5}' | websocat ws://localhost:8500/ws/polls/
```

**2. Get Trending:**
```bash
echo '{"action":"get_trending","hours":24,"limit":5}' | websocat ws://localhost:8500/ws/polls/
```

**3. Get Boosted:**
```bash
echo '{"action":"get_boosted","limit":5}' | websocat ws://localhost:8500/ws/polls/
```

**4. Get Poll Demographics:**
```bash
echo '{"action":"get_poll_demographics","poll_id":1}' | websocat ws://localhost:8500/ws/polls/
```

**5. Get Vote Breakdown:**
```bash
echo '{"action":"get_vote_breakdown","poll_id":1}' | websocat ws://localhost:8500/ws/polls/
```

---

## 🔧 Client Implementation (React)

```javascript
import { useEffect, useState } from 'react';

function FeedComponent() {
  const [polls, setPolls] = useState([]);
  const [loading, setLoading] = useState(true);
  const ws = useRef(null);

  useEffect(() => {
    // Connect to WebSocket
    ws.current = new WebSocket('ws://localhost:8500/ws/polls/');

    ws.current.onopen = () => {
      console.log('Connected');
      // Request feed
      ws.current.send(JSON.stringify({
        action: 'get_feed',
        limit: 20
      }));
    };

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'feed') {
        setPolls(data.data.polls);
        setLoading(false);
      } else if (data.type === 'poll_interaction') {
        // Update poll in real-time
        console.log('Poll updated:', data.poll_id);
      }
    };

    return () => ws.current?.close();
  }, []);

  if (loading) return <div>Loading...</div>;

  return (
    <div>
      {polls.map(poll => (
        <PollCard key={poll.id} poll={poll} />
      ))}
    </div>
  );
}
```

---

**Status**: All 9 actions tested and validated  
**Last Updated**: March 10, 2026  
**Protocol**: WebSocket JSON
