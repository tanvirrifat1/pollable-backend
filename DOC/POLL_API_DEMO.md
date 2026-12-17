# Poll API Demo - Complete Request/Response Examples

## Table of Contents
1. [Authentication](#authentication)
2. [Create Poll](#create-poll)
3. [Get Polls](#get-polls)
4. [Poll Feed](#poll-feed)
5. [Interactions (Vote, Comment, React)](#interactions)
6. [Trending & Boosted](#trending--boosted)
7. [Interests Management](#interests-management)
8. [WebSocket Real-time](#websocket-real-time)

---

## Authentication

### Get Access Token
```bash
POST /api/v1/accounts/login/
```

**Request Body:**
```json
{
  "phone": "+880XXXXXXXXXX",
  "password": "your_password"
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Login successful.",
  "data": {
    "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
  }
}
```

**Use in all requests:**
```bash
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## Create Poll

### Create a New Poll with Options

```bash
POST /api/v1/polls/create/
Content-Type: application/json
Authorization: Bearer {access_token}
```

**Request Body:**
```json
{
  "title": "What's your favorite programming language?",
  "duration": 1440,
  "allow_comment": true,
  "privacy": "everyone",
  "is_anonymous": false,
  "is_draft": false,
  "options": [
    {
      "title": "Python",
      "image": null
    },
    {
      "title": "JavaScript",
      "image": null
    },
    {
      "title": "Go",
      "image": null
    },
    {
      "title": "Rust",
      "image": null
    }
  ],
  "topics": [1, 3],
  "image": null
}
```

**Response (201):**
```json
{
  "success": true,
  "message": "Poll created successfully.",
  "data": {
    "id": 42,
    "user": 1,
    "user_username": "john_doe",
    "title": "What's your favorite programming language?",
    "image": null,
    "duration": 1440,
    "allow_comment": true,
    "privacy": "everyone",
    "end_date": "2026-03-10T09:45:00Z",
    "is_anonymous": false,
    "is_draft": false,
    "created_at": "2026-03-09T09:45:00Z",
    "updated_at": "2026-03-09T09:45:00Z",
    "options": [
      {
        "id": 156,
        "title": "Python",
        "image": null,
        "vote_count": 0
      },
      {
        "id": 157,
        "title": "JavaScript",
        "image": null,
        "vote_count": 0
      },
      {
        "id": 158,
        "title": "Go",
        "image": null,
        "vote_count": 0
      },
      {
        "id": 159,
        "title": "Rust",
        "image": null,
        "vote_count": 0
      }
    ],
    "topics": [
      {
        "id": 1,
        "title": "Technology",
        "image": null
      },
      {
        "id": 3,
        "title": "Programming",
        "image": null
      }
    ],
    "tags": [],
    "tagged_people": [],
    "vote_count": 0,
    "comment_count": 0,
    "react_count": 0,
    "bookmark_count": 0
  },
  "meta": {
    "timestamp": "2026-03-09T09:45:00.123456Z",
    "request_id": "abc123def456"
  }
}
```

---

## Get Polls

### List All Polls
```bash
GET /api/v1/polls/
Authorization: Bearer {access_token}
```

**Query Parameters:**
```
?page=1&limit=10&privacy=everyone&is_draft=false
```

**Response (200):**
```json
{
  "success": true,
  "message": "Polls retrieved successfully.",
  "data": {
    "count": 125,
    "next": "http://localhost:8500/api/v1/polls/?page=2",
    "previous": null,
    "results": [
      {
        "id": 42,
        "user": 1,
        "user_username": "john_doe",
        "title": "What's your favorite programming language?",
        "image": null,
        "duration": 1440,
        "allow_comment": true,
        "privacy": "everyone",
        "end_date": "2026-03-10T09:45:00Z",
        "is_anonymous": false,
        "is_draft": false,
        "created_at": "2026-03-09T09:45:00Z",
        "updated_at": "2026-03-09T09:45:00Z",
        "options": [
          {
            "id": 156,
            "title": "Python",
            "image": null,
            "vote_count": 5
          },
          {
            "id": 157,
            "title": "JavaScript",
            "image": null,
            "vote_count": 3
          }
        ],
        "topics": [
          {
            "id": 1,
            "title": "Technology",
            "image": null
          }
        ],
        "tags": [],
        "tagged_people": [],
        "vote_count": 8,
        "comment_count": 2,
        "react_count": 12,
        "bookmark_count": 3
      }
    ]
  }
}
```

### Get Single Poll
```bash
GET /api/v1/polls/{poll_id}/
Authorization: Bearer {access_token}
```

**Response (200):** Same as single poll object above

---

## Poll Feed

### Get Personalized Feed (Smart Algorithm)
```bash
GET /api/v1/polls/feed/
Authorization: Bearer {access_token}
```

**Query Parameters:**
```
?limit=20&offset=0
```

**Response (200):**
```json
{
  "success": true,
  "message": "Feed retrieved successfully",
  "data": {
    "polls": [
      {
        "id": 42,
        "user": 1,
        "user_username": "john_doe",
        "title": "What's your favorite programming language?",
        "vote_count": 8,
        "comment_count": 2,
        "react_count": 12,
        "bookmark_count": 3,
        "score": 2450,
        "is_boosted": false,
        "topics": [
          {"id": 1, "title": "Technology"}
        ]
      },
      {
        "id": 41,
        "user": 2,
        "user_username": "jane_smith",
        "title": "Best web framework in 2026?",
        "vote_count": 25,
        "comment_count": 8,
        "react_count": 45,
        "bookmark_count": 10,
        "score": 5200,
        "is_boosted": true,
        "topics": [
          {"id": 1, "title": "Technology"},
          {"id": 2, "title": "Web Development"}
        ]
      }
    ],
    "pagination": {
      "offset": 0,
      "limit": 20,
      "total": 156,
      "has_more": true
    }
  }
}
```

### Get Trending Polls
```bash
GET /api/v1/polls/trending/
Authorization: Bearer {access_token}
```

**Query Parameters:**
```
?hours=24&limit=10
```

**Response (200):**
```json
{
  "success": true,
  "message": "Trending polls retrieved successfully",
  "data": {
    "trending_polls": [
      {
        "id": 42,
        "title": "What's your favorite programming language?",
        "user": 1,
        "user_username": "john_doe",
        "engagement_score": 2450,
        "vote_count": 45,
        "comment_count": 12,
        "react_count": 89,
        "created_at": "2026-03-09T08:00:00Z"
      },
      {
        "id": 38,
        "title": "Best coffee brand?",
        "user": 5,
        "user_username": "coffee_lover",
        "engagement_score": 1890,
        "vote_count": 32,
        "comment_count": 8,
        "react_count": 67
      }
    ]
  }
}
```

### Get Boosted Polls
```bash
GET /api/v1/polls/boosted/
Authorization: Bearer {access_token}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Boosted polls retrieved successfully",
  "data": {
    "boosted_polls": [
      {
        "id": 41,
        "title": "Best web framework in 2026?",
        "user": 2,
        "user_username": "jane_smith",
        "boost_multiplier": 2.0,
        "boost_expires_at": "2026-03-16T09:45:00Z",
        "vote_count": 128,
        "comment_count": 34,
        "react_count": 256
      },
      {
        "id": 35,
        "title": "Your favorite music genre?",
        "user": 3,
        "user_username": "music_fan",
        "boost_multiplier": 1.5,
        "boost_expires_at": "2026-03-15T14:30:00Z",
        "vote_count": 89,
        "comment_count": 12,
        "react_count": 145
      }
    ]
  }
}
```

---

## Interactions

### Vote on a Poll Option
```bash
POST /api/v1/polls/{poll_id}/vote/
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body:**
```json
{
  "option_id": 156,
  "is_anonymous": false
}
```

**Response (201):**
```json
{
  "success": true,
  "message": "Vote recorded successfully.",
  "data": {
    "id": 1205,
    "user": 1,
    "user_username": "john_doe",
    "type": "vote",
    "option": 156,
    "poll": 42,
    "content": null,
    "is_anonymous": false,
    "created_at": "2026-03-09T09:50:00Z"
  }
}
```

### Add Comment to Poll
```bash
POST /api/v1/polls/{poll_id}/comment/
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body:**
```json
{
  "content": "Python is the best for data science!",
  "is_anonymous": false
}
```

**Response (201):**
```json
{
  "success": true,
  "message": "Comment added successfully.",
  "data": {
    "id": 1206,
    "user": 1,
    "user_username": "john_doe",
    "type": "comment",
    "poll": 42,
    "content": "Python is the best for data science!",
    "is_anonymous": false,
    "created_at": "2026-03-09T09:51:00Z"
  }
}
```

### React to Poll
```bash
POST /api/v1/polls/{poll_id}/react/
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body:**
```json
{
  "reaction": "love",
  "is_anonymous": false
}
```

**Response (201):**
```json
{
  "success": true,
  "message": "Reaction added successfully.",
  "data": {
    "id": 1207,
    "user": 1,
    "user_username": "john_doe",
    "type": "react",
    "poll": 42,
    "content": "love",
    "is_anonymous": false,
    "created_at": "2026-03-09T09:52:00Z"
  }
}
```

### Bookmark a Poll
```bash
POST /api/v1/polls/{poll_id}/bookmark/
Authorization: Bearer {access_token}
```

**Response (201):**
```json
{
  "success": true,
  "message": "Bookmark added successfully.",
  "data": {
    "id": 1208,
    "user": 1,
    "user_username": "john_doe",
    "type": "bookmark",
    "poll": 42,
    "content": null,
    "created_at": "2026-03-09T09:53:00Z"
  }
}
```

### Get Poll Interactions
```bash
GET /api/v1/polls/{poll_id}/interactions/
Authorization: Bearer {access_token}
```

**Query Parameters:**
```
?type=comment&limit=10
```

**Response (200):**
```json
{
  "success": true,
  "message": "Interactions retrieved successfully.",
  "data": [
    {
      "id": 1206,
      "user": 1,
      "user_username": "john_doe",
      "type": "comment",
      "content": "Python is the best for data science!",
      "is_anonymous": false,
      "created_at": "2026-03-09T09:51:00Z"
    },
    {
      "id": 1203,
      "user": 3,
      "user_username": "jane_smith",
      "type": "comment",
      "content": "I prefer JavaScript for web development",
      "is_anonymous": false,
      "created_at": "2026-03-09T09:48:00Z"
    }
  ]
}
```

---

## Trending & Boosted

### Boost a Poll
```bash
POST /api/v1/billing/boost/
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body:**
```json
{
  "poll_id": 42,
  "boost_duration_days": 7,
  "boost_multiplier": 2.0
}
```

**Response (201):**
```json
{
  "success": true,
  "message": "Poll boosted successfully.",
  "data": {
    "id": 5,
    "poll": 42,
    "user": 1,
    "boost_duration_days": 7,
    "boost_multiplier": 2.0,
    "status": "active",
    "started_at": "2026-03-09T10:00:00Z",
    "expires_at": "2026-03-16T10:00:00Z",
    "created_at": "2026-03-09T10:00:00Z"
  }
}
```

### Cancel Poll Boost
```bash
POST /api/v1/billing/boost/{poll_id}/cancel/
Authorization: Bearer {access_token}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Poll boost cancelled successfully.",
  "data": {
    "id": 5,
    "poll": 42,
    "status": "canceled",
    "expires_at": "2026-03-16T10:00:00Z"
  }
}
```

### Get Boost Details
```bash
GET /api/v1/billing/boost/{poll_id}/
Authorization: Bearer {access_token}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Boost details retrieved successfully.",
  "data": {
    "id": 5,
    "poll": 42,
    "poll_title": "What's your favorite programming language?",
    "user": 1,
    "boost_multiplier": 2.0,
    "status": "active",
    "started_at": "2026-03-09T10:00:00Z",
    "expires_at": "2026-03-16T10:00:00Z",
    "is_active": true
  }
}
```

---

## Interests Management

### Get Available Topics
```bash
GET /api/v1/accounts/profile/interests/
Authorization: Bearer {access_token}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Available topics retrieved successfully.",
  "data": {
    "topics": [
      {
        "id": 1,
        "title": "Technology"
      },
      {
        "id": 2,
        "title": "Web Development"
      },
      {
        "id": 3,
        "title": "Programming"
      },
      {
        "id": 4,
        "title": "Design"
      },
      {
        "id": 5,
        "title": "Business"
      }
    ]
  }
}
```

### Get User's Current Interests
```bash
GET /api/v1/accounts/profile/interests/?action=my_interests
Authorization: Bearer {access_token}
```

**Response (200):**
```json
{
  "success": true,
  "message": "User interests retrieved successfully.",
  "data": {
    "interests": [
      {
        "id": 1,
        "topic_id": 1,
        "topic_title": "Technology"
      },
      {
        "id": 2,
        "topic_id": 3,
        "topic_title": "Programming"
      }
    ]
  }
}
```

### Update User Interests (List Format)
```bash
PUT /api/v1/accounts/profile/interests/
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body (Format 1 - List):**
```json
[1, 2, 4]
```

**Request Body (Format 2 - Object):**
```json
{
  "topics": [1, 2, 4]
}
```

**Response (200):**
```json
{
  "success": true,
  "message": "Interests updated successfully.",
  "data": {
    "interests": [
      {
        "id": 1,
        "topic_id": 1,
        "topic_title": "Technology"
      },
      {
        "id": 2,
        "topic_id": 2,
        "topic_title": "Web Development"
      },
      {
        "id": 3,
        "topic_id": 4,
        "topic_title": "Design"
      }
    ]
  }
}
```

---

## WebSocket Real-time

### Connect to Poll Feed
```bash
WebSocket: ws://localhost:8500/ws/polls/
```

### Send Message: Get Feed (Smart Algorithm)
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
        "id": 42,
        "title": "What's your favorite programming language?",
        "vote_count": 45,
        "comment_count": 12,
        "react_count": 89,
        "score": 2450,
        "is_boosted": false
      }
    ],
    "pagination": {
      "offset": 0,
      "limit": 20,
      "total": 156,
      "has_more": true
    }
  }
}
```

### Send Message: Get Trending Polls
```json
{
  "action": "get_trending",
  "hours": 24,
  "limit": 10
}
```

### Send Message: Get Boosted Polls
```json
{
  "action": "get_boosted",
  "limit": 10
}
```

### Real-time Update: Poll Engagement
```json
{
  "type": "poll_engagement_update",
  "poll_id": 42,
  "votes": 46,
  "reacts": 90,
  "comments": 13
}
```

### Real-time Update: New Interaction
```json
{
  "type": "poll_interaction",
  "poll_id": 42,
  "interaction_type": "vote",
  "actor": "john_doe",
  "actor_id": 1,
  "timestamp": "2026-03-09T10:05:00Z"
}
```

### Connect to Notifications
```bash
WebSocket: ws://localhost:8500/ws/notifications/
```

### Send Message: Get Notifications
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
  "type": "notifications",
  "data": [
    {
      "id": 105,
      "notification_type": "vote",
      "actor": "john_doe",
      "actor_id": 1,
      "poll": 42,
      "poll_title": "What's your favorite programming language?",
      "message": "john_doe voted on your poll",
      "is_read": false,
      "created_at": "2026-03-09T10:05:00Z"
    },
    {
      "id": 104,
      "notification_type": "comment",
      "actor": "jane_smith",
      "actor_id": 2,
      "poll": 42,
      "poll_title": "What's your favorite programming language?",
      "message": "jane_smith commented on your poll",
      "is_read": false,
      "created_at": "2026-03-09T10:03:00Z"
    }
  ],
  "unread_count": 2
}
```

### Send Message: Mark Notification as Read
```json
{
  "action": "mark_as_read",
  "notification_id": 105
}
```

### Real-time Notification Push
```json
{
  "type": "send_notification",
  "notification": {
    "id": 106,
    "notification_type": "react",
    "actor": "admin_user",
    "message": "Someone reacted to your poll",
    "poll_id": 42,
    "timestamp": "2026-03-09T10:06:00Z"
  }
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "success": false,
  "message": "Invalid input format. Expected a list of topic IDs.",
  "error": {
    "code": "VALIDATION_ERROR",
    "details": {
      "topics": ["Provide either [1, 2, 3] or {\"topics\": [1, 2, 3]}"]
    }
  }
}
```

### 401 Unauthorized
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### 404 Not Found
```json
{
  "success": false,
  "message": "Poll not found.",
  "error": {
    "code": "NOT_FOUND",
    "details": {}
  }
}
```

### 500 Internal Server Error
```json
{
  "success": false,
  "message": "Error updating interests.",
  "error": {
    "code": "UNKNOWN_ERROR",
    "details": {
      "error": "Database connection error"
    }
  }
}
```

---

## cURL Examples

### Create Poll
```bash
curl -X POST http://localhost:8500/api/v1/polls/create/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Best programming language?",
    "duration": 1440,
    "privacy": "everyone",
    "options": [
      {"title": "Python"},
      {"title": "JavaScript"}
    ],
    "topics": [1]
  }'
```

### Vote on Poll
```bash
curl -X POST http://localhost:8500/api/v1/polls/42/vote/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "option_id": 156,
    "is_anonymous": false
  }'
```

### Update Interests
```bash
curl -X PUT http://localhost:8500/api/v1/accounts/profile/interests/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '[1, 2, 3]'
```

### Get Feed
```bash
curl -X GET http://localhost:8500/api/v1/polls/feed/?limit=20 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### WebSocket with wscat
```bash
# Install wscat: npm install -g wscat

# Connect to polls feed
wscat -c ws://localhost:8500/ws/polls/

# Send: get_feed action
> {"action": "get_feed", "limit": 20, "offset": 0}
```
