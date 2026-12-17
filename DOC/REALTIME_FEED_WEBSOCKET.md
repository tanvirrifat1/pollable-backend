# Real-time Feed WebSocket Guide

## Overview
The PollConsumer now integrates the smart feed algorithm directly into WebSocket connections, providing real-time personalized poll feeds with boosted poll prioritization.

## Connection
Connect to the WebSocket at: `ws://your-domain/ws/polls/`

## Actions

### 1. Get Personalized Feed
Get ranked polls based on:
- Boost status (boosted polls first)
- User interests
- Engagement (votes, reactions, comments)
- Recency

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
        "title": "What's your favorite color?",
        "user": "user@example.com",
        "image": "...",
        "privacy": "everyone",
        "created_at": "2026-03-08T10:30:00Z",
        "interactions_count": 45,
        "vote_count": 30,
        "react_count": 10,
        "comment_count": 5,
        "is_boosted": true,
        "boost_multiplier": 2.0
      }
    ],
    "pagination": {
      "offset": 0,
      "limit": 20,
      "total": 150,
      "has_more": true
    }
  }
}
```

### 2. Get Trending Polls
Get polls with highest engagement in recent time period

**Request:**
```json
{
  "action": "get_trending",
  "hours": 24,
  "limit": 10
}
```

**Response:**
```json
{
  "type": "trending_polls",
  "data": {
    "polls": [...],
    "hours": 24,
    "count": 10
  }
}
```

### 3. Get Boosted Polls
Get currently active boosted polls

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
    "polls": [...],
    "count": 10
  }
}
```

## Real-time Broadcasts

### Feed Update Notification
When new polls match user interests or boosts are created

**Incoming:**
```json
{
  "type": "feed_update_notification",
  "data": {
    "new_polls": 3,
    "total_feed": 150,
    "timestamp": "2026-03-08T10:45:00Z"
  }
}
```

### Poll Interaction Update
When someone votes, reacts, or comments on polls in the feed

**Incoming:**
```json
{
  "type": "poll_interaction",
  "poll_id": 1,
  "interaction_type": "vote",
  "actor": "user2@example.com",
  "content": null,
  "timestamp": "2026-03-08T10:42:00Z"
}
```

## JavaScript Example

```javascript
// Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/polls/');

ws.onopen = () => {
  console.log('Connected to polls feed');
  
  // Get personalized feed
  ws.send(JSON.stringify({
    action: 'get_feed',
    limit: 20,
    offset: 0
  }));
  
  // Get trending polls
  ws.send(JSON.stringify({
    action: 'get_trending',
    hours: 24,
    limit: 10
  }));
  
  // Get boosted polls
  ws.send(JSON.stringify({
    action: 'get_boosted',
    limit: 10
  }));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  
  if (message.type === 'feed') {
    console.log('Personalized feed:', message.data);
    displayFeed(message.data.polls);
  }
  
  if (message.type === 'feed_update_notification') {
    console.log('Feed updated! New polls available');
    // Refresh feed
    ws.send(JSON.stringify({
      action: 'get_feed',
      limit: 20,
      offset: 0
    }));
  }
  
  if (message.type === 'poll_interaction') {
    console.log(`${message.actor} ${message.interaction_type}d poll ${message.poll_id}`);
    // Update poll engagement counts
    updatePollCounts(message.poll_id);
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('Disconnected from polls feed');
};

function displayFeed(polls) {
  polls.forEach(poll => {
    const badge = poll.is_boosted ? '🚀 BOOSTED' : '';
    console.log(`${badge} ${poll.title} - ${poll.vote_count} votes, ${poll.react_count} reactions`);
  });
}

function updatePollCounts(pollId) {
  // Fetch updated poll details
  fetch(`/api/v1/polls/${pollId}/`)
    .then(r => r.json())
    .then(data => {
      // Update UI with new counts
      console.log(`Poll ${pollId} updated:`, data);
    });
}
```

## Python Example (Using websockets library)

```python
import asyncio
import json
import websockets

async def test_feed():
    uri = "ws://localhost:8000/ws/polls/"
    
    async with websockets.connect(uri) as websocket:
        # Get personalized feed
        await websocket.send(json.dumps({
            "action": "get_feed",
            "limit": 20,
            "offset": 0
        }))
        
        # Listen for messages
        async for message in websocket:
            data = json.loads(message)
            print(f"Received {data['type']}:")
            print(json.dumps(data, indent=2))
            
            if data['type'] == 'feed':
                # Display polls
                for poll in data['data']['polls']:
                    print(f"- {poll['title']} (votes: {poll['vote_count']})")

asyncio.run(test_feed())
```

## Mobile (Flutter/Dart) Example

```dart
import 'package:web_socket_channel/web_socket_channel.dart';
import 'dart:convert';

void main() {
  final channel = WebSocketChannel.connect(
    Uri.parse('ws://localhost:8000/ws/polls/'),
  );
  
  // Get feed
  channel.sink.add(jsonEncode({
    'action': 'get_feed',
    'limit': 20,
    'offset': 0
  }));
  
  // Listen for messages
  channel.stream.listen((message) {
    final data = jsonDecode(message);
    
    if (data['type'] == 'feed') {
      final polls = data['data']['polls'];
      polls.forEach((poll) {
        print('${poll['title']} - votes: ${poll['vote_count']}');
      });
    }
    
    if (data['type'] == 'feed_update_notification') {
      print('Feed updated! Refresh to see new polls');
    }
  });
}
```

## Features

### Personalization
- Feed is personalized based on user's interaction history
- Polls matching user interests are prioritized
- Anonymous users get general feed based on trending

### Boost Integration
- Boosted polls appear higher in the feed (2x multiplier by default)
- Boost visibility increases based on engagement
- Fresh boosts get immediate visibility

### Real-time Updates
- Users automatically receive notifications when:
  - New polls match their interests
  - Polls they're viewing get new votes/reactions/comments
  - New boosted polls become available
  - Trending polls change

### Pagination
- All endpoints support limit/offset pagination
- `has_more` flag indicates if more results available
- Default limit: 20 polls, Max: 100

## Error Handling

**Error Response:**
```json
{
  "type": "error",
  "message": "Invalid JSON"
}
```

## Performance Tips

1. **Batch Requests**: Request multiple data types (feed, trending, boosted) in one connection
2. **Pagination**: Use offset/limit to manage large datasets
3. **Subscriptions**: Feed updates auto-subscribe after get_feed request
4. **Debounce**: Debounce rapid polling for same data
5. **Caching**: Cache poll data locally and merge with real-time updates

## WebSocket vs REST API

| Feature | WebSocket | REST API |
|---------|-----------|----------|
| Real-time updates | ✅ Yes | ❌ No |
| Push notifications | ✅ Yes | ❌ Poll required |
| Feed algorithm | ✅ Integrated | ✅ Separate endpoint |
| Bandwidth | ✅ Lower | ❌ Higher |
| Latency | ✅ Lower | ❌ Higher |
| Complexity | ⚠️ Moderate | ✅ Simple |

**Recommendation**: Use WebSocket for mobile apps and real-time dashboards, REST API for simple integrations.
