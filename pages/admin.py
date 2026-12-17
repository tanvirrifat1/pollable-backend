from django.contrib.admin import ModelAdmin, register
from django.utils.html import format_html
from django.urls import reverse
from django.utils.timesince import timesince
from django.utils.text import slugify
from datetime import datetime
from .models import AboutUs, TermsAndConditions, PrivacyPolicy
import re

# Material Design 3 Color Palette
MATERIAL_COLORS = {
    'primary': '#1976D2',
    'primary_light': '#42A5F5',
    'primary_dark': '#1565C0',
    'success': '#4CAF50',
    'error': '#F44336',
    'warning': '#FF9800',
    'info': '#2196F3',
    'secondary': '#757575',
}


class ContentAdminBase(ModelAdmin):
    """Base admin class for content models with rich text editor - Material Design 3 Enhanced."""
    
    list_display = (
        'page_title_with_link',
        'content_preview',
        'word_count_badge',
        'last_updated_short',
        'edit_button',
    )
    list_filter = ('created_at', 'updated_at')
    readonly_fields = (
        'created_at',
        'updated_at',
        'content_statistics',
        'word_count_display',
        'character_count_display',
    )
    ordering = ('-updated_at',)
    actions = ['export_to_markdown', 'export_to_html']
    
    class Media:
        css = {'all': ('admin/css/pages_admin.css',)}
        js = ('admin/js/pages_admin.js',)
    
    def page_title_with_link(self, obj):
        """Display page title as clickable link with edit page reference"""
        from django.urls import reverse
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(obj)
        url = reverse('admin:{}_{}_change'.format(
            content_type.app_label,
            content_type.model
        ), args=[obj.id])
        
        return format_html(
            '<a href="{}" style="color: {}; text-decoration: none; font-weight: 600; font-size: 14px;" title="Click to edit">{}</a>',
            url, MATERIAL_COLORS['primary'], obj.title
        )
    page_title_with_link.short_description = '📄 Page Title'
    
    def content_preview(self, obj):
        """Preview of content with ellipsis"""
        # Remove HTML tags from preview
        text = re.sub(r'<[^>]+>', '', obj.content)
        preview = text[:80] + ('...' if len(text) > 80 else '')
        
        return format_html(
            '<span style="color: {}; font-size: 13px; line-height: 1.4;">{}</span>',
            MATERIAL_COLORS['secondary'], preview
        )
    content_preview.short_description = '📝 Content Preview'
    
    def word_count_badge(self, obj):
        """Display word count in a styled badge"""
        text = re.sub(r'<[^>]+>', '', obj.content)
        word_count = len(text.split())
        
        # Color based on word count
        if word_count > 1000:
            color = MATERIAL_COLORS['success']
        elif word_count > 500:
            color = MATERIAL_COLORS['info']
        else:
            color = MATERIAL_COLORS['warning']
        
        return format_html(
            '<span style="background: {}; color: white; padding: 4px 8px; border-radius: 4px; font-weight: 600; font-size: 12px;">{} words</span>',
            color, word_count
        )
    word_count_badge.short_description = '📊 Word Count'
    
    def last_updated_short(self, obj):
        """Display last updated time in humanized format"""
        time_diff = timesince(obj.updated_at)
        return format_html(
            '<span style="color: {}; font-size: 12px;">{} ago</span>',
            MATERIAL_COLORS['secondary'], time_diff
        )
    last_updated_short.short_description = '⏰ Last Updated'
    
    def edit_button(self, obj):
        """Display edit button in list view"""
        from django.urls import reverse
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(obj)
        url = reverse('admin:{}_{}_change'.format(
            content_type.app_label,
            content_type.model
        ), args=[obj.id])
        
        return format_html(
            '<a href="{}" style="background: linear-gradient(135deg, {} 0%, {} 100%); '
            'color: white; padding: 6px 12px; border-radius: 4px; text-decoration: none; '
            'font-weight: 600; font-size: 11px; display: inline-block; transition: all 0.3s;">Edit</a>',
            url, MATERIAL_COLORS['primary'], MATERIAL_COLORS['primary_light']
        )
    edit_button.short_description = '✏️ Action'
    
    def content_statistics(self, obj):
        """Display detailed content statistics"""
        text = re.sub(r'<[^>]+>', '', obj.content)
        word_count = len(text.split())
        char_count = len(text)
        paragraph_count = len([p for p in text.split('\n\n') if p.strip()])
        
        return format_html(
            '<div style="background: #F5F5F5; padding: 12px; border-radius: 6px; '
            'border-left: 4px solid {}; font-family: monospace; font-size: 13px;">'
            '<strong style="color: {};">📊 Content Statistics</strong><br>'
            '• Words: <strong>{}</strong><br>'
            '• Characters: <strong>{}</strong><br>'
            '• Paragraphs: <strong>{}</strong><br>'
            '• Avg Words/Paragraph: <strong>{:.1f}</strong>'
            '</div>',
            MATERIAL_COLORS['primary'],
            MATERIAL_COLORS['primary_dark'],
            word_count, char_count, paragraph_count,
            word_count / max(paragraph_count, 1)
        )
    content_statistics.short_description = '📈 Content Statistics'
    
    def word_count_display(self, obj):
        """Display word count (read-only field)"""
        text = re.sub(r'<[^>]+>', '', obj.content)
        word_count = len(text.split())
        return f"{word_count} words"
    word_count_display.short_description = '📊 Word Count'
    
    def character_count_display(self, obj):
        """Display character count (read-only field)"""
        text = re.sub(r'<[^>]+>', '', obj.content)
        char_count = len(text)
        return f"{char_count} characters"
    character_count_display.short_description = '🔤 Character Count'
    
    def export_to_markdown(self, request, queryset):
        """Export content to Markdown format"""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/markdown')
        response['Content-Disposition'] = 'attachment; filename="pages_export.md"'
        
        writer = response.write
        for obj in queryset:
            text = re.sub(r'<[^>]+>', '', obj.content)
            writer(f"# {obj.title}\n\n{text}\n\n---\n\n")
        
        return response
    export_to_markdown.short_description = '📥 Export to Markdown'
    
    def export_to_html(self, request, queryset):
        """Export content to HTML format"""
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/html')
        response['Content-Disposition'] = 'attachment; filename="pages_export.html"'
        
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>Pages Export</title>
            <style>
                body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }
                h1 { color: #1976D2; border-bottom: 2px solid #1976D2; padding-bottom: 10px; }
                .separator { border: 1px solid #E0E0E0; margin: 30px 0; }
            </style>
        </head>
        <body>
        """
        
        for obj in queryset:
            html_content += f"<h1>{obj.title}</h1>\n<div>{obj.content}</div>\n<div class='separator'></div>\n"
        
        html_content += "</body>\n</html>"
        response.write(html_content)
        
        return response
    export_to_html.short_description = '📤 Export to HTML'


@register(AboutUs)
class AboutUsAdmin(ContentAdminBase):
    """Admin class for About Us page with Material Design 3 styling"""
    
    readonly_fields = (
        'created_at',
        'updated_at',
        'content_statistics',
        'word_count_display',
        'character_count_display',
    )
    
    fieldsets = (
        ('📄 About Us Content', {
            'fields': ('title', 'content'),
            'description': format_html('<strong style="color: {};">ℹ️ Tip:</strong> Use the rich text editor below to format your content. You can use Bold, Italic, Underline, Links, Lists, and more!', MATERIAL_COLORS['primary']),
            'classes': ('wide',),
        }),
        ('📊 Content Metrics', {
            'fields': ('word_count_display', 'character_count_display', 'content_statistics'),
            'classes': ('collapse',),
        }),
        ('⏰ Page Timeline', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@register(TermsAndConditions)
class TermsAndConditionsAdmin(ContentAdminBase):
    """Admin class for Terms and Conditions page with Material Design 3 styling"""
    
    readonly_fields = (
        'created_at',
        'updated_at',
        'content_statistics',
        'word_count_display',
        'character_count_display',
    )
    
    fieldsets = (
        ('⚖️ Terms and Conditions Content', {
            'fields': ('title', 'content'),
            'description': format_html('<strong style="color: {};">ℹ️ Tip:</strong> Use the rich text editor to format your Terms and Conditions. Include all legal requirements and user agreements.', MATERIAL_COLORS['primary']),
            'classes': ('wide',),
        }),
        ('📊 Content Metrics', {
            'fields': ('word_count_display', 'character_count_display', 'content_statistics'),
            'classes': ('collapse',),
        }),
        ('⏰ Page Timeline', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@register(PrivacyPolicy)
class PrivacyPolicyAdmin(ContentAdminBase):
    """Admin class for Privacy Policy page with Material Design 3 styling"""
    
    readonly_fields = (
        'created_at',
        'updated_at',
        'content_statistics',
        'word_count_display',
        'character_count_display',
    )
    
    fieldsets = (
        ('🔒 Privacy Policy Content', {
            'fields': ('title', 'content'),
            'description': format_html('<strong style="color: {};">ℹ️ Tip:</strong> Use the rich text editor to maintain your Privacy Policy. Include data protection, user rights, and compliance information.', MATERIAL_COLORS['primary']),
            'classes': ('wide',),
        }),
        ('📊 Content Metrics', {
            'fields': ('word_count_display', 'character_count_display', 'content_statistics'),
            'classes': ('collapse',),
        }),
        ('⏰ Page Timeline', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
