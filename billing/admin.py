from django.contrib import admin
from .models import Description, PollBoost
# Inline for Description
class DescriptionInline(admin.TabularInline):
    model = Description
    extra = 1
    fields = ('text',)
    readonly_fields = ()
    show_change_link = True
from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.urls import reverse
from django.db.models import Count, Q
from .models import SubscriptionPlan, Subscription, SubscriptionHistory, Description


import csv
from django.http import HttpResponse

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


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    inlines = [DescriptionInline]
    list_display = ('plan_name_with_edit', 'monthly_price_badge', 'yearly_price_badge', 'savings_calculator', 'subscriber_stats', 'edit_button', 'created_at_short')
    list_filter = ('created_at',)
    search_fields = ('name',)
    readonly_fields = ('created_at', 'updated_at', 'total_subscribers', 'active_subscribers', 'trial_subscribers', 'expired_subscribers', 'cancelled_subscribers', 'monthly_recurring_revenue', 'annual_recurring_revenue', 'subscriber_breakdown')
    ordering = ('name',)
    actions = ['export_as_csv', 'view_all_subscribers']
    
    fieldsets = (
        ('📋 Plan Information', {
            'fields': ('name',)
        }),
        ('💰 Pricing Strategy', {
            'fields': ('price', 'monthly_price', 'yearly_price', 'monthly_recurring_revenue', 'annual_recurring_revenue'),
            'description': 'Set monthly and/or yearly prices. Annual plans offer up to 20% discount.',
            'classes': ('wide',)
        }),
        ('🏪 Store Product IDs', {
            'fields': ('apple_product_id', 'google_product_id'),
            'classes': ('collapse',)
        }),
        ('📊 Subscriber Analytics', {
            'fields': ('total_subscribers', 'active_subscribers', 'trial_subscribers', 'expired_subscribers', 'cancelled_subscribers', 'subscriber_breakdown'),
            'classes': ('collapse',)
        }),
        ('⏰ Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    class Media:
        css = {
            'all': ('admin/css/plan_admin.css',)
        }
        js = ('admin/js/plan_admin.js',)
    
    def plan_name_with_edit(self, obj):
        """Clickable plan name that links to edit page"""
        url = reverse('admin:billing_subscriptionplan_change', args=[obj.id])
        return format_html(
            '<a href="{}" style="color: {}; text-decoration: none; font-weight: 600; font-size: 15px;">{}</a>',
            url, MATERIAL_COLORS['primary'], obj.name
        )
    plan_name_with_edit.short_description = 'Plan Name'
    
    def edit_button(self, obj):
        """Edit button with Material Design styling"""
        url = reverse('admin:billing_subscriptionplan_change', args=[obj.id])
        return format_html(
            '<a href="{}" class="button plan-edit-btn" '
            'style="background-color: {}; color: white; padding: 8px 16px; border-radius: 4px; '
            'text-decoration: none; font-weight: 600; display: inline-block; '
            'transition: all 0.3s ease; cursor: pointer;"'
            'onmouseover="this.style.backgroundColor=\'{}\'; this.style.boxShadow=\'0 4px 8px rgba(0,0,0,0.2)\';" '
            'onmouseout="this.style.backgroundColor=\'{}\'; this.style.boxShadow=\'none\';">'
            '✏️ Edit</a>',
            url, MATERIAL_COLORS['primary'], MATERIAL_COLORS['primary_dark'], MATERIAL_COLORS['primary']
        )
    edit_button.short_description = 'Action'
    
    def monthly_price_badge(self, obj):
        """Monthly price with currency formatting and badge styling"""
        if obj.monthly_price:
            return format_html(
                '<span class="price-badge monthly-badge" '
                'style="background-color: {}; color: white; padding: 6px 12px; '
                'border-radius: 4px; font-weight: 600; display: inline-block;">'
                '${}/month</span>',
                MATERIAL_COLORS['success'], f'{obj.monthly_price:.2f}'
            )
        return format_html(
            '<span style="color: {}; font-style: italic;">—</span>',
            MATERIAL_COLORS['secondary']
        )
    monthly_price_badge.short_description = 'Monthly Price'
    
    def yearly_price_badge(self, obj):
        """Yearly price with currency formatting and badge styling"""
        if obj.yearly_price:
            return format_html(
                '<span class="price-badge yearly-badge" '
                'style="background-color: {}; color: white; padding: 6px 12px; '
                'border-radius: 4px; font-weight: 600; display: inline-block;">'
                '${}/year</span>',
                MATERIAL_COLORS['info'], f'{obj.yearly_price:.2f}'
            )
        return format_html(
            '<span style="color: {}; font-style: italic;">—</span>',
            MATERIAL_COLORS['secondary']
        )
    yearly_price_badge.short_description = 'Yearly Price'
    
    def savings_calculator(self, obj):
        """Calculate and display savings when choosing yearly over monthly"""
        if obj.monthly_price and obj.yearly_price:
            monthly_total = obj.monthly_price * 12
            savings = monthly_total - obj.yearly_price
            savings_percent = (savings / monthly_total * 100) if monthly_total > 0 else 0
            return format_html(
                '<span class="savings-badge" '
                'style="background-color: {}; color: white; padding: 6px 12px; '
                'border-radius: 4px; font-weight: 600; display: inline-block;">'
                'Save ${} ({}%)</span>',
                MATERIAL_COLORS['accent'], f'{savings:.2f}', f'{savings_percent:.0f}'
            )
        return format_html(
            '<span style="color: {};">No comparison</span>',
            MATERIAL_COLORS['secondary']
        )
    savings_calculator.short_description = 'Annual Savings'
    
    def subscriber_stats(self, obj):
        """Display key subscriber statistics in compact format"""
        total = Subscription.objects.filter(plan=obj).count()
        active = Subscription.objects.filter(plan=obj, is_active=True).count()
        
        if total == 0:
            return format_html(
                '<span style="color: {}; font-style: italic;">No subscribers</span>',
                MATERIAL_COLORS['secondary']
            )
        
        active_percent = (active / total * 100) if total > 0 else 0
        return format_html(
            '<span class="stats-badge" '
            'style="background-color: {}; color: white; padding: 6px 12px; '
            'border-radius: 4px; font-weight: 600; display: inline-block;">'
            '{} total ({} active, {}%)</span>',
            MATERIAL_COLORS['warning'], total, active, f'{active_percent:.0f}'
        )
    subscriber_stats.short_description = 'Subscribers'
    
    def created_at_short(self, obj):
        """Formatted creation date"""
        return format_html(
            '<span style="color: {};">{}</span>',
            MATERIAL_COLORS['secondary'], obj.created_at.strftime('%d %b %Y')
        )
    created_at_short.short_description = 'Created Date'
    
    def total_subscribers(self, obj):
        """Total number of subscribers for this plan"""
        return Subscription.objects.filter(plan=obj).count()
    total_subscribers.short_description = 'Total Subscribers'
    
    def active_subscribers(self, obj):
        """Count of active subscriptions (is_active=True)"""
        return Subscription.objects.filter(plan=obj, is_active=True).count()
    active_subscribers.short_description = 'Active Subscriptions'
    
    def trial_subscribers(self, obj):
        """Count of trial subscriptions"""
        return Subscription.objects.filter(plan=obj, status='trial').count()
    trial_subscribers.short_description = 'Trial Subscriptions'
    
    def expired_subscribers(self, obj):
        """Count of expired subscriptions"""
        return Subscription.objects.filter(plan=obj, status='expired').count()
    expired_subscribers.short_description = 'Expired Subscriptions'
    
    def cancelled_subscribers(self, obj):
        """Count of cancelled subscriptions"""
        return Subscription.objects.filter(plan=obj, status='cancelled').count()
    cancelled_subscribers.short_description = 'Cancelled Subscriptions'
    
    def monthly_recurring_revenue(self, obj):
        """Calculate MRR for this plan"""
        active_monthly = Subscription.objects.filter(
            plan=obj, is_active=True, provider='stripe'
        ).count()
        mrr = active_monthly * (obj.monthly_price or 0)
        return format_html(
            '<span style="color: {}; font-weight: 600;">${}</span>',
            MATERIAL_COLORS['success'], f'{mrr:.2f}'
        )
    monthly_recurring_revenue.short_description = 'Monthly Recurring Revenue'
    
    def annual_recurring_revenue(self, obj):
        """Calculate ARR for this plan"""
        active_yearly = Subscription.objects.filter(
            plan=obj, is_active=True, provider='stripe'
        ).count()
        arr = active_yearly * (obj.yearly_price or 0)
        return format_html(
            '<span style="color: {}; font-weight: 600;">${}</span>',
            MATERIAL_COLORS['info'], f'{arr:.2f}'
        )
    annual_recurring_revenue.short_description = 'Annual Recurring Revenue'
    
    def subscriber_breakdown(self, obj):
        """Detailed breakdown of subscriber statuses"""
        total = Subscription.objects.filter(plan=obj).count()
        active = Subscription.objects.filter(plan=obj, is_active=True).count()
        inactive = total - active
        
        breakdown = f"Total: {total} | Active: {active} | Inactive: {inactive}"
        
        trial = self.trial_subscribers(obj)
        expired = self.expired_subscribers(obj)
        cancelled = self.cancelled_subscribers(obj)
        
        detailed_breakdown = f"{breakdown}\nTrial: {trial} | Expired: {expired} | Cancelled: {cancelled}"
        
        return format_html(
            '<div style="font-size: 12px; color: {}; white-space: pre-wrap; line-height: 1.6;">{}</div>',
            MATERIAL_COLORS['secondary'], detailed_breakdown
        )
    subscriber_breakdown.short_description = 'Detailed Breakdown'
    
    def export_as_csv(self, request, queryset):
        """Export selected plans and their subscriber data to CSV"""
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="subscription_plans.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Plan Name',
            'Monthly Price',
            'Yearly Price',
            'Total Subscribers',
            'Active Subscribers',
            'Trial Subscribers',
            'Expired Subscribers',
            'Cancelled Subscribers',
            'Monthly Recurring Revenue',
            'Annual Recurring Revenue',
            'Created Date'
        ])
        
        for plan in queryset:
            writer.writerow([
                plan.name,
                f'{plan.monthly_price:.2f}' if plan.monthly_price else '',
                f'{plan.yearly_price:.2f}' if plan.yearly_price else '',
                self.total_subscribers(plan),
                self.active_subscribers(plan),
                self.trial_subscribers(plan),
                self.expired_subscribers(plan),
                self.cancelled_subscribers(plan),
                f'{float(self.monthly_recurring_revenue(plan).rsplit("$", 1)[1].rsplit("<", 1)[0]):.2f}',
                f'{float(self.annual_recurring_revenue(plan).rsplit("$", 1)[1].rsplit("<", 1)[0]):.2f}',
                plan.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
    export_as_csv.short_description = 'Export selected plans to CSV'
    
    def view_all_subscribers(self, request, queryset):
        """Redirect to subscription list filtered by selected plans"""
        plan_ids = ','.join(str(plan.id) for plan in queryset)
        from django.shortcuts import redirect
        return redirect(f'/admin/billing/subscription/?plan__id__in={plan_ids}')
    view_all_subscribers.short_description = 'View subscribers for selected plans'


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user_email_badge', 'plan_name_badge', 'status_badge', 'provider_badge', 'price_display', 'expiry_status', 'progress_bar')
    list_filter = ('status', 'provider', 'is_active', 'created_at')
    search_fields = ('user__email', 'user__username', 'stripe_subscription_id')
    readonly_fields = ('created_at', 'updated_at', 'stripe_subscription_id', 'days_remaining')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('User & Plan', {
            'fields': ('user', 'plan', 'status')
        }),
        ('Pricing & Duration', {
            'fields': ('price', 'duration_days', 'days_remaining')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date')
        }),
        ('Provider & Settings', {
            'fields': ('provider', 'environment', 'auto_renew', 'is_active')
        }),
        ('Stripe Details', {
            'fields': ('stripe_subscription_id', 'payment_intent_id'),
            'classes': ('collapse',)
        }),
        ('Apple IAP', {
            'fields': ('apple_original_transaction_id', 'apple_receipt'),
            'classes': ('collapse',)
        }),
        ('Google IAP', {
            'fields': ('google_purchase_token', 'google_order_id'),
            'classes': ('collapse',)
        }),
        ('Other', {
            'fields': ('invoice', 'reminder_sent', 'last_event_id'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email_badge(self, obj):
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/" style="color: white; text-decoration: none; background-color: {}; padding: 6px 12px; border-radius: 4px; font-weight: 600; display: inline-block;">{}</a>',
            obj.user.id, MATERIAL_COLORS['primary'], obj.user.email or obj.user.username
        )
    user_email_badge.short_description = 'User'
    
    def plan_name_badge(self, obj):
        if obj.plan:
            return format_html(
                '<span style="color: {}; font-weight: 600;">Plan {}</span>',
                MATERIAL_COLORS['primary'], obj.plan.name
            )
        return format_html('<span style="color: {};">—</span>', MATERIAL_COLORS['secondary'])
    plan_name_badge.short_description = 'Plan'
    
    def status_badge(self, obj):
        colors = {
            'free': MATERIAL_COLORS['secondary'],
            'premium': '#FFD700',
            'trial': MATERIAL_COLORS['info'],
            'expired': MATERIAL_COLORS['error'],
            'canceled': MATERIAL_COLORS['error'],
            'refunded': MATERIAL_COLORS['warning']
        }
        color = colors.get(obj.status, MATERIAL_COLORS['secondary'])
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">{}</span>',
            color, obj.status.upper()
        )
    status_badge.short_description = 'Status'
    
    def provider_badge(self, obj):
        colors = {'stripe': '#625B56', 'apple': '#555', 'google': '#4285F4'}
        color = colors.get(obj.provider, MATERIAL_COLORS['secondary'])
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">{}</span>',
            color, obj.provider.upper()
        )
    provider_badge.short_description = 'Provider'
    
    def price_display(self, obj):
        return format_html(
            '<strong style="color: {}; font-size: 15px;">${}</strong>',
            MATERIAL_COLORS['success'], f'{obj.price:.2f}'
        )
    price_display.short_description = 'Price'
    
    def expiry_status(self, obj):
        if obj.end_date:
            days_left = (obj.end_date - timezone.now()).days
            if days_left < 0:
                return format_html(
                    '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">Expired</span>',
                    MATERIAL_COLORS['error']
                )
            elif days_left < 7:
                return format_html(
                    '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">{}d left</span>',
                    MATERIAL_COLORS['warning'], days_left
                )
            else:
                return format_html(
                    '<span style="color: {}; font-weight: 600;">{}</span>',
                    MATERIAL_COLORS['success'], obj.end_date.strftime('%d %b %Y')
                )
        return format_html('<span style="color: {};">—</span>', MATERIAL_COLORS['secondary'])
    expiry_status.short_description = 'Expires'
    
    def progress_bar(self, obj):
        if obj.end_date:
            days_left = (obj.end_date - timezone.now()).days
            progress = max(0, min(100, int((days_left / max(obj.duration_days, 1)) * 100)))
            color = MATERIAL_COLORS['success'] if progress > 50 else MATERIAL_COLORS['warning'] if progress > 25 else MATERIAL_COLORS['error']
            return format_html(
                '<div style="width: 150px; height: 24px; background-color: #e0e0e0; border-radius: 4px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">'
                '<div style="width: {}%; height: 100%; background: linear-gradient(90deg, {} 0%, {} 100%); text-align: center; color: white; font-size: 11px; line-height: 24px; font-weight: 600;">'
                '{}%</div></div>',
                progress, color, MATERIAL_COLORS['primary'], progress
            )
        return format_html('<span style="color: {};">—</span>', MATERIAL_COLORS['secondary'])
    progress_bar.short_description = 'Progress'
    
    def days_remaining(self, obj):
        if obj.end_date:
            days = (obj.end_date - timezone.now()).days
            return format_html(
                '<span style="color: {}; font-weight: 600;">{} days</span>',
                MATERIAL_COLORS['info'] if days > 0 else MATERIAL_COLORS['error'], days
            )
        return format_html('<span style="color: {};">—</span>', MATERIAL_COLORS['secondary'])
    days_remaining.short_description = 'Days'


@admin.register(SubscriptionHistory)
class SubscriptionHistoryAdmin(admin.ModelAdmin):
    list_display = ('user_email_badge', 'plan_name_badge', 'status_badge', 'price_display', 'period_badge', 'start_date_short', 'duration_display')
    list_filter = ('status', 'created_at', 'plan')
    search_fields = ('user__email', 'user__username', 'plan__name')
    readonly_fields = ('created_at', 'start_date')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('User & Plan', {
            'fields': ('user', 'plan', 'status')
        }),
        ('Pricing & Duration', {
            'fields': ('price', 'duration_days')
        }),
        ('Dates', {
            'fields': ('end_date',)  # Remove 'start_date' from editable fields
        }),
        ('Payment Details', {
            'fields': ('stripe_subscription_id', 'payment_intent_id', 'is_active', 'auto_renew'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'start_date'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email_badge(self, obj):
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/" style="color: white; text-decoration: none; background-color: {}; padding: 6px 12px; border-radius: 4px; font-weight: 600; display: inline-block;">{}</a>',
            obj.user.id, MATERIAL_COLORS['primary'], obj.user.email or obj.user.username
        )
    user_email_badge.short_description = 'User'
    
    def plan_name_badge(self, obj):
        if obj.plan:
            return format_html(
                '<span style="color: {}; font-weight: 600;">Plan {}</span>',
                MATERIAL_COLORS['primary'], obj.plan.name
            )
        return format_html('<span style="color: {};">—</span>', MATERIAL_COLORS['secondary'])
    plan_name_badge.short_description = 'Plan'
    
    def status_badge(self, obj):
        colors = {'free': MATERIAL_COLORS['secondary'], 'premium': '#FFD700'}
        color = colors.get(obj.status, MATERIAL_COLORS['secondary'])
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">{}</span>',
            color, obj.status.upper()
        )
    status_badge.short_description = 'Status'
    
    def price_display(self, obj):
        return format_html(
            '<strong style="color: {}; font-size: 15px;">${}</strong>',
            MATERIAL_COLORS['success'], f'{obj.price:.2f}'
        )
    price_display.short_description = 'Price'
    
    def period_badge(self, obj):
        if obj.duration_days >= 365:
            return format_html(
                '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">Yearly</span>',
                MATERIAL_COLORS['info']
            )
        else:
            return format_html(
                '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">Monthly</span>',
                MATERIAL_COLORS['success']
            )
    period_badge.short_description = 'Period'
    
    def start_date_short(self, obj):
        return obj.start_date.strftime('%d %b %Y')
    start_date_short.short_description = 'Started'
    
    def duration_display(self, obj):
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 12px; border-radius: 4px; font-weight: 600;">{} days</span>',
            MATERIAL_COLORS['warning'], obj.duration_days
        )
    duration_display.short_description = 'Duration'



admin.site.register(PollBoost)