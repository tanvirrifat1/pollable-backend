from django.contrib import admin
from django.utils.html import format_html
from .models import CustomUser, OTP, UserInterest, Settings


# Material Design Color Palette
MATERIAL_COLORS = {
    'primary': '#1976D2',
    'primary_light': '#42A5F5',
    'primary_dark': '#1565C0',
    'accent': '#FF4081',
    'success': '#4CAF50',
    'error': '#F44336',
    'warning': '#FF9800',
    'info': '#2196F3',
    'secondary': '#757575',
}

# Customize Admin Site with Material Design
admin.site.site_header = "Pollable Admin"
admin.site.site_title = "Pollable Admin Portal"
admin.site.index_title = "Welcome"


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('username_display', 'phone_display', 'email_link', 'is_verified_badge', 'subscription_status', 'user_actions', 'created_at_short')
    list_filter = ('is_active', 'is_verified', 'is_premium', 'created_at')
    search_fields = ('username', 'email', 'phone', 'name')
    readonly_fields = ('created_at', 'id_display')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Account Information', {
            'fields': ('id_display', 'username', 'phone', 'email', 'name', 'is_verified', 'is_active')
        }),
        ('Profile Details', {
            'fields': ('date_of_birth', 'gender', 'ethnicity', 'biodata', 'image')
        }),
        ('Permissions', {
            'fields': ('is_staff', 'is_superuser', 'role'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_private', 'is_deleted', 'is_premium'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def id_display(self, obj):
        return format_html('<code>{}</code>', obj.id)
    id_display.short_description = 'User ID'
    
    def username_display(self, obj):
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500; display: inline-block;">{}</span>',
            MATERIAL_COLORS['primary'], obj.username
        )
    username_display.short_description = 'Username'
    
    def phone_display(self, obj):
        return format_html(
            '<span style="color: {}; font-weight: 500;">{}</span>',
            MATERIAL_COLORS['info'], obj.phone or '-'
        )
    phone_display.short_description = 'Phone'
    
    def email_link(self, obj):
        if obj.email:
            return format_html('<a href="mailto:{}" style="color: {};">{}</a>', obj.email, MATERIAL_COLORS['accent'], obj.email)
        return '-'
    email_link.short_description = 'Email'
    
    def is_verified_badge(self, obj):
        if obj.is_verified:
            return format_html(
                '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500;">Verified</span>',
                MATERIAL_COLORS['success']
            )
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500;">Unverified</span>',
            MATERIAL_COLORS['error']
        )
    is_verified_badge.short_description = 'Verification'
    
    def subscription_status(self, obj):
        try:
            sub = obj.subscription
            status_colors = {
                'free': MATERIAL_COLORS['secondary'],
                'premium': '#FFD700',
                'trial': MATERIAL_COLORS['info'],
                'expired': MATERIAL_COLORS['error']
            }
            color = status_colors.get(sub.status, MATERIAL_COLORS['secondary'])
            return format_html(
                '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500;">{}</span>',
                color,
                sub.status.upper()
            )
        except:
            return format_html(
                '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500;">Free</span>',
                MATERIAL_COLORS['secondary']
            )
    subscription_status.short_description = 'Subscription'
    
    def user_actions(self, obj):
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/" style="color: {}; text-decoration: none; font-weight: 500;">Edit</a>',
            obj.id, MATERIAL_COLORS['primary']
        )
    user_actions.short_description = 'Actions'
    
    def created_at_short(self, obj):
        return obj.created_at.strftime('%d %b %Y')
    created_at_short.short_description = 'Joined'


# @admin.register(OTP)
# class OTPAdmin(admin.ModelAdmin):
#     list_display = ('user_phone', 'otp_masked', 'is_valid_badge', 'created_at_short')
#     list_filter = ('created_at',)
#     search_fields = ('user__phone', 'user__email')
#     readonly_fields = ('created_at', 'user', 'otp_code')
#     ordering = ('-created_at',)
    
#     fieldsets = (
#         ('OTP Information', {
#             'fields': ('user', 'otp_code', 'created_at')
#         }),
#     )
    
#     def user_phone(self, obj):
#         return format_html(
#             '<span style="color: {}; font-weight: 500;">{} ({})</span>',
#             MATERIAL_COLORS['info'], obj.user.phone, obj.user.username
#         )
#     user_phone.short_description = 'User'
    
#     def otp_masked(self, obj):
#         return format_html(
#             '<code style="background-color: #f5f5f5; padding: 4px 8px; border-radius: 3px; color: {};">****{}</code>',
#             MATERIAL_COLORS['secondary'], obj.otp_code[-2:]
#         )
#     otp_masked.short_description = 'OTP Code'
    
#     def is_valid_badge(self, obj):
#         if obj.is_valid():
#             return format_html(
#                 '<span style="background-color: {}; color: white; padding: 4px 8px; border-radius: 3px; font-weight: 500;">Valid</span>',
#                 MATERIAL_COLORS['success']
#             )
#         return format_html(
#             '<span style="background-color: {}; color: white; padding: 4px 8px; border-radius: 3px; font-weight: 500;">Expired</span>',
#             MATERIAL_COLORS['error']
#         )
#     is_valid_badge.short_description = 'Status'
    
#     def created_at_short(self, obj):
#         return obj.created_at.strftime('%d %b %Y %H:%M')
#     created_at_short.short_description = 'Created'


# @admin.register(UserInterest)
# class UserInterestAdmin(admin.ModelAdmin):
#     list_display = ('user_display', 'topic_name_display')
#     search_fields = ('user__username', 'topic__title')
#     ordering = ('-id',)
    
#     fieldsets = (
#         ('Interest Information', {
#             'fields': ('user', 'topic')
#         }),
#     )
    
#     def user_display(self, obj):
#         return format_html(
#             '<span style="color: {}; font-weight: 500;">{}</span>',
#             MATERIAL_COLORS['primary'], obj.user.username
#         )
#     user_display.short_description = 'User'
    
#     def topic_name_display(self, obj):
#         return format_html(
#             '<span style="background-color: {}; color: white; padding: 4px 8px; border-radius: 3px;">{}</span>',
#             MATERIAL_COLORS['accent'], obj.topic.title
#         )
#     topic_name_display.short_description = 'Topic'


# @admin.register(Settings)
# class SettingsAdmin(admin.ModelAdmin):
#     list_display = ('user_display', 'theme_badge', 'notifications_badge')
#     search_fields = ('user__username', 'user__email')
#     readonly_fields = ('user',)
#     ordering = ('user',)
    
#     fieldsets = (
#         ('User Settings', {
#             'fields': ('user', 'theme', 'notification_on')
#         }),
#     )
    
#     def user_display(self, obj):
#         return format_html(
#             '<span style="color: {}; font-weight: 500;">{}</span>',
#             MATERIAL_COLORS['primary'], obj.user.username
#         )
#     user_display.short_description = 'User'
    
#     def theme_badge(self, obj):
#         is_dark = obj.theme == 'dark'
#         bg_color = '#1a1a1a' if is_dark else '#FFFFFF'
#         text_color = '#FFF' if is_dark else '#000'
#         return format_html(
#             '<span style="background-color: {}; color: {}; border: 2px solid {}; padding: 6px 12px; border-radius: 4px; font-weight: 500;">{}</span>',
#             bg_color, text_color, MATERIAL_COLORS['primary'], obj.theme.upper()
#         )
#     theme_badge.short_description = 'Theme'
    
#     def notifications_badge(self, obj):
#         if obj.notification_on:
#             return format_html(
#                 '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500;">Enabled</span>',
#                 MATERIAL_COLORS['success']
#             )
#         return format_html(
#             '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 500;">Disabled</span>',
#             MATERIAL_COLORS['error']
#         )
#     notifications_badge.short_description = 'Notifications'
