from email.mime import image

from rest_framework import serializers
from django.conf import settings
from django.contrib.auth import get_user_model

from accounts.models import UserInterest, Settings, UserDeleteRequest
from billing.utils import SubscriptionUtils
from polls.models import Topic
from social.models import UserRelationship

User = get_user_model()



class SignUpSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    class Meta:
        model = User
        fields = [
            'username',
            'name',
            'phone',
            'email',
            'password',
        ]
        extra_kwargs = {
            'email': {'required': False, 'allow_blank': True},
        }

    def create(self, validated_data):
        phone = validated_data['phone']

        existing_user = User.objects.filter(phone=phone, is_verified=True).first()

        if existing_user:
            if existing_user.is_verified:
                raise serializers.ValidationError(
                    "A verified user with this phone number already exists."
                )
            return existing_user
        unverified_user = User.objects.filter(phone=phone, is_verified=False).first()
        if unverified_user:
            unverified_user.delete()

        user = User.objects.create(
            username=validated_data['username'],
            name=validated_data.get('name', ''),
            phone=phone,
            email=validated_data.get('email', ''),
            is_active=False,
            is_verified=False,
        )
        user.set_password(validated_data['password'])
        user.save()
        return user
        


class OnboardingSerializer(serializers.ModelSerializer):
    """Serializer for user signup with role-based child handling."""
    topics = serializers.ListField(child=serializers.CharField(), required=False)
    class Meta:
        """
        date_of_birth format: YYYY-MM-DD,
        """
        model = User
        fields = [
            'date_of_birth',
            'gender',
            'ethnicity',
            'image',
            'biodata',
            'topics',
        ] 
        extra_kwargs = {
            'date_of_birth': {'required': True},
            'gender': {'required': True},
            'ethnicity': {'required': True},
            'image': {'required': False},
            'biodata': {'required': False},
            'topics': {'required': False},
        }

    def create(self, validated_data):
        user = self.context['request'].user
        UserInterest.objects.filter(user=user).delete()  # Clear existing interests
        for topic_id in validated_data['topics']:
            UserInterest.objects.create(user=user, topic_id=topic_id)
        return super().create(validated_data)   


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile retrieval and update."""
    poll_count = serializers.SerializerMethodField()
    follower_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    full_image = serializers.SerializerMethodField()
    profile_complete = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'name',
            'phone',
            'email',
            'date_of_birth',
            'gender',
            'ethnicity',
            'image',
            'biodata',
            'is_private',
            'is_premium',
            'is_verified',
            'poll_count',
            'follower_count',
            'following_count',
            'full_image',
            'profile_complete',

        ]
        read_only_fields = ['id', 'username', 'phone', 'is_verified', 'is_premium', 'poll_count', 'follower_count', 'following_count', 'full_image', 'profile_complete']

        extra_kwargs = {
            'username': {'read_only': True},
            'phone': {'read_only': True},
            'email': {'required': False, 'allow_blank': True},
            'date_of_birth': {'required': False},
            'gender': {'required': False},
            'ethnicity': {'required': False},
            'image': {'required': False},
            'biodata': {'required': False},
            'is_private': {'required': False},
            'is_premium': {'required': False},
            'is_verified': {'required': False},
        }

    def update(self, instance, validated_data):
        instance.name = validated_data.get('name', instance.name)
        instance.image = validated_data.get('image', instance.image)
        instance.email = validated_data.get('email', instance.email)
        instance.date_of_birth = validated_data.get('date_of_birth', instance.date_of_birth)
        instance.gender = validated_data.get('gender', instance.gender)
        instance.ethnicity = validated_data.get('ethnicity', instance.ethnicity)
        instance.biodata = validated_data.get('biodata', instance.biodata)
        instance.is_private = validated_data.get('is_private', instance.is_private)
        instance.username = instance.username  # Ensure username remains unchanged
        
        
        instance.save()
        return instance

    def to_representation(self, instance):
        """Customize image field to return absolute URI."""
        data = super().to_representation(instance)
        request = self.context.get('request')
        if instance.image:
            if request:
                data['image'] = request.build_absolute_uri(instance.image.url)
            else:
                data['image'] = instance.image.url
        else:
            data['image'] = None
        return data

    
    def get_poll_count(self, obj):
        # Drafts are private to their author and are not shown on the profile.
        return obj.polls.filter(is_draft=False).count()
    
    def get_follower_count(self, obj):
        return UserRelationship.objects.filter(receiver=obj, type='follow', status='active').count()
    
    def get_following_count(self, obj):
        return UserRelationship.objects.filter(sender=obj, type='follow', status='active').count()
    
    def get_full_image(self, obj):
        request = self.context.get('request')
        if obj.image:
            if request:
                return f"{settings.BASE_URL}{obj.image.url}"
            return f"{settings.BASE_URL}{obj.image.url}"
        return None
    
    def get_profile_complete(self, obj):
        if obj.name and obj.date_of_birth and obj.gender and obj.ethnicity and obj.image:
            return True
        return False


class UserInterestSerializer(serializers.Serializer):
    """Serializer for managing user interests"""
    topic_id = serializers.IntegerField(required=True)
    
    def validate_topic_id(self, value):
        from polls.models import Topic
        try:
            Topic.objects.get(id=value)
        except Topic.DoesNotExist:
            raise serializers.ValidationError(f"Topic with id {value} does not exist.")
        return value
    
    def create(self, validated_data):
        from polls.models import Topic
        user = self.context['request'].user
        topic_id = validated_data.get('topic_id')
        topic = Topic.objects.get(id=topic_id)
        
        # Get or create UserInterest
        user_interest, created = UserInterest.objects.get_or_create(
            user=user,
            topic=topic
        )
        return {'id': user_interest.id, 'topic_id': topic_id, 'topic_title': topic.title}


class UserInterestListSerializer(serializers.ModelSerializer):
    """Serializer for displaying user interests"""
    topic_title = serializers.SerializerMethodField()
    topic_id = serializers.SerializerMethodField()
    
    class Meta:
        model = UserInterest
        fields = ['id', 'topic_id', 'topic_title']
    
    def get_topic_title(self, obj):
        return obj.topic.title
    
    def get_topic_id(self, obj):
        return obj.topic.id


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user details"""
    image = serializers.SerializerMethodField()
    class Meta:
        model = User
        fields = ['id', 'username', 'name', 'phone', 'image', 'is_premium']


    def get_image(self, obj):
        request = self.context.get('request')
        if obj.image:
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class SettingsSerializer(serializers.ModelSerializer):
    """Serializer for user settings
    demo:
        {
        "notification_on": true,
        "theme": "dark/light"
        }
    """

    class Meta:
        model = Settings
        fields = ['user', 'notification_on', 'theme']
        read_only_fields = ['user']

class UserDeleteRequestSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    class Meta:
        model = UserDeleteRequest
        fields = ['id', 'user', 'reason', 'requested_at', 'deleted_at']