# Poll Boost & Smart Feed Algorithm

## Overview
This system implements a smart feed algorithm that ranks polls based on multiple factors including boosts, user interests, engagement (votes/reactions), and recency.

## Components

### 1. Poll Boost Model (`billing/models.py`)
Allows poll creators to promote their polls for increased visibility.

**Fields:**
- `poll`: OneToOneField to Poll
- `user`: ForeignKey to user who created the boost
- `boost_duration_days`: Number of days to boost (default: 7)
- `boost_multiplier`: Visibility multiplier (default: 2.0x)
- `status`: 'active' | 'expired' | 'canceled'
- `started_at`: When boost started
- `expires_at`: When boost expires

**Methods:**
- `is_active()`: Check if boost is still active
- `expire_boost()`: Manually expire the boost

### 2. Feed Algorithm (`polls/feed_algorithm.py`)
Intelligent ranking system for poll feeds.

**Ranking Factors:**
1. **Boost (Weight: 1000x)** - Highest priority
   - Active boosted polls appear first
   - Multiplied by boost_multiplier (2.0x by default)

2. **User Interests (Weight: 100x)** - Second priority
   - Polls with topics user has interacted with
   - Calculated from user's voting/reaction history

3. **Engagement (Weight: 50x)** - Third priority
   - Vote weight: 2x
   - Reaction weight: 1.5x
   - Comment weight: 1x
   - Formula: (votes * 2) + (reactions * 1.5) + (comments * 1)

4. **Recency (Weight: 10x)** - Lower priority
   - Fresh polls (0-24 hours): 100 points
   - 7 days old: 50 points
   - 30 days old: 10 points
   - Older: 10 points

**Total Score Formula:**
```
score = (boost_score * 1000 * multiplier) +
        (engagement * 50) +
        (interest_score * 100) +
        (recency_score * 10)
```

### 3. API Endpoints

#### Feed Endpoints

**GET /api/v1/polls/feed/**
Get personalized ranked feed of polls

Parameters:
- `limit`: Number of polls (max: 100, default: 20)
- `offset`: Pagination offset (default: 0)

Response:
```json
{
  "success": true,
  "data": {
    "polls": [...],
    "pagination": {
      "offset": 0,
      "limit": 20,
      "total": 150,
      "has_more": true
    }
  }
}
```

**GET /api/v1/polls/trending/**
Get trending polls (high engagement recently)

Parameters:
- `hours`: Time range in hours (default: 24)
- `limit`: Number of polls (max: 50, default: 10)

**GET /api/v1/polls/boosted/**
Get currently boosted polls

Parameters:
- `limit`: Number of polls (max: 50, default: 10)

#### Boost Management Endpoints

**POST /api/v1/billing/boost/**
Create a boost for a poll

Request:
```json
{
  "poll_id": 123,
  "duration_days": 7
}
```

Response:
```json
{
  "success": true,
  "data": {
    "id": 45,
    "poll": 123,
    "poll_title": "What's your favorite color?",
    "user": 1,
    "user_name": "user@example.com",
    "boost_duration_days": 7,
    "boost_multiplier": 2.0,
    "status": "active",
    "started_at": "2026-03-08T10:30:00Z",
    "expires_at": "2026-03-15T10:30:00Z",
    "is_active": true,
    "time_remaining": 168.5
  }
}
```

**GET /api/v1/billing/boost/**
Get all boosts by current user

**GET /api/v1/billing/boost/<poll_id>/**
Get boost details for a specific poll

**POST /api/v1/billing/boost/<poll_id>/cancel/**
Cancel an active boost

## Usage Flow

### For Poll Creators

1. Create a poll via `POST /api/v1/polls/`
2. (Optional) Boost the poll via `POST /api/v1/billing/boost/`
3. Monitor engagement via analytics endpoints
4. Cancel boost if needed via `POST /api/v1/billing/boost/<poll_id>/cancel/`

### For Users

1. Browse personalized feed via `GET /api/v1/polls/feed/`
2. See trending polls via `GET /api/v1/polls/trending/`
3. Discover boosted polls via `GET /api/v1/polls/boosted/`
4. Vote, react, or comment on polls
5. Your interactions improve feed personalization

## Algorithm Examples

### Example 1: Boosted Poll
```
Poll A (Boosted):
- Boost score: 1000 * 2.0 = 2000
- Engagement: (50 votes * 2) + (30 reacts * 1.5) = 145 → 145 * 50 = 7,250
- Interest: 100 * 100 = 10,000 (user interested)
- Recency: 95 (fresh poll) * 10 = 950
- Total Score: 2000 + 7250 + 10000 + 950 = 20,200
```

### Example 2: High Engagement Non-Boosted
```
Poll B (Not Boosted):
- Boost score: 0
- Engagement: (200 votes * 2) + (150 reacts * 1.5) = 625 → 625 * 50 = 31,250
- Interest: 0 (not user's interest)
- Recency: 70 (week old) * 10 = 700
- Total Score: 0 + 31250 + 0 + 700 = 31,950
```

Result: Poll B ranks higher due to massive engagement, but boosted polls still get priority for traffic.

## Database Schema

### PollBoost Table
```
id          | INT PRIMARY KEY
poll_id     | INT FOREIGN KEY (polls.Poll)
user_id     | INT FOREIGN KEY (accounts.CustomUser)
boost_duration_days | INT
boost_multiplier    | FLOAT
status             | VARCHAR
started_at         | DATETIME
expires_at         | DATETIME
created_at         | DATETIME
updated_at         | DATETIME
```

## Performance Considerations

1. **Caching**: Consider caching feed results for frequently accessed users
2. **Database Indexes**: Boost status and poll creation date are indexed
3. **Query Optimization**: Prefetch related interactions and topics
4. **Pagination**: Always use pagination to limit memory usage

## Future Enhancements

1. **Premium Boost Tiers**: Different boost levels with different multipliers
2. **Targeted Boost**: Boost to specific user demographics
3. **Time-based Pricing**: Different prices based on time slots
4. **Boost Analytics**: Track impressions, clicks, and ROI
5. **A/B Testing**: Test different boost configurations
6. **Dynamic Weights**: Machine learning to optimize weights based on user behavior

## Admin Interface

All models have admin interfaces in `billing/admin.py` for easy management:
- Create/edit/delete boosts
- Monitor active boosts
- View boost history
- Generate reports

Access at: `/admin/billing/pollboost/`
