from django.urls import path
from .views import *



urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    # post: register a new user and send OTP for verification
    path('onboard/', OnboardingView.as_view(), name='onboard'),
    # post: onboard the authenticated user with role, mode, partner code, and children
    path('login/', LoginView.as_view(), name='login'),
    path('otp-verify/', OTPVerificationView.as_view(), name='verify-otp'),
    # post: verify the OTP, action =[account_verify, resend_otp, reset_request_activate, reset_password]
    path('password/', PasswordManagementView.as_view(), name='password-management'),
    # post: manage password actions like reset request, activate reset, and reset password
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/update-privacy/', UserPrivacyView.as_view(), name='update-privacy'),
    # get: retrieve user profile, put: update user profile, delete: delete user account
    path('profile/interests/', InterestSelectionView.as_view(), name='profile-update'),
    # get: retrieve user interests, put: update user interests
    path('users/', UserListView.as_view(), name='user-list'),
    # get: retrieve list of users
    path('settings/', SettingsView.as_view(), name='user-settings'),
    path('admin/user-delete-requests/', UserDeleteAdminView.as_view(), name='user-delete-requests'),
]


