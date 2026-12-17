import random
from rest_framework import status
from rest_framework.views import APIView      
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.utils import timezone

from social.utils import tag_rejection_notification
from votely_backend.api.response import ApiResponse
from .models import Poll, PollOption, PollInteraction, PollTagPeople, Topic
from .serializers import (
    PollDemographicsSerializer, PollSerializer, PollInteractionSerializer, 
    TopicSerializer
)
from django.conf import settings
from social.models import Activity, Notification, UserRelationship


@method_decorator(csrf_exempt, name="dispatch")
class PollView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get all polls or a specific poll by ID"""
        action = request.query_params.get('action')
        poll_id = request.query_params.get('poll_id')
        user_id = request.query_params.get('user_id')
        is_draft = request.query_params.get('is_draft', 'false').lower() == 'true'

        if action == 'my_polls':
            polls = Poll.objects.filter(user=request.user, is_draft=is_draft).order_by('-created_at')
            
            # Include polls where the user is tagged and the tag is approved (only for non-draft polls)
            if not is_draft:
                approved_tags_polls = Poll.objects.filter(
                        tagged_people__user=request.user,
                        tagged_people__is_approved=True,
                        is_draft=False
                    ).distinct().order_by('-created_at')
                polls = list(polls) + list(approved_tags_polls)
                polls.sort(key=lambda p: p.created_at, reverse=True)  # Sort combined list by created_at

            serializer = PollSerializer(polls, many=True, context={'request': request, 'user': request.user})
            return ApiResponse.success(
                data=serializer.data,
                message="Your polls retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        # Get polls from a specific user (only non-draft polls)
        elif action == 'user_polls' and user_id:
            from social.utils import can_view_private_content
            if not can_view_private_content(request.user, user_id):
                # Private account and not an accepted follower: nothing to show.
                return ApiResponse.success(
                    data=[],
                    message="This account is private",
                    status_code=status.HTTP_200_OK
                )
            if str(request.user.id) == user_id:
                polls = Poll.objects.filter(user_id=user_id, is_draft=False).order_by('-created_at')
            else:
                from social.models import UserRelationship
                from django.db.models import Q
                is_following = (
                    request.user.is_authenticated and
                    UserRelationship.objects.filter(
                        sender=request.user,
                        receiver_id=user_id,
                        status='active',
                    ).exists()
                )

                if is_following:
                    privacy_filters = Q(privacy='everyone') | Q(privacy='only_following')
                else:
                    privacy_filters = Q(privacy='everyone')

                polls = Poll.objects.filter(
                    user_id=user_id,
                    is_draft=False,
                    is_anonymous=False
                ).filter(privacy_filters).order_by('-created_at')
                
            # Include polls where the user is tagged and the tag is approved (only for non-draft polls)
            approved_tags_polls = Poll.objects.filter(
                    tagged_people__user_id=user_id,
                    tagged_people__is_approved=True,
                    is_draft=False
                ).distinct().order_by('-created_at')
            polls = list(polls) + list(approved_tags_polls)
            polls.sort(key=lambda p: p.created_at, reverse=True)  # Sort combined list by created_at

            serializer = PollSerializer(polls, many=True, context={'request': request, 'user': request.user})
            return ApiResponse.success(
                data=serializer.data,
                message="User's polls retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        elif poll_id:
            poll = get_object_or_404(Poll, id=poll_id)
            serializer = PollSerializer(poll, context={'user': request.user})
            return ApiResponse.success(
                data=serializer.data,
                message="Poll retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        elif action == 'all_polls':
            # Get all polls based on privacy settings
            polls = Poll.objects.filter(is_draft=False).order_by('-created_at')
            serializer = PollSerializer(polls, many=True, context={'request': request, 'user': request.user})
            return ApiResponse.success(
                data=serializer.data,
                message="Polls retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        elif action == 'bookmark_polls':
            interactions = PollInteraction.objects.filter(user=request.user, type='bookmark').select_related('poll')
            polls = [interaction.poll for interaction in interactions if not interaction.poll.is_draft]
            serializer = PollSerializer(polls, many=True, context={'request': request, 'user': request.user})
            return ApiResponse.success(
                data=serializer.data,
                message="Bookmarked polls retrieved successfully",
                status_code=status.HTTP_200_OK
            )
            
        else:
            return ApiResponse.error(
                message="Invalid parameters",
                status_code=status.HTTP_400_BAD_REQUEST
            )

    def post(self, request):
        """Create a new poll"""
        serializer = PollSerializer(data=request.data, context={'user': request.user, 'request': request})
        if serializer.is_valid():
            poll = serializer.save(user=request.user)
            return ApiResponse.success(
                data=serializer.data,
                message="Poll created successfully",
                status_code=status.HTTP_201_CREATED
            )
        return ApiResponse.error(
            message="Invalid data provided",
            details=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST
        )


    def put(self, request):
        """Update a specific poll"""
        poll_id = request.data.get('poll_id')
        poll = get_object_or_404(Poll, id=poll_id)
        
        # Check if user is the owner
        if poll.user != request.user:
            return ApiResponse.error(
                message="You don't have permission to update this poll",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        was_published = not poll.is_draft
        before = self._content_snapshot(poll) if was_published else None

        serializer = PollSerializer(poll, data=request.data, partial=True, context={'request': request, 'user': request.user})
        if serializer.is_valid():
            serializer.save()
            # Editing what a published poll asks (question, image, options)
            # resets its votes and reactions, as the app's edit disclaimer says.
            if was_published:
                poll.refresh_from_db()
                if self._content_snapshot(poll) != before:
                    PollInteraction.objects.filter(
                        poll=poll, type__in=['vote', 'react']
                    ).delete()
                    serializer = PollSerializer(poll, context={'request': request, 'user': request.user})
            return ApiResponse.success(
                data=serializer.data,
                message="Poll updated successfully",
                status_code=status.HTTP_200_OK
            )
        return ApiResponse.error(
            message="Invalid data provided",
            details=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST
        )

    @staticmethod
    def _content_snapshot(poll):
        return (
            poll.title,
            poll.image.name if poll.image else '',
            sorted(
                (o.id, o.title, o.image.name if o.image else '')
                for o in poll.options.all()
            ),
        )

    def delete(self, request):
        """Delete a specific poll"""
        poll_id = request.data.get('poll_id')
        poll = get_object_or_404(Poll, id=poll_id)
        
        # Check if user is the owner
        if poll.user != request.user:
            return ApiResponse.error(
                message="You don't have permission to delete this poll",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        poll.delete()
        return ApiResponse.success(
            message="Poll deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )



@method_decorator(csrf_exempt, name="dispatch")
class SharePollDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get poll details for sharing (only non-draft polls)"""
        poll = get_object_or_404(Poll, id=poll_id, is_draft=False)
        serializer = PollSerializer(poll, context={'request': request})
        return ApiResponse.success(
            data=serializer.data,
            message="Poll details retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollReactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, poll_id):
        """Add or remove a reaction to a poll"""
        from social.utils import create_reaction_notification
        poll = get_object_or_404(Poll, id=poll_id)
        
        try:
            interaction = PollInteraction.objects.get(
                user=request.user,
                poll=poll,
                type='react'
            )
            interaction.delete()
            return ApiResponse.success(
                message="Reaction removed",
                status_code=status.HTTP_200_OK
            )
        except PollInteraction.DoesNotExist:
            PollInteraction.objects.create(
                user=request.user,
                poll=poll,
                type='react',
                content=request.data.get('emoji', ''),
                is_anonymous=request.data.get('is_anonymous', False)
            )
            
            # Send notification to poll creator if not the reactor
            if poll.user != request.user:
                create_reaction_notification(request.user, poll, poll.user)
            
            return ApiResponse.success(
                message="Reaction added",
                status_code=status.HTTP_201_CREATED
            )


@method_decorator(csrf_exempt, name="dispatch")
class PollVoteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, poll_id):
        """Vote on a poll option"""
        from social.utils import create_vote_notification
        poll = get_object_or_404(Poll, id=poll_id)
        option_id = request.data.get('option_id')
        
        if not option_id:
            return ApiResponse.error(
                message="option_id is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        option = get_object_or_404(PollOption, id=option_id, poll=poll)
        
        # Check if already voted on this poll
        existing_vote = PollInteraction.objects.filter(
            user=request.user,
            poll=poll,
            type='vote'
        ).first()
        
        is_new_vote = existing_vote is None
        
        if existing_vote:
            return ApiResponse.error(
                message="You have already voted on this poll",
                status_code=status.HTTP_400_BAD_REQUEST
            ) 
            
        else:
            PollInteraction.objects.create(
                user=request.user,
                poll=poll,
                option=option,
                type='vote',
                is_anonymous=request.data.get('is_anonymous', False)
            )
            message = "Vote added successfully"
        
        # Send notification to poll creator if not the voter and is a new vote
        if is_new_vote and poll.user != request.user:
            create_vote_notification(request.user, poll, poll.user)
        
        return ApiResponse.success(
            message=message,
            status_code=status.HTTP_201_CREATED
        )


    def patch(self, request, poll_id):
        """Change whether the user's existing vote is anonymous"""
        poll = get_object_or_404(Poll, id=poll_id)
        value = request.data.get('is_anonymous')
        if not isinstance(value, bool):
            return ApiResponse.error(
                message="is_anonymous must be true or false",
                status_code=status.HTTP_400_BAD_REQUEST
            )

        vote = PollInteraction.objects.filter(
            user=request.user, poll=poll, type='vote'
        ).first()
        if vote is None:
            return ApiResponse.error(
                message="You have not voted on this poll",
                status_code=status.HTTP_404_NOT_FOUND
            )

        vote.is_anonymous = value
        vote.save(update_fields=['is_anonymous'])
        return ApiResponse.success(
            data={'is_anonymous': vote.is_anonymous},
            message="Vote is now anonymous" if value else "Vote is now public",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollCommentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, poll_id):
        """Get all comments for a poll"""
        poll = get_object_or_404(Poll, id=poll_id)
        comments = PollInteraction.objects.filter(poll=poll, type='comment').order_by('created_at')
        serializer = PollInteractionSerializer(comments, many=True)
        return ApiResponse.success(
            data=serializer.data,
            message="Comments retrieved successfully",
            status_code=status.HTTP_200_OK
        )

    def post(self, request, poll_id):
        """Add a comment to a poll"""
        from social.utils import create_comment_notification
        poll = get_object_or_404(Poll, id=poll_id)
        
        if not poll.allow_comment:
            return ApiResponse.error(
                message="Comments are not allowed for this poll",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        content = request.data.get('content', '').strip()
        parent_id = request.data.get('parent_comment_id')
        parent = None
        if parent_id:
            parent = get_object_or_404(PollInteraction, id=parent_id, poll=poll, type='comment')
        if not content:
            return ApiResponse.error(
                message="Comment content is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        comment = PollInteraction.objects.create(
            user=request.user,
            poll=poll,
            parent=parent if parent_id else None,
            type='comment',
            content=content,
            is_anonymous=request.data.get('is_anonymous', False)
        )
        
        # Send notification to poll creator if not the commenter
        if poll.user != request.user:
            create_comment_notification(request.user, poll, poll.user)
        
        serializer = PollInteractionSerializer(comment)
        return ApiResponse.success(
            data=serializer.data,
            message="Comment added successfully",
            status_code=status.HTTP_201_CREATED
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollReportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, poll_id):
        """Report a poll"""
        from social.utils import create_report_notification
        poll = get_object_or_404(Poll, id=poll_id)
        
        reason = request.data.get('reason', '').strip()
        if not reason:
            return ApiResponse.error(
                message="Report reason is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if already reported by this user
        existing_report = PollInteraction.objects.filter(
            user=request.user,
            poll=poll,
            type='report'
        ).first()
        
        if existing_report:
            return ApiResponse.error(
                message="You have already reported this poll",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        PollInteraction.objects.create(
            user=request.user,
            poll=poll,
            type='report',
            content=reason
        )
        
        # Send notification to poll creator
        create_report_notification(request.user, poll, reason)
        
        return ApiResponse.success(
            message="Poll reported successfully",
            status_code=status.HTTP_201_CREATED
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollBookmarkView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, poll_id):
        """Add or remove a bookmark"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        try:
            bookmark = PollInteraction.objects.get(
                user=request.user,
                poll=poll,
                type='bookmark'
            )
            bookmark.delete()
            return ApiResponse.success(
                message="Bookmark removed",
                status_code=status.HTTP_200_OK
            )
        except PollInteraction.DoesNotExist:
            PollInteraction.objects.create(
                user=request.user,
                poll=poll,
                type='bookmark'
            )
            return ApiResponse.success(
                message="Bookmark added",
                status_code=status.HTTP_201_CREATED
            )
    

@method_decorator(csrf_exempt, name="dispatch")
class PollTagPeopleView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, poll_id):
        """Tag people in a poll"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        # Check if user is the owner
        if poll.user != request.user:
            return ApiResponse.error(
                message="You can only tag people in your own polls",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        user_ids = request.data.get('user_ids', [])
        if not user_ids:
            return ApiResponse.error(
                message="user_ids is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        tagged_count = 0
        for user_id in user_ids:
            try:
                _, created = PollTagPeople.objects.get_or_create(poll=poll, user_id=user_id)
                if created:
                    tagged_count += 1
            except Exception as e:
                continue  # Skip invalid user IDs    
        return ApiResponse.success(
            message=f"{tagged_count} people tagged successfully",
            status_code=status.HTTP_201_CREATED
        )
    

    def put(self, request, poll_id):
        """Update tagged people in a poll (replace all)"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        # Check if user is the owner
        if poll.user != request.user:
            return ApiResponse.error(
                message="You can only update tagged people in your own polls",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        user_ids = request.data.get('user_ids', [])
        if user_ids is None:
            return ApiResponse.error(
                message="user_ids is required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Remove existing tags
        PollTagPeople.objects.filter(poll=poll).exclude(user_id__in=user_ids).delete()
        
        # Add new tags
        for user_id in user_ids:
            PollTagPeople.objects.get_or_create(poll=poll, user_id=user_id)
        
        return ApiResponse.success(
            message="Tagged people updated successfully",
            status_code=status.HTTP_200_OK
        )


    def get(self, request, poll_id):
        """Get tagged people in a poll"""
        poll = get_object_or_404(Poll, id=poll_id)
        tagged_people = PollTagPeople.objects.filter(poll=poll)
        
        data = [
            {
                'id': tp.user.id,
                'username': tp.user.username,
                'phone': tp.user.phone,
                'name': tp.user.name,
                'is_premium': tp.user.is_premium,
                'image': f"{settings.BASE_URL}{tp.user.image.url}" if tp.user.image else None,
            }
            for tp in tagged_people
        ]
        
        return ApiResponse.success(
            data=data,
            message="Tagged people retrieved successfully",
            status_code=status.HTTP_200_OK
        )
    
@method_decorator(csrf_exempt, name="dispatch")
class TagActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, poll_id):
        """Approve or reject a tag request"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        # Check if user is the owner
        if poll.user == request.user:
            return ApiResponse.error(
                message="You cannot approve or reject tags in your own polls",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        action = request.data.get('action')  # 'approve' or 'reject'
        
        if action not in ['approve', 'reject']:
            return ApiResponse.error(
                message="user_id and valid action are required",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            tag = PollTagPeople.objects.get(poll=poll, user=request.user)
            if tag.is_approved:
                return ApiResponse.error(message="Tag is already approved", status_code=400)
            if action == 'approve':
                tag.is_approved = True
                tag.save()
                return ApiResponse.success(message="Tag approved successfully", status_code=200)
            else:
                # notify tag rejection to poll creator
                tag_rejection_notification(actor=request.user, receiver=poll.user, poll=poll)
                tag.delete()

                # Also mark related mention activities and notifications as deleted
                Activity.objects.filter(
                    actor=request.user,
                    poll=poll,
                    type='mention'
                ).update(is_deleted=True)
                Notification.objects.filter(
                    sender=request.user,
                    poll=poll,
                    type='mention'
                ).update(is_deleted=True)

                return ApiResponse.success(message="Tag rejected successfully", status_code=200)
        except PollTagPeople.DoesNotExist:
            return ApiResponse.error(message="Tag not found", status_code=404)


@method_decorator(csrf_exempt, name="dispatch")
class PollTopicListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        """Get all topics"""
        topics = Topic.objects.all()
        serializer = TopicSerializer(topics, many=True)
        return ApiResponse.success(
            data=serializer.data,
            message="Topics retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollDemographicsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get poll demographics"""
        poll = get_object_or_404(Poll, id=poll_id)
        # A draft is private to its owner.
        if poll.is_draft and poll.user_id != getattr(request.user, 'id', None):
            return ApiResponse.error(
                message="Poll not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        
        demographics = PollDemographicsSerializer(poll).data
        
        return ApiResponse.success(
            data=demographics,
            message="Poll demographics retrieved successfully",
            status_code=status.HTTP_200_OK
        )

    
@method_decorator(csrf_exempt, name="dispatch")
class PollInsightsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get detailed poll insights"""
        poll = get_object_or_404(Poll, id=poll_id)
        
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
            'shares': poll.share_count,
        }
        
        insights = {
            'poll_id': poll_id,
            'title': poll.title,
            'votes_breakdown': vote_data,
            'interaction_summary': interactions_by_type,
            'created_at': poll.created_at.isoformat(),
            'end_date': poll.end_date.isoformat() if poll.end_date else None,
        }
        
        return ApiResponse.success(
            data=insights,
            message="Poll insights retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollShareView(APIView):
    """Counts a share of a poll; the app calls it after the share sheet opens."""
    permission_classes = [AllowAny]

    def post(self, request, poll_id):
        from django.db.models import F
        updated = Poll.objects.filter(id=poll_id, is_draft=False).update(share_count=F('share_count') + 1)
        if not updated:
            return ApiResponse.error(message="Poll not found", status_code=status.HTTP_404_NOT_FOUND)
        shares = Poll.objects.values_list('share_count', flat=True).get(id=poll_id)
        return ApiResponse.success(
            data={'poll_id': poll_id, 'shares': shares},
            message="Share recorded",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollCommentPeopleView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get people who commented on poll with pagination"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        
        comments = poll.interactions.filter(type='comment').select_related('user').order_by('-created_at')
        
        total_count = comments.count()
        start = (page - 1) * page_size
        end = start + page_size
        
        people = []
        for comment in comments[start:end]:
            is_following = False
            if request.user.is_authenticated:
                is_following = UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=comment.user,
                    status='active'
                ).exists()
            people.append({
                'user_id': comment.user.id,
                'username': comment.user.username,
                'name': comment.user.name,
                'image': f"{settings.BASE_URL}{comment.user.image.url}" if comment.user.image else None,
                'is_following': is_following,
                'is_premium': comment.user.is_premium,
                'follow_request_sent': UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=comment.user,
                    status='pending'
                ).exists() if request.user.is_authenticated else False,
                'comment': comment.content,
                'created_at': comment.created_at.isoformat(),
                'is_anonymous': comment.is_anonymous
            })
        
        data = {
            'people': people,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_count,
                'pages': (total_count + page_size - 1) // page_size
            }
        }
        
        return ApiResponse.success(
            data=data,
            message="Comment people retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollReactPeopleView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get people who reacted on poll with pagination"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        
        reacts = poll.interactions.filter(type='react').select_related('user').order_by('-created_at')
        
        total_count = reacts.count()
        start = (page - 1) * page_size
        end = start + page_size
        
        people = []
        for react in reacts[start:end]:
            is_following = False
            if request.user.is_authenticated:
                is_following = UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=react.user,
                    status='active'
                ).exists()
            people.append({
                'user_id': react.user.id,
                'username': react.user.username if not react.is_anonymous else "Anonymous",
                'name': react.user.name,
                'image': f"{settings.BASE_URL}{react.user.image.url}" if react.user.image else None,
                "is_following": is_following,
                'is_premium': react.user.is_premium,
                'follow_request_sent': UserRelationship.objects.filter(
                    sender=request.user,
                    receiver=react.user,
                    status='pending'
                ).exists() if request.user.is_authenticated else False,
                'reaction': react.content,
                'created_at': react.created_at.isoformat(),
            })
        
        data = {
            'people': people,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_count,
                'pages': (total_count + page_size - 1) // page_size
            }
        }
        
        return ApiResponse.success(
            data=data,
            message="React people retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollVotesBreakdownView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get detailed vote breakdown by option"""
        poll = get_object_or_404(Poll, id=poll_id)
        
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
        
        data = {
            'poll_id': poll_id,
            'total_votes': total_votes,
            'options': breakdown
        }
        
        return ApiResponse.success(
            data=data,
            message="Vote breakdown retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class PollVotePeopleView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, poll_id):
        """Get people who voted per poll option with pagination"""
        poll = get_object_or_404(Poll, id=poll_id)
        
        try:
            page = max(int(request.query_params.get('page', 1)), 1)
            page_size = min(max(int(request.query_params.get('page_size', 20)), 1), 1000)
        except (TypeError, ValueError):
            page, page_size = 1, 20

        votes = poll.interactions.filter(type='vote').select_related('user', 'option').order_by('-created_at')

        option_id = request.query_params.get('option_id')
        if option_id and str(option_id).isdigit():
            votes = votes.filter(option_id=int(option_id))

        total_count = votes.count()
        start = (page - 1) * page_size
        end = start + page_size
        page_votes = list(votes[start:end])

        # One query per status instead of two queries per voter.
        following_ids, pending_ids = set(), set()
        if request.user.is_authenticated:
            voter_ids = {v.user_id for v in page_votes}
            relations = UserRelationship.objects.filter(
                sender=request.user,
                receiver_id__in=voter_ids,
                status__in=['active', 'pending'],
            ).values_list('receiver_id', 'status')
            for receiver_id, rel_status in relations:
                (following_ids if rel_status == 'active' else pending_ids).add(receiver_id)

        people = []
        for vote in page_votes:
            is_following = vote.user_id in following_ids
            follow_request_sent = vote.user_id in pending_ids

            # Generate consistent anonymous number based on user ID
            rng = random.Random(vote.user.id)
            random_number = rng.randint(1000, 9999)
            if vote.is_anonymous:
                # Never expose the viewer's relationship to a hidden voter:
                # it would reveal who voted.
                people.append({
                    'user_id': None,
                    'username': f"Anonymous{random_number}",
                    'name': f"Anonymous{random_number}",
                    'image': None,
                    'is_following': False,
                    'is_premium': False,
                    'follow_request_sent': False,
                    'option_id': vote.option.id,
                    'option_title': vote.option.title,
                    'voted_at': vote.created_at.isoformat(),
                })
            else:
                people.append({
                    'user_id': vote.user.id,
                    'username': vote.user.username if not vote.is_anonymous else f"Anonymous{random_number}",
                    'name': vote.user.name if not vote.is_anonymous else f"Anonymous{random_number}",
                    'image': f"{settings.BASE_URL}{vote.user.image.url}" if vote.user.image else None,
                    'is_following': is_following,
                    'is_premium': vote.user.is_premium,
                    'follow_request_sent': follow_request_sent,
                    'option_id': vote.option.id,
                    'option_title': vote.option.title,
                    'voted_at': vote.created_at.isoformat(),
                })
        
        data = {
            'people': people,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total_count,
                'pages': (total_count + page_size - 1) // page_size
            }
        }
        
        return ApiResponse.success(
            data=data,
            message="Vote people retrieved successfully",
            status_code=status.HTTP_200_OK
        )


@method_decorator(csrf_exempt, name="dispatch")
class NotificationsListView(APIView):
    """Get user notifications"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user's notifications"""
        from polls.notifications import Notification
        from polls.notification_serializers import NotificationSerializer
        
        limit = min(int(request.query_params.get('limit', 20)), 100)
        offset = int(request.query_params.get('offset', 0))
        
        notifications = Notification.objects.filter(
            user=request.user
        ).order_by('-created_at')[offset:offset + limit]
        
        serializer = NotificationSerializer(notifications, many=True)
        
        total = Notification.objects.filter(user=request.user).count()
        unread = Notification.objects.filter(user=request.user, is_read=False).count()
        
        return ApiResponse.success(
            data={
                'notifications': serializer.data,
                'pagination': {
                    'offset': offset,
                    'limit': limit,
                    'total': total,
                    'has_more': (offset + limit) < total
                },
                'unread_count': unread
            },
            message="Notifications retrieved successfully",
            status_code=status.HTTP_200_OK
        )
    
    def post(self, request):
        """Mark notification as read"""
        action = request.data.get('action')
        notification_id = request.data.get('notification_id')
        
        if action == 'mark_as_read':
            from polls.notifications import Notification
            
            try:
                notification = Notification.objects.get(id=notification_id, user=request.user)
                notification.is_read = True
                notification.read_at = timezone.now()
                notification.save()
                
                return ApiResponse.success(
                    message="Notification marked as read",
                    status_code=status.HTTP_200_OK
                )
            except Notification.DoesNotExist:
                return ApiResponse.error(
                    message="Notification not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
        
        elif action == 'mark_all_as_read':
            from polls.notifications import Notification
            
            count, _ = Notification.objects.filter(
                user=request.user,
                is_read=False
            ).update(is_read=True, read_at=timezone.now())
            
            return ApiResponse.success(
                data={'marked_count': count},
                message=f"Marked {count} notifications as read",
                status_code=status.HTTP_200_OK
            )
        
        return ApiResponse.error(
            message="Invalid action",
            status_code=status.HTTP_400_BAD_REQUEST
        )

# ---------------------------------------------------------------------------
# REST versions of the home feed (same data as the ws/polls/ actions), for
# clients that don't use the WebSocket, e.g. the web app. Anonymous users get
# the public feed; with a token, my_reaction reflects the user.
# ---------------------------------------------------------------------------

def _int_param(request, name, default, minimum=0, maximum=None):
    try:
        value = int(request.query_params.get(name, default))
    except (TypeError, ValueError):
        value = default
    value = max(minimum, value)
    return min(value, maximum) if maximum is not None else value


class PollFeedView(APIView):
    """GET /polls/feed/?limit=20&offset=0 — ranked home feed."""
    permission_classes = [AllowAny]

    def get(self, request):
        from .feed_algorithm import FeedAlgorithm

        user = request.user if request.user.is_authenticated else None
        limit = _int_param(request, 'limit', 20, minimum=1, maximum=100)
        offset = _int_param(request, 'offset', 0)
        feed = FeedAlgorithm.get_ranked_feed(user=user, limit=limit, offset=offset)
        polls = PollSerializer(feed['polls'], many=True, context={'request': request, 'user': request.user}).data
        return ApiResponse.success(
            message='Feed retrieved',
            data={
                'polls': polls,
                'offset': offset,
                'limit': limit,
                # Unlike the WebSocket feed this does not wrap around, so
                # infinite scroll stops at the end instead of repeating.
                'has_more': bool(feed.get('has_more')) and len(polls) == limit,
            },
        )


class PollSearchView(APIView):
    """
    GET /polls/search/?q=<text>&topic=<topic id>&offset=0&limit=20
    Polls whose title, an option or a topic matches `q` (and/or that have the given
    topic), with the same visibility rules as the feed. Title matches come first,
    then newest first.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        from django.db.models import Case, IntegerField, Q, Value, When
        from .feed_algorithm import FeedAlgorithm
        from .models import Topic

        q = request.query_params.get('q', '').strip()[:100]
        topic_id = _int_param(request, 'topic', 0)
        limit = _int_param(request, 'limit', 20, minimum=1, maximum=50)
        offset = _int_param(request, 'offset', 0)
        if not q and not topic_id:
            return ApiResponse.error(message='Enter something to search for', status_code=status.HTTP_400_BAD_REQUEST)

        user = request.user if request.user.is_authenticated else None
        polls = Poll.objects.filter(
            FeedAlgorithm._visibility_filter(user),
            is_draft=False,
            user__is_active=True,
        )
        if topic_id:
            polls = polls.filter(poll_topics__topic_id=topic_id)
        if q:
            polls = polls.filter(
                Q(title__icontains=q) | Q(options__title__icontains=q) | Q(poll_topics__topic__title__icontains=q)
            ).annotate(
                title_match=Case(When(title__icontains=q, then=Value(0)), default=Value(1), output_field=IntegerField())
            ).order_by('title_match', '-created_at')
        else:
            polls = polls.order_by('-created_at')
        polls = polls.distinct().select_related('user')

        page = list(polls[offset:offset + limit + 1])
        topic = Topic.objects.filter(id=topic_id).values('id', 'title').first() if topic_id else None
        return ApiResponse.success(
            message='Search results',
            data={
                'polls': PollSerializer(page[:limit], many=True, context={'request': request, 'user': request.user}).data,
                'topic': topic,
                'offset': offset,
                'limit': limit,
                'has_more': len(page) > limit,
            },
        )


class PollTrendingView(APIView):
    """GET /polls/trending/?hours=50&limit=10"""
    permission_classes = [AllowAny]

    def get(self, request):
        from .feed_algorithm import FeedAlgorithm

        hours = _int_param(request, 'hours', 50, minimum=1, maximum=24 * 30)
        limit = _int_param(request, 'limit', 10, minimum=1, maximum=50)
        polls = FeedAlgorithm.get_trending_polls(hours=hours, limit=limit)
        return ApiResponse.success(
            message='Trending polls retrieved',
            data={'polls': PollSerializer(polls, many=True, context={'request': request, 'user': request.user}).data},
        )


class PollOfTheDayView(APIView):
    """GET /polls/poll-of-the-day/ — data.poll is null when none is set."""
    permission_classes = [AllowAny]

    def get(self, request):
        poll = Poll.objects.filter(poll_of_the_day=True, is_draft=False).order_by('-created_at').first()
        return ApiResponse.success(
            message='Poll of the day retrieved',
            data={'poll': PollSerializer(poll, context={'request': request, 'user': request.user}).data if poll else None},
        )
