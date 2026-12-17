import json
from urllib.parse import unquote

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import CustomUser
from accounts.serializers import ProfileSerializer
from accounts.serializers import ProfileSerializer

from .models import Poll, PollInteraction
from .serializers import PollDemographicsSerializer, PollSerializer
from .feed_algorithm import FeedAlgorithm


async def get_user_from_token(scope):
    """Extract and validate JWT token from websocket query string."""
    try:
        query_string = scope.get("query_string", b"").decode()
        token = None

        for param in query_string.split("&"):
            if param.startswith("token="):
                token = unquote(param.split("=", 1)[1])
                break

        if not token:
            return AnonymousUser()

        access_token = AccessToken(token)
        user_id = access_token["user_id"]

        @database_sync_to_async
        def _get_user():
            return get_user_model().objects.get(id=user_id)

        return await _get_user()
    except Exception:
        return AnonymousUser()


class PollConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            self.user = await get_user_from_token(self.scope)

        self.room_group_name = "polls_updates"
        
        # Add to broadcast group - all poll updates come here
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Send connection established message
        await self.send(json.dumps({
            "type": "connection_established",
            "message": "Connected to poll updates"
        }))
        
        # Send poll of the day if exists (only once on connection)
        poll_of_day = await self.get_poll_of_the_day()
        if poll_of_day:
            await self.send(json.dumps({
                "type": "poll_of_the_day",
                "data": poll_of_day
            }))

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        # Remove from broadcast group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            if action == 'get_feed':
                await self.handle_get_feed(data)
            elif action == 'get_trending':
                await self.handle_get_trending(data)
            elif action == 'get_boosted':
                await self.handle_get_boosted(data)
            elif action == 'get_following':
                await self.handle_get_following(data)
            elif action == 'get_latest':
                await self.handle_get_latest(data)
            elif action == 'search_polls':
                await self.handle_search_polls(data)
            elif action == 'get_my_drafts':
                await self.handle_get_my_drafts(data)
            elif action == 'get_poll_demographics':
                await self.handle_get_demographics(data)
            elif action == 'get_poll_insights':
                await self.handle_get_insights(data)
            elif action == 'get_comment_people':
                await self.handle_get_comment_people(data)
            elif action == 'get_react_people':
                await self.handle_get_react_people(data)
            elif action == 'get_vote_breakdown':
                await self.handle_get_vote_breakdown(data)
            else:
                await self.send_error("Unknown action")
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")
        except Exception as e:
            await self.send_error(str(e))

    async def handle_get_feed(self, data):
        """Get personalized feed with circular pagination"""
        limit = min(int(data.get('limit', 20)), 100)
        offset = int(data.get('offset', 0))
        
        user = self.user if self.user.is_authenticated else None

        # total count lagbe
        total_count = await self.get_feed_count(user=user)

        # circular offset
        if total_count > 0:
            offset = offset % total_count
        else:
            offset = 0
        print(f"Fetching feed for user: {user}, limit: {limit}, offset: {offset}, total_count: {total_count}")

        feed_data = await self.get_ranked_feed(
            user=user,
            limit=limit,
            offset=offset
        )

        await self.send(json.dumps({
            "type": "feed",
            "data": feed_data
        }))
    

    async def handle_get_trending(self, data):
        """Get trending polls"""
        hours = int(data.get('hours', 50))
        limit = min(int(data.get('limit', 10)), 50)
        
        trending = await self.get_trending_polls(hours=hours, limit=limit)
        
        await self.send(json.dumps({
            "type": "trending_polls",
            "data": trending
        }))
    
    async def handle_get_boosted(self, data):
        """Get boosted polls"""
        limit = min(int(data.get('limit', 10)), 50)
        
        boosted = await self.get_boosted_polls(limit=limit)
        
        await self.send(json.dumps({
            "type": "boosted_polls",
            "data": boosted
        }))

    async def handle_get_following(self, data):
        """Get polls from users the authenticated user is following"""
        if not self.user.is_authenticated:
            await self.send_error("Authentication required for following polls")
            return
        
        limit = min(int(data.get('limit', 20)), 100)
        offset = int(data.get('offset', 0))
        
        following_polls = await self.get_following_polls(limit=limit, offset=offset)
        
        await self.send(json.dumps({
            "type": "following_polls",
            "data": following_polls
        }))
    
    async def handle_get_latest(self, data):
        """Get latest polls"""
        limit = min(int(data.get('limit', 20)), 100)
        offset = int(data.get('offset', 0))
        
        latest = await self.get_latest_polls(limit=limit, offset=offset)
        
        await self.send(json.dumps({
            "type": "latest_polls",
            "data": latest
        }))
    
    async def handle_search_polls(self, data):
        """Search polls by title, description, or tags"""
        query = data.get('query', '').strip()
        if not query:
            await self.send_error("query parameter is required")
            return
        
        limit = min(int(data.get('limit', 20)), 100)
        offset = int(data.get('offset', 0))
        
        search_results = await self.search_polls_data(query=query, limit=limit, offset=offset)
        
        await self.send(json.dumps({
            "type": "search_results",
            "query": query,
            "data": search_results
        }))

    async def handle_get_my_drafts(self, data):
        """Get authenticated user's draft polls"""
        # Accept page/page_size, or limit/offset (what the app sends).
        try:
            if 'limit' in data:
                page_size = max(1, min(int(data.get('limit') or 10), 100))
                page = int(data.get('offset') or 0) // page_size + 1
            else:
                page_size = max(1, min(int(data.get('page_size', 10)), 100))
                page = max(1, int(data.get('page', 1)))
        except (TypeError, ValueError):
            page, page_size = 1, 10
        drafts = await self.get_my_drafts_data(page=page, page_size=page_size)
        
        await self.send(json.dumps({
            "type": "my_drafts",
            "data": drafts
        }))

    async def handle_get_demographics(self, data):
        """Get poll demographics"""
        poll_id = data.get('poll_id')
        if not poll_id:
            await self.send_error("poll_id is required")
            return
        
        demographics = await self.get_poll_demographics(poll_id)
        await self.send(json.dumps({
            "type": "poll_demographics",
            "poll_id": poll_id,
            "data": demographics
        }))

    async def handle_get_insights(self, data):
        """Get poll insights"""
        poll_id = data.get('poll_id')
        if not poll_id:
            await self.send_error("poll_id is required")
            return
        
        insights = await self.get_poll_insights(poll_id)
        await self.send(json.dumps({
            "type": "poll_insights",
            "poll_id": poll_id,
            "data": insights
        }))

    async def handle_get_comment_people(self, data):
        """Get people who commented on poll"""
        poll_id = data.get('poll_id')
        if not poll_id:
            await self.send_error("poll_id is required")
            return
        
        page = data.get('page', 1)
        page_size = data.get('page_size', 20)
        
        comments_data = await self.get_comment_people(poll_id, page, page_size)
        await self.send(json.dumps({
            "type": "comment_people",
            "poll_id": poll_id,
            "data": comments_data
        }))

    async def handle_get_react_people(self, data):
        """Get people who reacted on poll"""
        poll_id = data.get('poll_id')
        if not poll_id:
            await self.send_error("poll_id is required")
            return
        
        page = data.get('page', 1)
        page_size = data.get('page_size', 20)
        
        reacts_data = await self.get_react_people(poll_id, page, page_size)
        await self.send(json.dumps({
            "type": "react_people",
            "poll_id": poll_id,
            "data": reacts_data
        }))

    async def handle_get_vote_breakdown(self, data):
        """Get detailed vote breakdown by option"""
        poll_id = data.get('poll_id')
        if not poll_id:
            await self.send_error("poll_id is required")
            return
        
        breakdown = await self.get_vote_breakdown(poll_id)
        await self.send(json.dumps({
            "type": "vote_breakdown",
            "poll_id": poll_id,
            "data": breakdown
        }))

    async def poll_created(self, event):
        """Broadcast new poll to all connected users"""
        await self.send(json.dumps({
            "type": "new_poll",
            "data": event['data']
        }))

    async def poll_updated(self, event):
        """Broadcast poll update (vote, react, comment, etc.) to all connected users"""
        await self.send(json.dumps({
            "type": "poll_updated",
            "poll_id": event['poll_id'],
            "interaction_type": event.get('interaction_type'),
            "data": event['data']
        }))

    async def poll_interaction(self, event):
        """Broadcast poll interaction to all connected users"""
        await self.send(json.dumps({
            "type": "poll_interaction",
            "poll_id": event['poll_id'],
            "interaction_type": event['interaction_type'],
            "actor": event.get('actor'),
            "content": event.get('content'),
            "data": event.get('data')
        }))
    
    async def feed_update(self, event):
        """Broadcast feed update when new polls or boosts arrive"""
        await self.send(json.dumps({
            "type": "feed_update_notification",
            "data": event['data'],
            "timestamp": timezone.now().isoformat()
        }))

    @database_sync_to_async
    def get_my_drafts_data(self, page=1, page_size=10):
        """Fetch authenticated user's draft polls"""
        if not self.user.is_authenticated:
            return {'error': 'Authentication required', 'polls': []}
        
        queryset = Poll.objects.filter(user=self.user, is_draft=True).order_by('-created_at')
        
        total_count = queryset.count()
        start = (page - 1) * page_size
        end = start + page_size
        polls = queryset[start:end]
        
        serializer = PollSerializer(polls, many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_count,
                'pages': (total_count + page_size - 1) // page_size
            }
        }

    @database_sync_to_async
    def get_poll_demographics(self, poll_id):
        """Get poll demographics (age, location, etc.)"""
        try:
            poll = Poll.objects.get(id=poll_id)
        except Poll.DoesNotExist:
            return {'error': 'Poll not found'}
        
        demographics = PollDemographicsSerializer(poll).data
        
        return demographics

    @database_sync_to_async
    def get_poll_insights(self, poll_id):
        """Get detailed poll insights"""
        try:
            poll = Poll.objects.get(id=poll_id)
        except Poll.DoesNotExist:
            return {'error': 'Poll not found'}
        
        # Vote distribution
        vote_data = []
        for option in poll.options.all():
            vote_count = PollInteraction.objects.filter(
                poll=poll,
                option=option,
                type='vote'
            ).count()
            total_votes = PollInteraction.objects.filter(poll=poll, type='vote').count()
            percentage = (vote_count / total_votes * 100) if total_votes > 0 else 0
            
            vote_data.append({
                'option_id': option.id,
                'option_title': option.title,
                'votes': vote_count,
                'percentage': f"{percentage:.2f}%"
            })
        
        # Interaction timeline
        interactions_by_type = {
            'votes': PollInteraction.objects.filter(poll=poll, type='vote').count(),
            'comments': PollInteraction.objects.filter(poll=poll, type='comment').count(),
            'reactions': PollInteraction.objects.filter(poll=poll, type='react').count(),
            'reports': PollInteraction.objects.filter(poll=poll, type='report').count(),
            'bookmarks': PollInteraction.objects.filter(poll=poll, type='bookmark').count(),
        }
        
        return {
            'poll_id': poll_id,
            'title': poll.title,
            'votes_breakdown': vote_data,
            'interaction_summary': interactions_by_type,
            'created_at': poll.created_at.isoformat(),
            'end_date': poll.end_date.isoformat() if poll.end_date else None,
        }

    @database_sync_to_async
    def get_comment_people(self, poll_id, page=1, page_size=20):
        """Get people who commented with pagination"""
        try:
            poll = Poll.objects.get(id=poll_id)
        except Poll.DoesNotExist:
            return {'error': 'Poll not found', 'people': []}
        
        comments = poll.interactions.filter(type='comment').select_related('user').order_by('-created_at')
        
        total_count = comments.count()
        start = (page - 1) * page_size
        end = start + page_size
        
        people = []
        for comment in comments[start:end]:
            people.append({
                'user_id': comment.user.id,
                'username': comment.user.username,
                'comment': comment.content,
                'created_at': comment.created_at.isoformat(),
                'is_anonymous': comment.is_anonymous
            })
        
        return {
            'people': people,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_count,
                'pages': (total_count + page_size - 1) // page_size
            }
        }

    @database_sync_to_async
    def get_react_people(self, poll_id, page=1, page_size=20):
        """Get people who reacted with pagination"""
        try:
            poll = Poll.objects.get(id=poll_id)
        except Poll.DoesNotExist:
            return {'error': 'Poll not found', 'people': []}
        
        reacts = poll.interactions.filter(type='react').select_related('user').order_by('-created_at')
        
        total_count = reacts.count()
        start = (page - 1) * page_size
        end = start + page_size
        
        people = []
        for react in reacts[start:end]:
            people.append({
                'user_id': react.user.id,
                'username': react.user.username,
                'reaction': react.content,
                'created_at': react.created_at.isoformat(),
            })
        
        return {
            'people': people,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_count,
                'pages': (total_count + page_size - 1) // page_size
            }
        }

    @database_sync_to_async
    def get_vote_breakdown(self, poll_id):
        """Get detailed vote breakdown"""
        try:
            poll = Poll.objects.get(id=poll_id)
        except Poll.DoesNotExist:
            return {'error': 'Poll not found'}
        
        total_votes = PollInteraction.objects.filter(poll=poll, type='vote').count()
        
        breakdown = []
        for option in poll.options.all():
            voters = PollInteraction.objects.filter(
                poll=poll,
                option=option,
                type='vote'
            ).select_related('user')
            
            voter_list = [
                {
                    'user_id': v.user.id,
                    'username': v.user.username,
                    'voted_at': v.created_at.isoformat()
                }
                for v in voters
            ]
            
            breakdown.append({
                'option_id': option.id,
                'option_title': option.title,
                'vote_count': voters.count(),
                'percentage': f"{(voters.count() / total_votes * 100):.2f}%" if total_votes > 0 else "0%",
                'voters': voter_list
            })
        
        return {
            'poll_id': poll_id,
            'total_votes': total_votes,
            'options': breakdown
        }

    async def send_error(self, message):
        """Send error message to client"""
        await self.send(json.dumps({
            "type": "error",
            "message": message
        }))
    
    @database_sync_to_async
    def get_ranked_feed(self, user=None, limit=20, offset=0):
        """Get ranked feed using smart algorithm"""
        feed_data = FeedAlgorithm.get_ranked_feed(user=user, limit=limit, offset=offset)
        
        # Serialize polls
        serializer = PollSerializer(feed_data['polls'], many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'offset': feed_data['offset'],
            'limit': feed_data['limit'],
            'has_more': feed_data['has_more']
        }
    
    @database_sync_to_async
    def get_trending_polls(self, hours=24, limit=10):
        """Get trending polls"""
        polls = FeedAlgorithm.get_trending_polls(hours=hours, limit=limit)
        serializer = PollSerializer(polls, many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'hours': hours,
            'count': len(polls)
        }
    
    @database_sync_to_async
    def get_boosted_polls(self, limit=10):
        """Get boosted polls"""
        polls = FeedAlgorithm.get_boosted_polls(limit=limit)
        serializer = PollSerializer(polls, many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'count': len(polls)
        }
    
    @database_sync_to_async
    def get_poll_of_the_day(self):
        """Get the latest poll marked as poll of the day"""
        try:
            poll = Poll.objects.filter(poll_of_the_day=True).latest('created_at')
            serializer = PollSerializer(poll, context={'user': self.user})
            
            return {
                'poll': serializer.data,
                'created_at': poll.created_at.isoformat()
            }
        except Poll.DoesNotExist:
            return None
    
    @database_sync_to_async
    def get_following_polls(self, limit=20, offset=0):
        """Get polls from users that the authenticated user is following"""
        from social.models import UserRelationship
        
        if not self.user.is_authenticated:
            return {'polls': [], 'offset': offset, 'limit': limit, 'has_more': False}
        
        # Get IDs of users the current user is following
        following_users = UserRelationship.objects.filter(
            sender=self.user,
            type='follow',
            status='active'
        ).values_list('receiver_id', flat=True)
        
        # Get polls from following users
        polls_query = Poll.objects.filter(
            user_id__in=following_users,
            is_draft=False,
            poll_of_the_day=False
        ).select_related('user').prefetch_related('interactions').order_by('-created_at')
        
        total = polls_query.count()
        polls = polls_query[offset:offset + limit]
        
        serializer = PollSerializer(polls, many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'offset': offset,
            'limit': limit,
            'has_more': (offset + limit) < total
        }
    
    @database_sync_to_async
    def get_latest_polls(self, limit=20, offset=0):
        """Get latest polls (most recent first)"""
        polls_query = Poll.objects.filter(
            is_draft=False,
            poll_of_the_day=False,
            privacy__in=['everyone']
        ).order_by('-created_at').select_related('user').prefetch_related('interactions')
        
        total = polls_query.count()
        polls = polls_query[offset:offset + limit]
        
        serializer = PollSerializer(polls, many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'offset': offset,
            'limit': limit,
            'has_more': (offset + limit) < total
        }
    
    @database_sync_to_async
    def search_polls_data(self, query, limit=20, offset=0):
        """Search polls by title, description, tags, or creator name"""
        from django.db.models import Q
        from polls.models import PollTag
        
        # Search in poll titles, tags, or creator's name
        polls_query = Poll.objects.filter(
            Q(title__icontains=query) | 
            Q(tags__title__icontains=query) |
            Q(user__name__icontains=query),
            is_draft=False,
            privacy__in=['everyone']
        ).distinct().select_related('user').prefetch_related('interactions').order_by('-created_at')
        
        users = CustomUser.objects.filter(name__icontains=query)
        users_serializer = ProfileSerializer(users, many=True)

        total = polls_query.count()
        polls = polls_query[offset:offset + limit]
        
        serializer = PollSerializer(polls, many=True, context={'user': self.user})
        
        return {
            'polls': serializer.data,
            'users': users_serializer.data,
            'offset': offset,
            'limit': limit,
            'has_more': (offset + limit) < total,
            'total': total
        }
    

    @database_sync_to_async
    def get_feed_count(self, user=None):
        """Get total count of polls for feed pagination"""
        return FeedAlgorithm.get_feed_count(user=user)
