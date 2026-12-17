# Facebook-Style Feed Algorithm - Design & Implementation

**File**: `polls/feed_algorithm.py`

---

## 🎯 Overview

The feed algorithm now implements a **Facebook-style** feed that:
- ✅ Mixes boosted polls throughout the feed (not all at top)
- ✅ Shows polls based on topics user follows/interacts with
- ✅ Includes recent popular polls (high engagement)
- ✅ Adds randomization so each call returns slightly different order
- ✅ Includes discovery factor for variety

---

## 📊 4-Factor Scoring System

Each poll receives a score based on:

### 1. 🚀 Boost Factor (BOOST_WEIGHT = 1000)
- Polls with active boost get highest multiplier
- Example: Boosted poll score = 1000 × boost_multiplier
- **Mixed throughout** feed (30% of visible polls are boosted)

### 2. 💬 Engagement Factor (ENGAGEMENT_WEIGHT = 50)
- Votes = 2x weight (most important interaction)
- Reactions = 1.5x weight
- Comments = 1x weight
- Formula: `(votes × 2 + reactions × 1.5 + comments × 1) × 50`

### 3. ❤️ Interest Factor (INTEREST_WEIGHT = 100)
- Matches poll topics with user's interest topics
- User interests come from topics they interact with
- Formula: `matching_topics_count × 50 × 100`

### 4. ⏰ Recency Factor (RECENCY_WEIGHT = 10)
- Recent polls score higher
- Score decreases as poll ages
- Fresh (0-24h) = 100
- 7 days = 50
- 30 days = 10
- Formula: `recency_score × 10`

---

## 🎲 Discovery Factor & Randomization

### Discovery Boost
```python
discovery_boost = random.uniform(0, 0.2)  # 0-20% random boost
final_score = base_score * (1 + discovery_boost)
```

**Why?** To ensure:
- Different results on each call (like Facebook)
- Users discover new polls instead of seeing same order
- Fresh content is presented to different users differently

### Mix Strategy
```python
mixed_polls = _mix_feed(scored_polls, boosted_poll_ids)
```

- **70% regular polls** (high engagement, user interests, recent)
- **30% boosted polls** (from paid promotion)
- **Distributed throughout** instead of bunching boosted at top

**Example Feed Order:**
```
Position 1: Regular poll (trending, 500 votes)
Position 2: Boosted poll (paid, 100 votes) ← Earns revenue
Position 3: Regular poll (user interest, 80 votes)
Position 4: Regular poll (recent, 40 votes)
Position 5: Boosted poll (paid, 60 votes) ← Mixed throughout
...
```

---

## 🔄 Algorithm Flow

```
1. GET /ws/polls/ or /api/polls/feed/
   ↓
2. FeedAlgorithm.get_ranked_feed(user, limit=20, offset=0)
   ↓
3. Query non-draft visible polls
   ├─ Privacy = 'everyone' or 'only_following'
   └─ Prefetch interactions for performance
   ↓
4. For each poll, calculate:
   ├─ Boost score (if poll is boosted)
   ├─ Engagement score (votes + reactions + comments)
   ├─ Interest score (topic match with user interests)
   ├─ Recency score (age of poll)
   └─ Add random discovery boost (0-20%)
   ↓
5. Sort by final_score (with randomization)
   ↓
6. Mix feed (70/30 regular/boosted distribution)
   ↓
7. Apply pagination (offset + limit)
   ↓
8. Return { polls, total, has_more, scored_data }
   ↓
9. WebSocket sends to client in real-time
```

---

## 📈 Score Examples

### Example 1: High-Engagement Regular Poll
```
Title: "Best programming language?"
Engagement: 95 votes + 156 reactions + 23 comments = 455 points
Interest: 2 matching topics × 50 × 100 = 10,000 points
Recency: 12 hours old = 95 points × 10 = 950 points
Boosted: No = 0 points
Discovery boost: 15% = final_score × 1.15

Base score: (455 × 50) + 10,000 + 950 = 33,700
Final score: 33,700 × 1.15 = 38,755
Position: ~5-10 (top, but boosted polls mixed in)
```

### Example 2: Boosted Poll (Lower Engagement)
```
Title: "Sponsored poll about new product"
Engagement: 10 votes + 20 reactions + 2 comments = 45 points
Interest: 0 matching topics = 0 points
Recency: 2 hours old = 99 points × 10 = 990 points
Boosted: Active boost × 2.0 multiplier = 1000 × 2.0 = 2,000 points
Discovery boost: 8% = final_score × 1.08

Base score: (45 × 50) + 0 + 990 + 2,000 = 4,240
Final score: 4,240 × 1.08 = 4,579
Position: Mixed throughout (boosted placement strategy)
```

### Example 3: Recent Popular Poll
```
Title: "Breaking news poll"
Engagement: 250 votes + 400 reactions + 50 comments = 1,000 points
Interest: 0 matching topics = 0 points
Recency: 1 hour old = 100 points × 10 = 1,000 points
Boosted: No = 0 points
Discovery boost: 3% = final_score × 1.03

Base score: (1,000 × 50) + 1,000 = 51,000
Final score: 51,000 × 1.03 = 52,530
Position: Top (naturally trending)
```

---

## 🛠️ Key Features

### ✅ User Interests
```python
def get_user_interests(user):
    """Topics user has interacted with"""
    user_topics = PollTopic.objects.filter(
        poll__interactions__user=user
    ).values_list('topic_id', flat=True).distinct()
    return list(user_topics)
```

### ✅ Engagement Calculation
```python
def calculate_engagement_score(poll):
    vote_count = poll.interactions.filter(type='vote').count()
    react_count = poll.interactions.filter(type='react').count()
    comment_count = poll.interactions.filter(type='comment').count()
    return (vote_count * 2) + (react_count * 1.5) + (comment_count * 1)
```

### ✅ Recency Decay
```python
def calculate_recency_score(poll):
    age_hours = (now - poll.created_at).total_seconds() / 3600
    if age_hours <= 24: return 100
    elif age_hours <= 168: return 100 - ((age_hours - 24) / 144 * 50)
    elif age_hours <= 720: return 50 - ((age_hours - 168) / 552 * 40)
    else: return 10
```

### ✅ Feed Mixing (Facebook Style)
```python
def _mix_feed(scored_polls, boosted_poll_ids, boosted_ratio=0.3):
    """Distribute boosted/regular throughout feed"""
    boosted = [p for p in scored_polls if p['is_boosted']]
    regular = [p for p in scored_polls if not p['is_boosted']]
    
    # Interleave at ratio 30% boosted / 70% regular
    # Instead of showing all boosted first
```

---

## 💰 Business Model

The algorithm supports monetization:

1. **Organic reach**: High engagement + user interests
2. **Paid boost**: Promoted polls get multiplier + distributed reach
3. **Mix ratio**: 70/30 ensures free polls still visible
4. **Fair distribution**: Boosted not monopolizing top spot

---

## 🔌 API Response Example

```json
{
  "polls": [
    {
      "id": 1,
      "title": "Best programming language?",
      "vote_count": 95,
      "comment_count": 23,
      "react_count": 156,
      "topics": ["Technology", "Programming"],
      "user_username": "john"
    },
    {
      "id": 42,
      "title": "Sponsored: New Product Poll",
      "vote_count": 10,
      "comment_count": 2,
      "react_count": 20,
      "topics": ["Sponsored"],
      "user_username": "brand"
    }
  ],
  "pagination": {
    "offset": 0,
    "limit": 20,
    "total": 523,
    "has_more": true
  }
}
```

---

## 📊 Each Call Returns Different Order

Since randomization is built in:

### Call 1:
```
Position 1: Poll A (base_score: 50,000, random: +12%) = 56,000
Position 2: Poll B (base_score: 48,000, random: +5%) = 50,400
Position 3: Poll C (base_score: 40,000, random: +18%) = 47,200
```

### Call 2 (Same user, 5 minutes later):
```
Position 1: Poll A (base_score: 50,000, random: +8%) = 54,000 ← Different random
Position 2: Poll C (base_score: 40,000, random: +14%) = 45,600 ← Moved up
Position 3: Poll B (base_score: 48,000, random: +2%) = 48,960 ← Moved down
```

**Result**: Users see different feeds, better discovery!

---

## 🚀 Performance Optimization

```python
polls = Poll.objects.filter(...)\
    .select_related('user')\
    .prefetch_related('poll_topics', 'interactions')
```

- **select_related**: Loads user in single query (1-to-1 relation)
- **prefetch_related**: Loads topics + interactions in 2 extra queries (N-to-M relations)
- **Total**: 3 queries max instead of 1 + N queries

---

## 🎯 Testing the Algorithm

```python
# Test with authentication
from rest_framework.test import APIClient
from django.test import TestCase

client = APIClient()
client.force_authenticate(user=test_user)

# Get feed
response = client.get('/ws/polls/', data={'action': 'get_feed', 'limit': 20})
polls1 = response.json()['data']['polls']

# Get feed again (should have different order due to randomization)
response = client.get('/ws/polls/', data={'action': 'get_feed', 'limit': 20})
polls2 = response.json()['data']['polls']

# Verify different randomization
assert polls1[0]['id'] != polls2[0]['id']  # Different order
assert len(polls1) == len(polls2) == 20   # Same count
```

---

## 📝 Algorithm Scoring Weights

| Factor | Weight | Purpose |
|--------|--------|---------|
| BOOST_WEIGHT | 1000 | Highest - paid promotion |
| ENGAGEMENT_WEIGHT | 50 | High - popular polls |
| INTEREST_WEIGHT | 100 | Medium - user relevance |
| RECENCY_WEIGHT | 10 | Low - freshness bonus |
| Discovery_boost | 0-20% | Randomization for variety |

---

## 🔧 How to Customize

```python
# In feed_algorithm.py

BOOST_WEIGHT = 1000      # Increase for higher paid visibility
ENGAGEMENT_WEIGHT = 50   # Increase to favor popular polls
INTEREST_WEIGHT = 100    # Increase for better personalization
RECENCY_WEIGHT = 10      # Increase to favor fresh content

# In _mix_feed() method
boosted_ratio=0.3  # Change 30% to different ratio (0.2 = 20%, 0.4 = 40%)
```

---

**Status**: ✅ Production ready  
**Like**: Facebook algorithm  
**Features**: Personalized + monetized + randomized  
**Last Updated**: March 11, 2026
