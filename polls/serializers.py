import json
import os
import random
import stripe
from django.conf import settings
from drf_extra_fields.fields import Base64ImageField
from rest_framework import serializers

from polls.utils import base64_to_image
from social.models import UserRelationship
from .models import Poll, PollOption, PollInteraction, PollTag, PollTopic, PollTagPeople, Topic
from billing.models import PollBoost


class TopicSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    class Meta:
        model = Topic
        fields = ['id', 'title', 'image']

    def get_image(self, obj):
        if not obj.image:
            return None
        url = obj.image.url
        return f"{settings.BASE_URL}{url if url.startswith('/') else '/' + url}"

class PollOptionSerializer(serializers.ModelSerializer):
    vote_count = serializers.SerializerMethodField()
    percentage = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    class Meta:
        model = PollOption
        fields = ['id', 'title', 'image', 'vote_count', 'percentage']
        read_only_fields = ['id', 'vote_count', 'percentage']
        extra_kwargs = {
            'title': {'required': True},
            'image': {'required': False},
        }
    def get_vote_count(self, obj):
        return PollInteraction.objects.filter(option=obj, type='vote').count()
    
    def get_percentage(self, obj):
        total_votes = PollInteraction.objects.filter(poll=obj.poll, type='vote').count()
        option_votes = PollInteraction.objects.filter(option=obj, type='vote').count()
        return (option_votes / total_votes * 100) if total_votes > 0 else 0
    
    def get_image(self, obj):
        if not obj.image:
            return None
        url = obj.image.url
        return f"{settings.BASE_URL}{url if url.startswith('/') else '/' + url}"

class ParentCommentSerializer(serializers.ModelSerializer):
    user_info = serializers.SerializerMethodField()
    class Meta:
        model = PollInteraction
        fields = ['id', 'user', 'user_info', 'content', 'type', 'is_anonymous', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']

    def get_user_info(self, obj):
        if obj.is_anonymous:
            return None
        return {
            'id': obj.user.id,
            'username': obj.user.username,
            'is_premium': obj.user.is_premium,
            'name': obj.user.name,
            'profile_image': f"{settings.BASE_URL}{obj.user.image.url}" if obj.user.image else None
        }

class PollInteractionSerializer(serializers.ModelSerializer):
    parent = ParentCommentSerializer(read_only=True)
    user_info = serializers.SerializerMethodField()
    
    class Meta:
        model = PollInteraction
        fields = ['id', 'parent', 'user', 'user_info', 'type', 'content', 'is_anonymous', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']

    def get_user_info(self, obj):
        if obj.is_anonymous:
            return None
        return {
            'id': obj.user.id,
            'username': obj.user.username,
            'is_premium': obj.user.is_premium,
            'name': obj.user.name,
            'profile_image': f"{settings.BASE_URL}{obj.user.image.url}" if obj.user.image else None
        }


class PollTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = PollTag
        fields = ['id', 'title']
        read_only_fields = ['id']
        extra_kwargs = {
            'title': {'required': True},
        }


class PollTagPeopleSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_info = serializers.SerializerMethodField()
    class Meta:
        model = PollTagPeople
        fields = ['id', 'user', 'user_username', 'user_info']


    def _is_following(self, user):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return UserRelationship.objects.filter(sender=request.user, receiver=user, type='follow', status='active').exists()

    def _follow_request_sent(self, user):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return UserRelationship.objects.filter(sender=request.user, receiver=user, type='follow', status='pending').exists()

    def get_user_info(self, obj):
        if obj.user.image:
            profile_image = f"{settings.BASE_URL}{obj.user.image.url}"
        else:
            profile_image = None

        return {
            'id': obj.user.id,
            'username': obj.user.username,
            'is_premium': obj.user.is_premium,
            'name': obj.user.name,
            'profile_image': profile_image,
            'is_following': self._is_following(obj.user),
            'follow_request_sent': self._follow_request_sent(obj.user)
        }

 
class PollSerializer(serializers.ModelSerializer):
    image = Base64ImageField(required=False, allow_null=True)
    options = PollOptionSerializer(many=True, read_only=True, )
    topics = serializers.SerializerMethodField()
    tags = PollTagSerializer(many=True, read_only=True)
    tagged_people = PollTagPeopleSerializer(source='tagged_people.all', many=True, read_only=True)
    vote_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    react_count = serializers.SerializerMethodField()
    bookmark_count = serializers.SerializerMethodField()
    my_reaction = serializers.SerializerMethodField()
    poll_type = serializers.SerializerMethodField()
    image_full_url = serializers.SerializerMethodField()
    user_info = serializers.SerializerMethodField()
    is_my_poll = serializers.SerializerMethodField()
    is_boosted = serializers.SerializerMethodField()

    class Meta:
        model = Poll
        fields = [
            'id', 'user', 'title', 'user_info', 'image', 'image_full_url', 'duration', 
            'allow_comment', 'privacy', 'end_date', 'is_anonymous', 'is_draft',
            'created_at', 'updated_at', 'options', 'topics', 'tags', 'tagged_people',
            'vote_count', 'comment_count', 'react_count', 'bookmark_count', 'tags', 'my_reaction', 'poll_type', 'is_my_poll', 'is_boosted'
        ]
        extra_kwargs = {
            'tags': {'required': False},
        }
        read_only_fields = ['id', 'user', 'user_info', 'my_reaction', 'image_full_url', 'poll_type', 'is_my_poll', 'is_boosted', 'created_at', 'updated_at']

    def get_topics(self, obj):
        """Get topics through PollTopic relationship"""
        topics = obj.poll_topics.all().values('topic__id', 'topic__title', 'topic__image')
        return [
            {
                'id': topic['topic__id'],
                'title': topic['topic__title'],
                'image': self._build_absolute_image_url(topic['topic__image'])
            }
            for topic in topics
        ]

    def _build_absolute_image_url(self, image_value):
        if not image_value:
            return image_value

        image_str = str(image_value)
        if image_str.startswith('http://') or image_str.startswith('https://'):
            return image_str

        # Always absolute: WebSocket consumers serialize without a request,
        # and clients can't load a bare /media/... path.
        if not image_str.startswith('/'):
            image_str = f'/{image_str}'
        return f"{settings.BASE_URL}{image_str}"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.image:
            data['image'] = self._build_absolute_image_url(instance.image.url)
        else:
            data['image'] = None
        return data

    def get_vote_count(self, obj):
        return PollInteraction.objects.filter(poll=obj, type='vote').count()

    def get_comment_count(self, obj):
        return PollInteraction.objects.filter(poll=obj, type='comment').count()

    def get_react_count(self, obj):
        return PollInteraction.objects.filter(poll=obj, type='react').count()

    def get_bookmark_count(self, obj):
        return PollInteraction.objects.filter(poll=obj, type='bookmark').count()
    
    def get_image_full_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return self._build_absolute_image_url(obj.image.url)
            else:
                return f"{settings.BASE_URL}{obj.image.url}"
        return None
    
    def get_my_reaction(self, obj):
        user = self._get_context_user()
        if not user or not user.is_authenticated:
            return {
                'is_reacted': False,
                'is_bookmarked': False,
                'is_voted': False,
                'voted_option_id': False,
                'voted_is_anonymous': False,
            }

        polls = PollInteraction.objects.filter(poll=obj, user=user).all()
        return {
            'is_reacted': polls.filter(type='react').exists(),
            'is_bookmarked': polls.filter(type='bookmark').exists(),
            'is_voted': polls.filter(type='vote').exists(),
            'voted_option_id': polls.filter(type='vote').first().option_id if polls.filter(type='vote').exists() else False,
            'voted_is_anonymous': polls.filter(type='vote').first().is_anonymous if polls.filter(type='vote').exists() else False,
        }

    def get_is_my_poll(self, obj):
        user = self._get_context_user()
        if not user or not user.is_authenticated:
            return False
        return obj.user_id == user.id

    def _get_context_user(self):
        # DRF views pass real request in context['request']; websocket consumers pass context['user'].
        user = self.context.get('user')
        if user is not None:
            return user

        request = self.context.get('request')
        if request is None:
            return None

        # Backward compatibility: some call sites may pass user object as "request".
        if hasattr(request, 'is_authenticated') and not hasattr(request, 'build_absolute_uri'):
            return request

        return getattr(request, 'user', None)
    
    def get_poll_type(self, obj):
        # options with image (multiple_images, single_image, text_only)
        if obj.options.last() and obj.options.last().image not in (None, ''):
            return 'multiple_images'
        elif obj.image not in (None, ''):
            return 'single_image'
        elif obj.options.exists():
            return 'text_only'
        
    def get_user_info(self, obj):
        if obj.is_anonymous:
            # Generate consistent anonymous number based on user ID
            rng = random.Random(obj.user.id)
            random_number = rng.randint(1000, 9999)
            return {
                'id': None,
                'username': "Anonymous",
                'name': "Anonymous",
                'is_premium': False,
                'profile_image': None
            }
        return {
            'id': obj.user.id,
            'username': obj.user.username,
            'name': obj.user.name,
            'is_premium': obj.user.is_premium,
            'profile_image': f"{settings.BASE_URL}{obj.user.image.url}" if obj.user.image else None
        }
    
    def get_is_boosted(self, obj):
        from django.utils import timezone
        return PollBoost.objects.filter(poll=obj, expires_at__gt=timezone.now()).exists()

    def create(self, validated_data):
        """
        Create a poll with its associated options, topics, and tags.
        """
        validated_data['user'] = self.context['request'].user
        
        # Extract related data from context (passed in request)
        request_data = self.context.get('request').data if self.context else {}
        topics = self._normalize_payload_list(request_data, 'topics')
        options = self._normalize_payload_list(request_data, 'options')
        tags = self._normalize_payload_list(request_data, 'tags')
        tagged_peoples = self._normalize_payload_list(request_data, 'tagged_people')
        
        # Create the poll image from base64 string when needed.
        poll_image = validated_data.get('image')
        if isinstance(poll_image, str):
            poll_image = base64_to_image(poll_image)

        # Create the poll
        poll = Poll.objects.create(
            user=validated_data['user'],
            title=validated_data['title'],
            image=poll_image,
            duration=validated_data['duration'],
            allow_comment=validated_data['allow_comment'],
            privacy=validated_data['privacy'],
            end_date=validated_data['end_date'] if validated_data.get('end_date') else None,
            is_anonymous=validated_data['is_anonymous'],
            is_draft=validated_data.get('is_draft', False)
        )


        
        # Create poll options
        if options:
            for option_data in options:
                if isinstance(option_data, str):
                    parsed_option = self._parse_json_safely(option_data)
                    if isinstance(parsed_option, dict):
                        option_data = parsed_option
                    else:
                        option_data = {'title': option_data}

                if not isinstance(option_data, dict):
                    continue

                image_payload = option_data.get('image')
                image = base64_to_image(image_payload) if image_payload else None
                PollOption.objects.create(
                    poll=poll,
                    title=option_data.get('title', ''),
                    image=image if image else None
                )
        
        # Create poll topics
        if topics:
            topic_ids = topics if isinstance(topics, list) else [topics]
            for topic_id in topic_ids:
                try:
                    if isinstance(topic_id, dict):
                        topic_id = topic_id.get('id')
                    topic = Topic.objects.get(id=topic_id)
                    PollTopic.objects.create(poll=poll, topic=topic)
                except Topic.DoesNotExist:
                    pass
                except (TypeError, ValueError):
                    pass

        self._create_tags(poll, tags)

        # Create tagged people
        try:
            if tagged_peoples and isinstance(tagged_peoples, list):
                for user_id in tagged_peoples:
                    if isinstance(user_id, dict):
                        user_id = user_id.get('id') or user_id.get('user_id')
                    PollTagPeople.objects.get_or_create(poll=poll, user_id=user_id)
        except Exception:
            pass

        return poll

    def _create_tags(self, poll, tags):
        """Create PollTag rows from a list of strings or {"title": ...} objects."""
        if not tags or not isinstance(tags, list):
            return
        for tag_data in tags:
            if isinstance(tag_data, str):
                parsed_tag = self._parse_json_safely(tag_data)
                if isinstance(parsed_tag, (dict, str)):
                    tag_data = parsed_tag

            if isinstance(tag_data, str):
                title = tag_data.strip()
            elif isinstance(tag_data, dict):
                title = (tag_data.get('title') or '').strip()
            else:
                title = ''
            if title:
                PollTag.objects.create(poll=poll, title=title)

    def _normalize_payload_list(self, request_data, key):
        """Normalize QueryDict/list/json-string payloads into a python list."""
        if hasattr(request_data, 'getlist'):
            values = request_data.getlist(key)
            raw = values if len(values) > 1 else request_data.get(key, [])
        else:
            raw = request_data.get(key, [])

        if raw in (None, ''):
            return []

        if isinstance(raw, (list, tuple)):
            items = list(raw)
        else:
            items = [raw]

        if len(items) == 1 and isinstance(items[0], str):
            parsed = self._parse_json_safely(items[0])
            if isinstance(parsed, list):
                return parsed
            if parsed is not items[0]:
                return [parsed]

        return items

    def _parse_json_safely(self, value):
        if not isinstance(value, str):
            return value

        try:
            return json.loads(value)
        except (ValueError, TypeError):
            return value
        

    def update(self, instance, validated_data):
        """Update a poll and its related options, topics, and tags."""
        # For simplicity, this example only updates the poll's main fields.
        # You can extend this method to handle updates to options, topics, and tags as needed.
        instance.title = validated_data.get('title', instance.title)
        
        poll_image = validated_data.get('image')
        if isinstance(poll_image, str):
            poll_image = base64_to_image(poll_image)
        
        if poll_image is not None:
            instance.image = poll_image
        elif str(self.context['request'].data.get('remove_image', '')).lower() in ('true', '1'):
            # The poll is no longer a single-image poll (e.g. a draft switched to text).
            instance.image = None
        
        instance.duration = validated_data.get('duration', instance.duration)
        instance.allow_comment = validated_data.get('allow_comment', instance.allow_comment)
        instance.privacy = validated_data.get('privacy', instance.privacy)
        instance.end_date = validated_data.get('end_date', instance.end_date)
        instance.is_anonymous = validated_data.get('is_anonymous', instance.is_anonymous)
        instance.is_draft = validated_data.get('is_draft', instance.is_draft)
        instance.save()
        
        request_data = self.context.get('request').data
        if 'options' in request_data:
            options = self._normalize_payload_list(request_data, 'options')
            kept_ids = []
            for option_data in options:
                if isinstance(option_data, str):
                    parsed = self._parse_json_safely(option_data)
                    option_data = parsed if isinstance(parsed, dict) else {'title': option_data}
                if not isinstance(option_data, dict):
                    continue

                image_payload = option_data.get('image')
                option = None
                option_id = option_data.get('id')
                if option_id:
                    option = PollOption.objects.filter(id=option_id, poll=instance).first()

                if option:
                    # Existing option: update in place so its votes are kept.
                    option.title = option_data.get('title', option.title)
                    if isinstance(image_payload, str) and image_payload:
                        image = base64_to_image(image_payload)
                        if image:
                            option.image = image
                    option.save()
                else:
                    image = base64_to_image(image_payload) if image_payload else None
                    option = PollOption.objects.create(
                        poll=instance,
                        title=option_data.get('title', ''),
                        image=image if image else None
                    )
                kept_ids.append(option.id)

            # Options left out of the payload were removed by the user.
            instance.options.exclude(id__in=kept_ids).delete()

        if 'topics' in self.context.get('request').data:
            topics = self._normalize_payload_list(self.context['request'].data, 'topics')
            if topics is not None:
                instance.poll_topics.all().delete()
                for topic_id in topics:
                    try:
                        if isinstance(topic_id, dict):
                            topic_id = topic_id.get('id')
                        topic = Topic.objects.get(id=topic_id)
                        PollTopic.objects.create(poll=instance, topic=topic)
                    except Topic.DoesNotExist:
                        pass
                    except (TypeError, ValueError):
                        pass

        if 'tags' in request_data:
            instance.tags.all().delete()
            self._create_tags(instance, self._normalize_payload_list(request_data, 'tags'))

        if 'tagged_people' in request_data:
            # Replace the tagged people with the ids sent; keep existing rows (and their approval) for ids still present.
            ids = []
            for item in self._normalize_payload_list(request_data, 'tagged_people'):
                if isinstance(item, dict):
                    item = item.get('id') or item.get('user_id')
                try:
                    ids.append(int(item))
                except (TypeError, ValueError):
                    continue
            instance.tagged_people.exclude(user_id__in=ids).delete()
            for user_id in ids:
                PollTagPeople.objects.get_or_create(poll=instance, user_id=user_id)

        return instance
        

from collections import Counter
from datetime import date
from django.contrib.auth import get_user_model

class PollDemographicsSerializer(serializers.ModelSerializer):
    age = serializers.SerializerMethodField()
    gender = serializers.SerializerMethodField()
    ethnicity = serializers.SerializerMethodField()
    total_votes = serializers.SerializerMethodField()

    class Meta:
        model = Poll
        fields = ["id", "total_votes", "age", "gender", "ethnicity"]

    def _get_voter_users(self, poll):
        user_ids = (
            PollInteraction.objects
            .filter(poll=poll, type="vote")
            .exclude(user_id__isnull=True)
            .values_list("user_id", flat=True)
            .distinct()
        )
        User = get_user_model()
        return User.objects.filter(id__in=user_ids)

    def _percent(self, part, total):
        return round((part / total) * 100, 2) if total else 0

    def _get_choice_display_map(self, field_name):
        return dict(get_user_model()._meta.get_field(field_name).choices)

    def _normalize_gender_label(self, value):
        if not value:
            return "Unknown"

        choice_map = self._get_choice_display_map("gender")
        normalized_value = str(value).strip()
        return choice_map.get(normalized_value, normalized_value.replace('_', ' ').title())

    def _normalize_ethnicity_label(self, value):
        normalized_value = (str(value).strip() if value else "")
        if not normalized_value or normalized_value == 'prefer_not_to_say':
            return "Unknown"

        choice_map = self._get_choice_display_map("ethnicity")
        return choice_map.get(normalized_value, normalized_value.replace('_', ' ').title())

    def _age_from_user(self, user):
        dob = getattr(user, "date_of_birth", None)
        if not dob:
            return getattr(user, "age", None)
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    def get_total_votes(self, obj):
        return (
            PollInteraction.objects
            .filter(poll=obj, type="vote")
            .exclude(user_id__isnull=True)
            .values("user_id")
            .distinct()
            .count()
        )

    def get_age(self, obj):
        buckets = [
            ("Under 18", lambda a: a is not None and a < 18),
            ("18-24",    lambda a: a is not None and 18 <= a <= 24),
            ("25-34",    lambda a: a is not None and 25 <= a <= 34),
            ("35-44",    lambda a: a is not None and 35 <= a <= 44),
            ("45-54",    lambda a: a is not None and 45 <= a <= 54),
            ("55-64",    lambda a: a is not None and 55 <= a <= 64),
            ("65+",      lambda a: a is not None and a >= 65),
        ]

        users = self._get_voter_users(obj)
        total = users.count()
        counts = {label: 0 for label, _ in buckets}

        not_specified = 0
        for user in users:
            age = self._age_from_user(user)
            for label, fn in buckets:
                if fn(age):
                    counts[label] += 1
                    break
            else:
                not_specified += 1

        rows = [
            {"label": label, "count": counts[label], "percentage": self._percent(counts[label], total)}
            for label, _ in buckets
        ]
        # Voters without a birth date still count toward the total, so show
        # them too; otherwise the percentages would not add up to 100.
        if not_specified:
            rows.append({
                "label": "Not specified",
                "count": not_specified,
                "percentage": self._percent(not_specified, total),
            })
        return rows

    def get_gender(self, obj):
        users = self._get_voter_users(obj)
        total = users.count()

        counter = Counter()
        for user in users:
            label = self._normalize_gender_label(getattr(user, "gender", None))
            counter[label] += 1

        return [
            {"label": label, "count": count, "percentage": self._percent(count, total)}
            for label, count in counter.most_common()
        ]

    def get_ethnicity(self, obj):
        users = self._get_voter_users(obj)
        total = users.count()

        counter = Counter()
        for user in users:
            label = self._normalize_ethnicity_label(getattr(user, "ethnicity", None))
            counter[label] += 1

        return [
            {"label": label, "count": count, "percentage": self._percent(count, total)}
            for label, count in counter.most_common()
        ]
