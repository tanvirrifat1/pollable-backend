 
from requests import request

from accounts.utils import OTPSendError, create_reset_secret, send_otp_phone, verify_otp, verify_reset_secret
from rest_framework import status
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from django.core.paginator import Paginator
from django.contrib.auth import authenticate
from django.db.models import Exists, OuterRef, Q
from polls.models import Topic
from social.models import UserRelationship
from votely_backend.api.response import ApiResponse
from rest_framework.decorators import APIView, action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.mail import send_mail
from django.conf import settings

from .serializers import *
from .models import *





class RegisterView(APIView):
    permission_classes = [AllowAny]
    serializers_class = SignUpSerializer
    def post(self, request):
        # An unverified account (OTP never completed) must not block signing up
        # again with the same phone; the unique validator would reject it.
        phone = request.data.get('phone')
        if phone:
            CustomUser.objects.filter(phone=phone, is_verified=False).delete()

        serializer = self.serializers_class(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            try:
                sms_sent = send_otp_phone(user.phone)
            except OTPSendError as e:
                user.delete()
                return ApiResponse.error(
                    message=str(e),
                    details={'phone': [str(e)]},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            return ApiResponse.success(
                message=sms_sent,
                data=serializer.data,
                status_code=status.HTTP_201_CREATED
            )
        return ApiResponse.error(
            message='Invalid data provided.',
            details=serializer.errors
        )
    
    

class OnboardingView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OnboardingSerializer
    def post(self, request):
        """
        Onboard the authenticated user with role, mode, partner code, and children.
        """
        user = request.user
        serializer = self.serializer_class(user, data=request.data, partial=True)
        if not serializer.is_valid():
            return ApiResponse.error(
                message='Invalid data provided.',
                details=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        serializer.save()
        data = serializer.data
        return ApiResponse.success(
            message="Onboarding completed successfully.",
            data=data,
            status_code=status.HTTP_200_OK
        )

    


class LoginView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        phone = request.data.get('phone')
        password = request.data.get('password')
        user = authenticate(request, phone=phone, password=password)

        if user is not None:
            if not user.is_verified:
                return ApiResponse.error(
                    message='Account is not verified. Please verify your account before logging in.',
                    status_code=status.HTTP_403_FORBIDDEN
                )
            refresh = RefreshToken.for_user(user)
            return ApiResponse.success(
                message='Login successful.',
                data={
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                },
                status_code=status.HTTP_200_OK
            )
        else:
            return ApiResponse.error(
                message='Invalid phone number or password.',
                status_code=status.HTTP_401_UNAUTHORIZED
            )


class OTPVerificationView(APIView):
    permission_classes = []

    def post(self, request):
        action = request.data.get('action')  # account_verify, resend_otp, reset_request_activate
        if action == 'account_verify':
            otp = request.data.get('otp')
            phone = request.data.get('phone')
            user = CustomUser.objects.filter(phone=phone).first()
            if not user:
                return ApiResponse.error(
                    message='User with this phone number does not exist.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            if user.is_verified:
                return ApiResponse.error(
                    message='This account is already verified.',
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            if verify_otp(user.phone, otp):
                user.is_verified = True
                user.is_active = True
                user.save()
                OTP.objects.filter(user=user, otp_code=otp).delete()  # Consume the OTP
                refresh = RefreshToken.for_user(user)
                return ApiResponse.success(
                    data={
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                    },
                    message='Account verified successfully.',
                    status_code=status.HTTP_200_OK
                )
            else:
                return ApiResponse.error(
                    message='Invalid OTP provided.',
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        elif action == 'resend_otp':
            phone = request.data.get('phone')
            user = CustomUser.objects.filter(phone=phone).first()
            if not user:
                return ApiResponse.error(
                    message='User with this phone number does not exist.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            try:
                send_otp_phone(user.phone)
            except OTPSendError as e:
                return ApiResponse.error(message=str(e), status_code=status.HTTP_400_BAD_REQUEST)
            return ApiResponse.success(
                message='A new OTP has been sent to your phone.',
                status_code=status.HTTP_200_OK
            )
        
        elif action == 'reset_request_activate':
            otp = request.data.get('otp')
            phone = request.data.get('phone')
            user = CustomUser.objects.filter(phone=phone).first()
            if not user:
                return ApiResponse.error(
                    message='User with this phone number does not exist.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            if verify_otp(user.phone, otp):
                # Mark the OTP as consumed or delete it
                OTP.objects.filter(user=user, otp_code=otp).delete()
                reset_secret = create_reset_secret(user)  # Create a new OTP for password reset
                return ApiResponse.success(
                    data={'reset_secret': reset_secret},
                    message='OTP verified successfully. You can now reset your password.',
                    status_code=status.HTTP_200_OK
                )
            else:
                return ApiResponse.error(
                    message='Invalid OTP provided.',
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        else:
            return ApiResponse.error(
                message='Invalid action specified.',
                status_code=status.HTTP_400_BAD_REQUEST
            )




class PasswordManagementView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        action = request.data.get('action')  # reset_password_request, reset_password, change_password
        if action == 'reset_password_request':
            phone = request.data.get('phone')
            user = CustomUser.objects.filter(phone=phone).first()
            if not user:
                return ApiResponse.error(
                    message='User with this phone number does not exist.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            try:
                send_otp_phone(user.phone)
            except OTPSendError as e:
                return ApiResponse.error(message=str(e), status_code=status.HTTP_400_BAD_REQUEST)
            return ApiResponse.success(
                message='A password reset OTP has been sent to your phone.',
                status_code=status.HTTP_200_OK
            )
        elif action == 'reset_password':
            phone = request.data.get('phone')
            reset_secret = request.data.get('reset_secret')
            new_password = request.data.get('new_password') or ''
            user = CustomUser.objects.filter(phone=phone).first()
            if not user:
                return ApiResponse.error(
                    message='User with this phone number does not exist.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            if len(new_password) < 6:
                return ApiResponse.error(
                    message='New password must be at least 6 characters.',
                    details={'new_password': ['New password must be at least 6 characters.']},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            if verify_reset_secret(user, reset_secret):
                user.set_password(new_password)
                user.save()
                return ApiResponse.success(
                    message='Password reset successfully.',
                    status_code=status.HTTP_200_OK
                )
            else:
                return ApiResponse.error(
                    message='Invalid OTP provided.',
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        
        elif action == 'change_password':
            user = request.user
            old_password = request.data.get('old_password') or ''
            new_password = request.data.get('new_password') or ''
            if not user.is_authenticated:
                return ApiResponse.error(
                    message='Authentication required.',
                    status_code=status.HTTP_401_UNAUTHORIZED
                )
            if len(new_password) < 6:
                return ApiResponse.error(
                    message='New password must be at least 6 characters.',
                    details={'new_password': ['New password must be at least 6 characters.']},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            if not user.check_password(old_password):
                return ApiResponse.error(
                    message='Old password is incorrect.',
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            if old_password == new_password:
                return ApiResponse.error(
                    message='New password cannot be the same as the old password.',
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            user.set_password(new_password)
            user.save()
            return ApiResponse.success(
                message='Password changed successfully.',
                status_code=status.HTTP_200_OK
            )    
        
        else:
            return ApiResponse.error(
            message='Invalid action specified.',
            status_code=status.HTTP_400_BAD_REQUEST
        )

class ProfileView(APIView):
    permission_classes = [AllowAny]
    # JSON is needed for DELETE (password + reason); PUT stays multipart for image upload.
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        user = request.user
        user_id = request.query_params.get('user_id')
        username = request.query_params.get('username')
        if user_id or username:
            # Look up someone else's profile by id, or by username (web profile URLs).
            lookup = CustomUser.objects.filter(is_active=True)
            user = lookup.filter(id=user_id).first() if user_id else lookup.filter(username__iexact=username).first()
            if not user:
                return ApiResponse.error(
                    message='User not found.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
        elif not request.user.is_authenticated:
            return ApiResponse.error(
                message='Authentication required to view own profile.',
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        
        serializer = ProfileSerializer(user, context={'request': request})
        data = serializer.data
        is_me = request.user.is_authenticated and request.user.id == user.id
        if not is_me:
            # Contact and personal details are only for the account owner.
            for field in ('phone', 'email', 'date_of_birth', 'gender', 'ethnicity', 'profile_complete'):
                data.pop(field, None)
        if request.user.is_authenticated:
            data['is_me'] = is_me
            data['follow_request_sent'] = UserRelationship.objects.filter(sender=request.user, receiver=user, type='follow', status='pending').exists()
            data['is_following'] = UserRelationship.objects.filter(sender=request.user, receiver=user, type='follow', status='active').exists()
            data['is_followed_by_user'] = UserRelationship.objects.filter(sender=user, receiver=request.user, type='follow', status='active').exists()
        else:
            data['is_me'] = False
            data['follow_request_sent'] = False
            data['is_following'] = False
            data['is_followed_by_user'] = False
        # Private accounts show their polls and connections to followers only.
        data['can_view_content'] = bool(is_me or not user.is_private or data['is_following'])
        return ApiResponse.success(
            message='Profile retrieved successfully.',
            data=data,
            status_code=status.HTTP_200_OK
        )
    
    def put(self, request):
        user = request.user
        if not user.is_authenticated:
            return ApiResponse.error(
                message='Authentication required.',
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        serializer = ProfileSerializer(user, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return ApiResponse.success(
                message='Profile updated successfully.',
                data=serializer.data,
                status_code=status.HTTP_200_OK
            )
        return ApiResponse.error(
            message='Invalid data provided.',
            details=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    
    def delete(self, request):
        user = request.user
        if not user.is_authenticated:
            return ApiResponse.error(
                message='Authentication required.',
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        reason = request.data.get('reason')
        password = request.data.get('password')
        if not user.check_password(password):
            return ApiResponse.error(
                message='Incorrect password.',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        # soft delete 
        user.is_active = False
        user.save() 
        UserDeleteRequest.objects.create(
            user=user,
            reason=reason
        )
        return ApiResponse.success(
            message='Your account has been scheduled for deletion. You will receive an email notification once the deletion is complete.',
            status_code=status.HTTP_200_OK
        )

class UserDeleteAdminView(APIView):
    def get(self, request):
        user_id = request.query_params.get('user_id')
        if user_id:
            user = CustomUser.objects.filter(id=user_id).first()
            if not user:
                return ApiResponse.error(
                    message='User not found.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            request_list = UserDeleteRequest.objects.filter(user=user)
        else:
            request_list = UserDeleteRequest.objects.all()
        
        serializer = UserDeleteRequestSerializer(request_list, many=True)
        return ApiResponse.success(
            message='User delete requests retrieved successfully.',
            data=serializer.data,
            status_code=status.HTTP_200_OK
        )   

    def post(self, request):
        user = request.user
        request_id = request.data.get('request_id')
        if not request_id:
            return ApiResponse.error(
                message='Request ID is required.',
                status_code=status.HTTP_400_BAD_REQUEST
            )
        delete_request = UserDeleteRequest.objects.filter(id=request_id).first()
        if not delete_request:
            return ApiResponse.error(
                message='Request not found.',
                status_code=status.HTTP_404_NOT_FOUND
            )
        email = delete_request.user.email
        # delete user (this will cascade delete the UserDeleteRequest)
        delete_request.user.delete()

        # send email
        if email:
            try:
                send_mail(
                    subject='Account Deletion Notification',
                    message='Hello, your account has been successfully deleted from our platform.',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=True,
                )
            except Exception as e:
                print(f"Error sending deletion email: {e}")
        
        return ApiResponse.success(
            message='Your account has been deleted.',
            status_code=status.HTTP_200_OK
        )   


class UserPrivacyView(APIView):
    def put(self, request):
        user = request.user 
        account_private_mode = request.data.get('private_mode')

        if account_private_mode and account_private_mode == "private":
            user.is_private = True
        elif account_private_mode and account_private_mode == "public":
            user.is_private = False
        else:
            return ApiResponse.error(
                message='Invalid value for private_mode. Expected "private" or "public".',
                details={'private_mode': ['Expected values are "private" or "public".']},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        user.save()
        serializer = ProfileSerializer(user, context={'request': request})
        return ApiResponse.success(
            message='Profile updated successfully.',
            data=serializer.data,
            status_code=status.HTTP_200_OK
        ) 

class InterestSelectionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        GET /profile/interests/ - Get available topics or user's selected interests
        ?action=my_interests - Get user's current interests
        """
        action = request.query_params.get('action')
        user = request.user
        
        if action == 'my_interests':
            # Return user's current interests
            user_interests = user.interests.all()
            from accounts.serializers import UserInterestListSerializer
            serializer = UserInterestListSerializer(user_interests, many=True)
            return ApiResponse.success(
                message='User interests retrieved successfully.',
                data={'interests': serializer.data},
                status_code=status.HTTP_200_OK
            )
        
        # Return all available topics
        from polls.models import Topic
        topics = Topic.objects.all().values('id', 'title')
        return ApiResponse.success(
            message='Available topics retrieved successfully.',
            data={'topics': list(topics)},
            status_code=status.HTTP_200_OK
        )

    def put(self, request):
        """
        PUT /profile/interests/ - Update user's interests
        Expected data: [1, 2, 3] or {"topics": [1, 2, 3]}
        """
        user = request.user
        
        # Extract topic_ids from request data - handle multiple formats
        topic_ids = None
        
        # Check if data is a list or tuple (direct format: [1, 2, 3])
        if isinstance(request.data, (list, tuple)):
            topic_ids = list(request.data)
        # Check if data is a dict (object format: {"topics": [1, 2, 3]})
        elif isinstance(request.data, dict):
            topic_ids = request.data.get('topics', [])
            if isinstance(topic_ids, (list, tuple)):
                topic_ids = list(topic_ids)
        
        # Validate input
        if not topic_ids or not isinstance(topic_ids, list):
            return ApiResponse.error(
                message='Invalid input format. Expected a list of topic IDs.',
                details={'topics': ['Provide either [1, 2, 3] or {"topics": [1, 2, 3]}']},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        if not topic_ids:
            return ApiResponse.error(
                message='No topics provided.',
                details={'topics': ['At least one topic is required']},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Validate all topics exist
            topics = Topic.objects.filter(id__in=topic_ids)
            if topics.count() != len(topic_ids):
                invalid_ids = set(topic_ids) - set(topics.values_list('id', flat=True))
                return ApiResponse.error(
                    message='Some topics do not exist.',
                    details={'invalid_topic_ids': list(invalid_ids)},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Clear existing interests and add new ones
            UserInterest.objects.filter(user=user).delete()
            
            for topic_id in topic_ids:
                topic = topics.get(id=topic_id)
                UserInterest.objects.create(user=user, topic=topic)
            
            # Return updated interests
            user_interests = user.interests.all()
            from accounts.serializers import UserInterestListSerializer
            serializer = UserInterestListSerializer(user_interests, many=True)
            
            return ApiResponse.success(
                message='Interests updated successfully.',
                data={'interests': serializer.data},
                status_code=status.HTTP_200_OK
            )
        
        except Exception as e:
            return ApiResponse.error(
                message='Error updating interests.',
                details={'error': str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )




class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        search = request.query_params.get('search', '').strip()

        try:
            page = max(int(request.query_params.get('page', 1)), 1)
        except (TypeError, ValueError):
            page = 1

        try:
            page_size = int(request.query_params.get('page_size', 20))
            page_size = min(max(page_size, 1), 100)
        except (TypeError, ValueError):
            page_size = 20

        followers_subquery = UserRelationship.objects.filter(
            sender=OuterRef('pk'),
            receiver=request.user,
            type='follow',
            status__in=['active', 'accepted']
        )

        # Deleted / deactivated accounts don't show up in search.
        users_qs = CustomUser.objects.filter(is_active=True).exclude(id=request.user.id).annotate(
            is_follower=Exists(followers_subquery)
        )

        if search:
            # Not by phone: that would let anyone probe who has which number.
            users_qs = users_qs.filter(
                Q(username__icontains=search)
                | Q(name__icontains=search)
            )

        users_qs = users_qs.order_by('-is_follower', '-created_at')

        paginator = Paginator(users_qs, page_size)
        page_obj = paginator.get_page(page)

        serializer = UserSerializer(page_obj.object_list, many=True, context={'request': request})
        # Other people's phone numbers are private: never list them.
        users = [{k: v for k, v in user.items() if k != 'phone'} for user in serializer.data]
        return ApiResponse.success(
            message='User list retrieved successfully.',
            data={
                'users': users,
                'pagination': {
                    'page': page_obj.number,
                    'page_size': page_size,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count,
                    'has_next': page_obj.has_next(),
                    'has_previous': page_obj.has_previous(),
                }
            },
            status_code=status.HTTP_200_OK
        )
    


class SettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        settings = request.user.settings
        serializer = SettingsSerializer(settings)
        return ApiResponse.success(
            message='Settings retrieved successfully.',
            data=serializer.data,
            status_code=status.HTTP_200_OK
        )
    
    def put(self, request):
        settings = request.user.settings
        serializer = SettingsSerializer(settings, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return ApiResponse.success(
                message='Settings updated successfully.',
                data=serializer.data,
                status_code=status.HTTP_200_OK
            )
        return ApiResponse.error(
            message='Invalid data provided.',
            details=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST
        )