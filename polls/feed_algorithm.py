"""
Feed Algorithm for Poll Timeline
This module implements a smart algorithm to rank and order polls based on:
1. Boost status (boosted polls appear throughout feed)
2. User interests (topic similarity)
3. Engagement (votes, reactions, comments) 
4. Recency (newer polls higher priority)
5. Discovery (random recent posts for variety)
6. Randomization (non-deterministic results like Facebook)
"""

from django.utils import timezone
from django.db.models import Count, Case, When, Value, IntegerField, FloatField, ExpressionWrapper
from datetime import timedelta
from polls.models import Poll, PollTopic
import random


class FeedAlgorithm:
    """
    Smart feed ranking algorithm considering multiple factors
    """
    
    # Scoring weights
    BOOST_WEIGHT = 500  # Boosted polls get boost but not overwhelming
    RECENCY_WEIGHT = 400  # HIGH: Fresh posts should dominate
    ENGAGEMENT_WEIGHT = 30  # Engagement matters but secondary
    INTEREST_WEIGHT = 50  # User interests matter
    
    @staticmethod
    def get_user_interests(user):
        """Get topics the user is interested in"""
        if not user or not user.is_authenticated:
            return []
        
        # Get topics from user's likes/interactions
        user_topics = PollTopic.objects.filter(
            poll__interactions__user=user
        ).values_list('topic_id', flat=True).distinct()
        
        return list(user_topics)
    
    @staticmethod
    def calculate_engagement_score(poll):
        """Calculate engagement score for a poll"""
        try:
            # Count votes
            vote_count = poll.interactions.filter(type='vote').count()
            
            # Count reactions
            react_count = poll.interactions.filter(type='react').count()
            
            # Count comments
            comment_count = poll.interactions.filter(type='comment').count()
            
            # Total engagement with weights
            engagement = (vote_count * 2) + (react_count * 1.5) + (comment_count * 1)
            return engagement
        except:
            return 0
    
    @staticmethod
    def calculate_recency_score(poll):
        """Calculate recency score (newer polls score higher)"""
        now = timezone.now()
        age_hours = (now - poll.created_at).total_seconds() / 3600
        
        # Score decreases as poll gets older
        # Fresh poll (0-24 hours) = 100
        # 7 days old = 50
        # 30 days old = 10
        if age_hours <= 24:
            return 100
        elif age_hours <= 168:  # 7 days
            return 100 - ((age_hours - 24) / (168 - 24) * 50)
        elif age_hours <= 720:  # 30 days
            return 50 - ((age_hours - 168) / (720 - 168) * 40)
        else:
            return 10
    
    @staticmethod
    def calculate_interest_score(poll, user_interests):
        """Calculate score based on user interests"""
        if not user_interests:
            return 0
        
        # Get poll topics
        poll_topics = PollTopic.objects.filter(poll=poll).values_list('topic_id', flat=True)
        
        # Count matching topics
        matching_topics = set(poll_topics) & set(user_interests)
        
        # Score based on how many topics match
        interest_score = len(matching_topics) * 50
        return interest_score
    
    @staticmethod
    def _visibility_filter(user):
        """Polls a viewer may see in the feed: public ones, plus followers-only polls
        from people they follow (and their own). Anonymous viewers see public polls only."""
        from django.db.models import Q
        from social.models import UserRelationship
        visible = Q(privacy='everyone')
        if user is not None and getattr(user, 'is_authenticated', False):
            following = UserRelationship.objects.filter(
                sender=user, status='active'
            ).values_list('receiver_id', flat=True)
            visible |= Q(privacy='only_following') & (Q(user_id__in=following) | Q(user=user))
        return visible

    @classmethod
    def get_ranked_feed(cls, user=None, limit=20, offset=0):
        """
        Get ranked feed of polls with smart algorithm (Facebook-style)
        
        Factors:
        1. Boosted polls (mixed throughout feed, not just at top)
        2. User interests (topics they follow/interact with)
        3. Engagement (votes, reactions, comments)
        4. Recency (newer polls score higher)
        5. Discovery (random recent polls for variety)
        6. Randomization (add randomness so each call returns slightly different order)
        
        Design: Like Facebook feed - shows mix of:
        - Boosted polls from paying users
        - Polls from topics user follows
        - Popular polls (high engagement)
        - Recent polls with some randomization for discovery
        """
        from billing.models import PollBoost
        
        # Base query - get non-draft, visible polls (exclude poll_of_the_day)
        polls = Poll.objects.filter(
            cls._visibility_filter(user),
            is_draft=False,
            poll_of_the_day=False  # Exclude poll of the day from regular feed
        ).select_related('user').prefetch_related('poll_topics', 'interactions')
        
        # Get user interests if user provided
        user_interests = cls.get_user_interests(user) if user else []
        
        # Get currently boosted polls
        boosted_poll_ids = set(
            PollBoost.objects.filter(
                status='active',
                expires_at__gt=timezone.now()
            ).values_list('poll_id', flat=True)
        )
        
        # Calculate scores in Python (for complex logic)
        scored_polls = []
        
        for poll in polls:
            score = 0
            
            # 1. Recency score (HIGHEST PRIORITY - newer posts on top)
            recency = cls.calculate_recency_score(poll)
            score += recency * cls.RECENCY_WEIGHT
            
            # 2. Engagement score (secondary)
            engagement = cls.calculate_engagement_score(poll)
            score += engagement * cls.ENGAGEMENT_WEIGHT
            
            # 3. Interest score (topics user follows)
            interest = cls.calculate_interest_score(poll, user_interests)
            score += interest * cls.INTEREST_WEIGHT
            
            # 4. Boost score (mixed throughout, not dominant)
            is_boosted = poll.id in boosted_poll_ids
            if is_boosted:
                # Boosted polls get boost but recency still matters
                boost_obj = PollBoost.objects.filter(poll=poll).first()
                multiplier = boost_obj.boost_multiplier if boost_obj else 1
                score += cls.BOOST_WEIGHT * multiplier
            
            # 5. Discovery factor - moderate random boost for variety
            # Add small random factor so results vary each call but fresh posts still dominate
            discovery_boost = random.uniform(0, 0.15)
            
            scored_polls.append({
                'poll': poll,
                'base_score': score,
                'discovery_boost': discovery_boost,
                'final_score': score * (1 + discovery_boost),
                'engagement': engagement,
                'interest': interest,
                'recency': recency,
                'is_boosted': is_boosted
            })
        
        # Sort by final score descending (with randomization built in)
        scored_polls.sort(key=lambda x: x['final_score'], reverse=True)
        
        # Mix strategy: Ensure boosted polls are distributed throughout
        # Don't bunch them all at top like traditional algorithm
        mixed_polls = cls._mix_feed(scored_polls, boosted_poll_ids)
        
        # Apply infinite scroll (no traditional pagination like Facebook)
        total = len(mixed_polls)
        paginated_polls = mixed_polls[offset:offset + limit]
        
        return {
            'polls': [item['poll'] for item in paginated_polls],
            'scored_data': paginated_polls,  # For debugging/analytics
            'offset': offset,
            'limit': limit,
            'has_more': (offset + limit) < total
        }
    
    @staticmethod
    def _mix_feed(scored_polls, boosted_poll_ids, boosted_ratio=0.25):
        """
        Mix boosted and regular polls throughout feed like Facebook
        
        Strategy:
        - Sort all polls by score (fresh posts on top)
        - Insert boosted posts at regular intervals throughout
        - Creates organic-looking feed with good boost distribution
        
        Ratio: ~25% boosted, ~75% regular (can be tweaked)
        """
        boosted = [p for p in scored_polls if p['is_boosted']]
        regular = [p for p in scored_polls if not p['is_boosted']]
        
        # If no boosted or no regular, return as-is
        if not boosted or not regular:
            return scored_polls
        
        # Calculate insertion interval
        # Insert one boosted post every N regular posts
        total_posts = len(scored_polls)
        insert_interval = max(2, int(1.0 / boosted_ratio))  # ~every 4 posts for 25% ratio
        
        mixed = []
        regular_idx = 0
        boost_idx = 0
        post_count = 0
        
        while regular_idx < len(regular) or boost_idx < len(boosted):
            # Insert boosted post at intervals
            if post_count > 0 and post_count % insert_interval == 0 and boost_idx < len(boosted):
                mixed.append(boosted[boost_idx])
                boost_idx += 1
            elif regular_idx < len(regular):
                mixed.append(regular[regular_idx])
                regular_idx += 1
            elif boost_idx < len(boosted):
                mixed.append(boosted[boost_idx])
                boost_idx += 1
            
            post_count += 1
        
        return mixed
    
    @classmethod
    def get_trending_polls(cls, hours=24, limit=10):
        """Get trending polls (high engagement recently)"""
        cutoff_time = timezone.now() - timedelta(hours=hours)
        
        polls = Poll.objects.filter(
            is_draft=False,
            privacy='everyone',
            created_at__gte=cutoff_time,
            poll_of_the_day=False
        ).annotate(
            total_engagement=Count('interactions')
        ).order_by('-total_engagement')[:limit]
        
        return polls
    
    @classmethod
    def get_boosted_polls(cls, limit=10):
        """Get currently active boosted polls"""
        from billing.models import PollBoost
        
        boosted_polls = Poll.objects.filter(
            boost__status='active',
            boost__expires_at__gt=timezone.now(),
            is_draft=False,
            poll_of_the_day=False
        ).order_by('-boost__created_at')[:limit]
        
        return boosted_polls

    @classmethod
    def get_feed_count(cls, user=None):
        """Get total count of polls for feed pagination"""
        from billing.models import PollBoost
        
        # Base query - get non-draft, visible polls (exclude poll_of_the_day)
        polls = Poll.objects.all().filter(
            cls._visibility_filter(user),
            is_draft=False,
            poll_of_the_day=False  # Exclude poll of the day from regular feed
        )
        
        return polls.count()