from django.contrib import admin
from django.utils.html import format_html
from django.contrib import messages
from django.urls import path
from django.http import HttpResponseRedirect
from django.urls import reverse
from .models import Ads



@admin.register(Ads)
class AdsAdmin(admin.ModelAdmin):
    change_list_template = 'admin/ads/ads/change_list.html'

    list_display = (
        'title',
        'company_logo_preview',
        'file',
        'response_count',
        'toggle_active_button',
    )
    list_display_links = ('title',)
    list_filter = ('ads_type', 'is_active')
    search_fields = ('title', 'company_name', 'company_email')
    list_per_page = 20
    ordering = ('-created_at',)

    readonly_fields = ('created_at', 'file_preview', 'company_logo_preview')

    fieldsets = (
        ('Ad Content', {
            'fields': ('title', 'description', 'file', 'file_preview', 'link_url'),
            'description': 'Main creative content for the advertisement.',
        }),
        ('Company Info', {
            'fields': ('company_name', 'company_website', 'company_email', 'company_logo', 'company_logo_preview'),
        }),
        ('Settings', {
            'fields': ('ads_type', 'is_active'),
        }),
        ('Schedule', {
            'fields': ('start_date', 'end_date'),
            'description': 'Leave blank to run the ad indefinitely.',
            'classes': ('collapse',),
        }),
        ('Meta', {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )

    class Media:
        css = {
            'all': ('admin/css/ads_admin.css',)
        }
        js = ('admin/js/ads_admin.js',)

    @admin.display(description='File Preview')
    def file_preview(self, obj):
        if obj.file:
            url = obj.file.url
            name = obj.file.name.lower()
            if any(name.endswith(ext) for ext in ('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                return format_html(
                    '<img src="{}" style="max-height:200px;max-width:400px;'
                    'border-radius:8px;border:1px solid #ddd;margin-top:6px;" />',
                    url
                )
            if any(name.endswith(ext) for ext in ('.mp4', '.webm', '.ogg')):
                return format_html(
                    '<video src="{}" controls style="max-width:400px;max-height:200px;'
                    'border-radius:8px;margin-top:6px;"></video>',
                    url
                )
            return format_html('<a href="{}" target="_blank">📎 View uploaded file</a>', url)
        return 'No file uploaded yet.'

    @admin.display(description='Company Logo')
    def company_logo_preview(self, obj):
        if obj.company_logo:
            return format_html(
                '<img src="{}" style="height:38px;width:38px;object-fit:contain;border-radius:6px;border:1px solid #ddd;" />',
                obj.company_logo.url
            )
        return '-'

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                'toggle-active/<int:ad_id>/',
                self.admin_site.admin_view(self.toggle_active_view),
                name='ads-toggle-active',
            ),
        ]
        return custom + urls

    def toggle_active_view(self, request, ad_id):
        try:
            ad = Ads.objects.get(pk=ad_id)
            ad.is_active = not ad.is_active
            ad.save(update_fields=['is_active'])
            state = 'activated' if ad.is_active else 'deactivated'
            self.message_user(request, f'Ad "{ad.title}" has been {state}.', messages.SUCCESS)
        except Ads.DoesNotExist:
            self.message_user(request, 'Ad not found.', messages.ERROR)
        return HttpResponseRedirect(reverse('admin:ads_ads_changelist'))

    @admin.display(description='Action')
    def toggle_active_button(self, obj):
        url = reverse('admin:ads-toggle-active', args=[obj.pk])
        if obj.is_active:
            return format_html(
                '<a href="{}" style="background:#f44336;color:#fff;padding:4px 12px;'
                'border-radius:6px;font-size:12px;text-decoration:none;">⏸ Deactivate</a>',
                url
            )
        return format_html(
            '<a href="{}" style="background:#4CAF50;color:#fff;padding:4px 12px;'
            'border-radius:6px;font-size:12px;text-decoration:none;">✅ Activate</a>',
            url
        )
