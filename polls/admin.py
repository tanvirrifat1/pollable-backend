from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.utils.html import format_html
from django.utils import timezone
from django.shortcuts import redirect

from .models import Poll, PollInteraction, PollOption, PollTag, PollTagPeople, PollTopic, Topic


# ── Advanced Filters ────────────────────────────────────────────────────────

class HasImageFilter(admin.SimpleListFilter):
	title = 'Has Image'
	parameter_name = 'has_image'

	def lookups(self, request, model_admin):
		return [('yes', 'With Image'), ('no', 'No Image')]

	def queryset(self, request, queryset):
		if self.value() == 'yes':
			return queryset.exclude(image='').exclude(image__isnull=True)
		if self.value() == 'no':
			return queryset.filter(image='') | queryset.filter(image__isnull=True)


class PollOfDayFilter(admin.SimpleListFilter):
	title = 'Poll of the Day'
	parameter_name = 'pod'

	def lookups(self, request, model_admin):
		return [('yes', 'Poll of the Day'), ('no', 'Regular Polls')]

	def queryset(self, request, queryset):
		if self.value() == 'yes':
			return queryset.filter(poll_of_the_day=True)
		if self.value() == 'no':
			return queryset.filter(poll_of_the_day=False)


class ActivityFilter(admin.SimpleListFilter):
	title = 'Activity'
	parameter_name = 'activity'

	def lookups(self, request, model_admin):
		return [
			('has_votes', 'Has Votes'),
			('no_votes', 'No Votes'),
			('has_comments', 'Has Comments'),
		]

	def queryset(self, request, queryset):
		from django.db.models import Count, Q
		if self.value() == 'has_votes':
			return queryset.annotate(
				vote_cnt=Count('interactions', filter=Q(interactions__poll_option__isnull=False))
			).filter(vote_cnt__gt=0)
		if self.value() == 'no_votes':
			return queryset.annotate(
				vote_cnt=Count('interactions', filter=Q(interactions__poll_option__isnull=False))
			).filter(vote_cnt=0)
		if self.value() == 'has_comments':
			return queryset.annotate(
				cmt_cnt=Count('interactions', filter=Q(interactions__poll_option__isnull=True))
			).filter(cmt_cnt__gt=0)


class EndDateFilter(admin.SimpleListFilter):
	title = 'End Date'
	parameter_name = 'end_status'

	def lookups(self, request, model_admin):
		return [
			('active', 'Still Active'),
			('expired', 'Expired'),
			('no_end', 'No End Date'),
		]

	def queryset(self, request, queryset):
		today = timezone.now().date()
		if self.value() == 'active':
			return queryset.filter(end_date__gte=today)
		if self.value() == 'expired':
			return queryset.filter(end_date__lt=today)
		if self.value() == 'no_end':
			return queryset.filter(end_date__isnull=True)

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


class PollAdminForm(forms.ModelForm):
	topics = forms.ModelMultipleChoiceField(
		queryset=Topic.objects.all(),
		required=False,
		widget=admin.widgets.FilteredSelectMultiple("Topics", is_stacked=False),
	)
	tagged_people = forms.ModelMultipleChoiceField(
		queryset=get_user_model().objects.all(),
		required=False,
		widget=admin.widgets.FilteredSelectMultiple("Tagged People", is_stacked=False),
	)
	tags_input = forms.CharField(
		required=False,
		help_text="Comma-separated tags. Example: cricket, fun, live",
	)

	class Meta:
		model = Poll
		fields = "__all__"

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		if self.instance and self.instance.pk:
			self.fields["topics"].initial = Topic.objects.filter(poll_topics__poll=self.instance)
			self.fields["tagged_people"].initial = get_user_model().objects.filter(tagged_in_polls__poll=self.instance)
			self.fields["tags_input"].initial = ", ".join(self.instance.tags.values_list("title", flat=True))


class PollOptionInline(admin.TabularInline):
	model = PollOption
	extra = 2


class PollTopicInline(admin.TabularInline):
	model = PollTopic
	extra = 1
	raw_id_fields = ("topic",)


class PollTagInline(admin.TabularInline):
	model = PollTag
	extra = 1


class PollTagPeopleInline(admin.TabularInline):
	model = PollTagPeople
	extra = 0
	raw_id_fields = ("user",)


class PollAdmin(admin.ModelAdmin):
	form = PollAdminForm
	list_display = (
		'poll_title_with_edit',
		'user_badge',
		'poll_status_badges',
		'interaction_stats',
		'created_date_short',
		'row_actions',
	)
	list_filter = (
		"privacy",
		"is_draft",
		PollOfDayFilter,
		HasImageFilter,
		ActivityFilter,
		EndDateFilter,
		"allow_comment",
		"is_anonymous",
		"created_at",
	)
	search_fields = ("title", "user__username", "user__phone")
	readonly_fields = ("created_at", "updated_at", "end_date", "total_interactions", "total_responses", "engagement_metrics", "image_preview")
	inlines = (PollOptionInline,)
	ordering = ('-created_at',)
	actions = ['export_polls_csv', 'mark_as_draft', 'mark_as_published', 'set_as_poll_of_day']

	fieldsets = (
		('📋 Poll Information', {
			'fields': ('title', 'image', 'image_preview', 'user')
		}),
		('⚙️ Poll Settings', {
			'fields': ('duration', 'privacy', 'allow_comment', 'is_anonymous', 'is_draft', 'poll_of_the_day'),
			'description': 'Configure how the poll behaves and who can see/interact with it'
		}),
		('📊 Classification & Engagement', {
			'fields': ('topics', 'tags_input', 'tagged_people', 'total_interactions', 'total_responses', 'engagement_metrics'),
			'classes': ('collapse',)
		}),
		('⏰ Timestamps', {
			'fields': ('created_at', 'updated_at', 'end_date'),
			'classes': ('collapse',)
		}),
	)
	
	class Media:
		css = {'all': ('admin/css/poll_admin.css',)}
		js = ('admin/js/poll_admin.js',)

	def get_urls(self):
		from django.urls import path
		urls = super().get_urls()
		custom = [
			path(
				'<int:poll_id>/toggle-pod/',
				self.admin_site.admin_view(self.toggle_pod_view),
				name='polls_poll_toggle_pod',
			),
		]
		return custom + urls

	def toggle_pod_view(self, request, poll_id):
		poll = Poll.objects.get(pk=poll_id)
		if not poll.poll_of_the_day:
			# Unset any existing POD first
			Poll.objects.filter(poll_of_the_day=True).update(poll_of_the_day=False)
			poll.poll_of_the_day = True
			poll.save(update_fields=['poll_of_the_day'])
			self.message_user(request, f'"{poll.title}" set as Poll of the Day.')
		else:
			poll.poll_of_the_day = False
			poll.save(update_fields=['poll_of_the_day'])
			self.message_user(request, f'"{poll.title}" removed from Poll of the Day.')
		return redirect(request.META.get('HTTP_REFERER', '../..'))

	def pod_toggle_btn(self, obj):
		from django.urls import reverse
		url = reverse(f'{self.admin_site.name}:polls_poll_toggle_pod', args=[obj.id])
		if obj.poll_of_the_day:
			return format_html(
				'<a href="{}" onclick="return confirm(\'Remove from Poll of the Day?\')" '
				'style="background:#FF4081;color:white;padding:5px 12px;border-radius:4px;'
				'text-decoration:none;font-size:12px;font-weight:600;">POD</a>',
				url
			)
		return format_html(
			'<a href="{}" onclick="return confirm(\'Set as Poll of the Day?\')" '
			'style="background:#757575;color:white;padding:5px 12px;border-radius:4px;'
			'text-decoration:none;font-size:12px;font-weight:600;">Set POD</a>',
			url
		)
	pod_toggle_btn.short_description = 'POD'

	def row_actions(self, obj):
		from django.urls import reverse
		change_url = reverse(f'{self.admin_site.name}:polls_poll_change', args=[obj.id])
		pod_url = reverse(f'{self.admin_site.name}:polls_poll_toggle_pod', args=[obj.id])
		pod_label = 'Remove POD' if obj.poll_of_the_day else 'Set POD'
		pod_class = 'poll-action-btn poll-action-btn--pod-active' if obj.poll_of_the_day else 'poll-action-btn poll-action-btn--pod'
		confirm_text = 'Remove from Poll of the Day?' if obj.poll_of_the_day else 'Set as Poll of the Day?'
		return format_html(
			'<div class="poll-actions">'
			'<a href="{}" class="poll-action-btn poll-action-btn--edit">Edit</a>'
			'<a href="{}" class="{}" onclick="return confirm(\'{}\')">{}</a>'
			'</div>',
			change_url,
			pod_url,
			pod_class,
			confirm_text,
			pod_label,
		)
	row_actions.short_description = 'Actions'

	def image_thumbnail(self, obj):
		if obj.image:
			return format_html(
				'<img src="{}" style="height:40px;width:40px;object-fit:cover;'
				'border-radius:4px;border:1px solid #ddd;" />',
				obj.image.url
			)
		return format_html('<span style="color:#bbb;font-size:11px;">No image</span>')
	image_thumbnail.short_description = 'Image'

	def image_preview(self, obj):
		if obj.image:
			return format_html(
				'<img src="{}" style="max-height:300px;max-width:500px;object-fit:contain;'
				'border-radius:8px;border:1px solid #ddd;margin-top:8px;" />',
				obj.image.url
			)
		return format_html('<span style="color:#999;">No image uploaded</span>')
	image_preview.short_description = 'Image Preview'
	
	def poll_title_with_edit(self, obj):
		"""Clickable poll title that links to edit page"""
		from django.urls import reverse
		url = reverse(f'{self.admin_site.name}:polls_poll_change', args=[obj.id])
		privacy_label = obj.get_privacy_display() if hasattr(obj, 'get_privacy_display') else obj.privacy
		option_count = PollOption.objects.filter(poll=obj).count()
		thumb = ''
		if obj.image:
			thumb = format_html('<img src="{}" class="poll-title-thumb" alt="poll image" />', obj.image.url)
		return format_html(
			'<div class="poll-title-cell">'
			'{}'
			'<div class="poll-title-copy">'
			'<a href="{}" class="poll-title-link">{}</a>'
			'<div class="poll-title-meta">{} · {} option{}</div>'
			'</div>'
			'</div>',
			thumb,
			url,
			obj.title[:60] + ('...' if len(obj.title) > 60 else ''),
			privacy_label,
			option_count,
			's' if option_count != 1 else ''
		)
	poll_title_with_edit.short_description = 'Poll'
	
	def user_badge(self, obj):
		"""Display poll creator with badge styling"""
		username = obj.user.username if obj.user else 'Unknown'
		return format_html(
			'<span class="user-badge" '
			'style="background-color: {}; color: white; padding: 6px 12px; '
			'border-radius: 4px; font-weight: 600; display: inline-block;">'
			'{}</span>',
			MATERIAL_COLORS['primary'], username
		)
	user_badge.short_description = 'Creator'
	
	def privacy_badge(self, obj):
		"""Display privacy setting with color coding"""
		privacy_colors = {
			'public': MATERIAL_COLORS['success'],
			'private': MATERIAL_COLORS['error'],
			'friends': MATERIAL_COLORS['warning'],
		}
		color = privacy_colors.get(obj.privacy, MATERIAL_COLORS['secondary'])
		privacy_label = obj.get_privacy_display() if hasattr(obj, 'get_privacy_display') else obj.privacy
		
		return format_html(
			'<span style="background-color: {}; color: white; padding: 6px 12px; '
			'border-radius: 4px; font-weight: 600; display: inline-block;">'
			'{}</span>',
			color, privacy_label
		)
	privacy_badge.short_description = 'Privacy'
	
	def poll_status_badges(self, obj):
		"""Display multiple poll status indicators"""
		badges = []
		privacy_colors = {
			'everyone': MATERIAL_COLORS['success'],
			'only_following': MATERIAL_COLORS['info'],
			'link_only': MATERIAL_COLORS['warning'],
			'only_me': MATERIAL_COLORS['secondary'],
		}
		badges.append(format_html(
			'<span style="background-color: {}; color: white; padding: 4px 10px; '
			'border-radius: 4px; font-weight: 600; font-size: 12px; display: inline-block; margin-right: 4px;">'
			'{}</span>',
			privacy_colors.get(obj.privacy, MATERIAL_COLORS['secondary']),
			obj.get_privacy_display() if hasattr(obj, 'get_privacy_display') else obj.privacy
		))
		
		# Draft status
		if obj.is_draft:
			badges.append(format_html(
				'<span style="background-color: {}; color: white; padding: 4px 10px; '
				'border-radius: 4px; font-weight: 600; font-size: 12px; display: inline-block; margin-right: 4px;">'
				'📝 Draft</span>',
				MATERIAL_COLORS['secondary']
			))
		else:
			badges.append(format_html(
				'<span style="background-color: {}; color: white; padding: 4px 10px; '
				'border-radius: 4px; font-weight: 600; font-size: 12px; display: inline-block; margin-right: 4px;">'
				'✓ Published</span>',
				MATERIAL_COLORS['success']
			))
		
		# Poll of the day
		if obj.poll_of_the_day:
			badges.append(format_html(
				'<span style="background-color: {}; color: white; padding: 4px 10px; '
				'border-radius: 4px; font-weight: 600; font-size: 12px; display: inline-block; margin-right: 4px;">'
				'POD</span>',
				MATERIAL_COLORS['accent']
			))
		
		# Comments enabled
		if obj.allow_comment:
			badges.append(format_html(
				'<span style="background-color: {}; color: white; padding: 4px 10px; '
				'border-radius: 4px; font-weight: 600; font-size: 12px; display: inline-block; margin-right: 4px;">'
				'💬 Comments</span>',
				MATERIAL_COLORS['info']
			))
		
		# Anonymous
		if obj.is_anonymous:
			badges.append(format_html(
				'<span style="background-color: {}; color: white; padding: 4px 10px; '
				'border-radius: 4px; font-weight: 600; font-size: 12px; display: inline-block;">'
				'🔒 Anonymous</span>',
				MATERIAL_COLORS['warning']
			))
		
		return format_html(' '.join(str(b) for b in badges))
	poll_status_badges.short_description = 'Status Flags'
	
	def interaction_stats(self, obj):
		"""Display poll interaction statistics"""
		from .models import PollInteraction
		interaction_count = PollInteraction.objects.filter(poll=obj).count()
		
		if interaction_count == 0:
			return format_html(
				'<span style="color: {}; font-style: italic;">No interactions yet</span>',
				MATERIAL_COLORS['secondary']
			)
		
		return format_html(
			'<span class="interaction-badge" '
			'style="background-color: {}; color: white; padding: 6px 12px; '
			'border-radius: 4px; font-weight: 600; display: inline-block;">'
			'{} interaction{}</span>',
			MATERIAL_COLORS['info'], interaction_count, 's' if interaction_count != 1 else ''
		)
	interaction_stats.short_description = 'Interactions'
	
	def options_count(self, obj):
		"""Display number of poll options"""
		from .models import PollOption
		option_count = PollOption.objects.filter(poll=obj).count()
		
		return format_html(
			'<span style="background-color: {}; color: white; padding: 6px 12px; '
			'border-radius: 4px; font-weight: 600; display: inline-block;">'
			'{} option{}</span>',
			MATERIAL_COLORS['warning'], option_count, 's' if option_count != 1 else ''
		)
	options_count.short_description = 'Options'
	
	def edit_button(self, obj):
		"""Edit button with Material Design styling"""
		from django.urls import reverse
		url = reverse(f'{self.admin_site.name}:polls_poll_change', args=[obj.id])
		return format_html(
			'<a href="{}" class="button poll-edit-btn" '
			'style="background-color: {}; color: white; padding: 8px 16px; border-radius: 4px; '
			'text-decoration: none; font-weight: 600; display: inline-block; '
			'transition: all 0.3s ease; cursor: pointer; font-size: 13px;"'
			'onmouseover="this.style.backgroundColor=\'{}\'; this.style.boxShadow=\'0 4px 8px rgba(0,0,0,0.2)\';" '
			'onmouseout="this.style.backgroundColor=\'{}\'; this.style.boxShadow=\'none\';">'
			'✏️ Edit</a>',
			url, MATERIAL_COLORS['primary'], MATERIAL_COLORS['primary_dark'], MATERIAL_COLORS['primary']
		)
	edit_button.short_description = 'Action'
	
	def created_date_short(self, obj):
		"""Formatted creation date"""
		return format_html(
			'<span style="color: {};">{}</span>',
			MATERIAL_COLORS['secondary'], obj.created_at.strftime('%d %b %Y')
		)
	created_date_short.short_description = 'Created'
	
	def total_interactions(self, obj):
		"""Total interactions on this poll"""
		from .models import PollInteraction
		return PollInteraction.objects.filter(poll=obj).count()
	total_interactions.short_description = 'Total Interactions'
	
	def total_responses(self, obj):
		"""Total responses/votes on this poll"""
		from .models import PollInteraction
		return PollInteraction.objects.filter(poll=obj, poll_option__isnull=False).count()
	total_responses.short_description = 'Total Responses'
	
	def engagement_metrics(self, obj):
		"""Display engagement metrics"""
		from .models import PollInteraction
		total = PollInteraction.objects.filter(poll=obj).count()
		responses = PollInteraction.objects.filter(poll=obj, poll_option__isnull=False).count()
		comments = PollInteraction.objects.filter(poll=obj, poll_option__isnull=True).count()
		
		if total == 0:
			engagement_rate = 0
		else:
			engagement_rate = (responses / total * 100) if total > 0 else 0
		
		return format_html(
			'<div style="font-size: 12px; color: {}; white-space: pre-wrap; line-height: 1.6;">'
			'Total: {} | Responses: {} | Comments: {} | Engagement: {:.0f}%</div>',
			MATERIAL_COLORS['secondary'], total, responses, comments, engagement_rate
		)
	engagement_metrics.short_description = 'Engagement Metrics'
	
	def export_polls_csv(self, request, queryset):
		"""Export selected polls to CSV"""
		import csv
		from django.http import HttpResponse
		from .models import PollInteraction, PollOption
		
		response = HttpResponse(content_type='text/csv')
		response['Content-Disposition'] = 'attachment; filename="polls.csv"'
		
		writer = csv.writer(response)
		writer.writerow([
			'Poll ID', 'Title', 'Creator', 'Privacy', 'Status', 
			'Total Options', 'Total Interactions', 'Total Responses',
			'Allow Comments', 'Is Anonymous', 'Poll of Day', 'Created Date'
		])
		
		for poll in queryset:
			option_count = PollOption.objects.filter(poll=poll).count()
			interaction_count = PollInteraction.objects.filter(poll=poll).count()
			response_count = PollInteraction.objects.filter(poll=poll, poll_option__isnull=False).count()
			status = 'Draft' if poll.is_draft else 'Published'
			privacy = poll.get_privacy_display() if hasattr(poll, 'get_privacy_display') else poll.privacy
			
			writer.writerow([
				poll.id,
				poll.title,
				poll.user.username if poll.user else 'Unknown',
				privacy,
				status,
				option_count,
				interaction_count,
				response_count,
				'Yes' if poll.allow_comment else 'No',
				'Yes' if poll.is_anonymous else 'No',
				'Yes' if poll.poll_of_the_day else 'No',
				poll.created_at.strftime('%Y-%m-%d %H:%M:%S')
			])
		
		return response
	export_polls_csv.short_description = 'Export selected polls to CSV'
	
	def mark_as_draft(self, request, queryset):
		"""Mark selected polls as draft"""
		updated = queryset.update(is_draft=True)
		self.message_user(request, f'{updated} polls marked as draft.')
	mark_as_draft.short_description = 'Mark selected polls as draft'
	
	def mark_as_published(self, request, queryset):
		"""Mark selected polls as published"""
		updated = queryset.update(is_draft=False)
		self.message_user(request, f'{updated} polls marked as published.')
	mark_as_published.short_description = 'Mark selected polls as published'
	
	def set_as_poll_of_day(self, request, queryset):
		"""Set selected poll as poll of the day"""
		Poll.objects.all().update(poll_of_the_day=False)
		if queryset.exists():
			queryset.first().poll_of_the_day = True
			queryset.first().save()
			self.message_user(request, f'{queryset.first().title} set as poll of the day.')
	set_as_poll_of_day.short_description = 'Set as poll of the day'
    
	fieldsets = (
		("Poll Info", {"fields": ("title", "image", "user")}),
		("Settings", {"fields": ("duration", "privacy", "allow_comment", "is_anonymous", "is_draft", "poll_of_the_day")}),
		("Classification", {"fields": ("topics", "tags_input", "tagged_people")}),
	)

	def get_exclude(self, request, obj=None):
		# Keep user selection hidden for non-superusers and set automatically on create.
		if request.user.is_superuser:
			return ()
		return ("user",)

	def save_model(self, request, obj, form, change):
		# Auto-select currently logged-in admin as poll owner during create.
		if not change or not obj.user_id:
			obj.user = request.user
		super().save_model(request, obj, form, change)

	def save_related(self, request, form, formsets, change):
		super().save_related(request, form, formsets, change)
		poll = form.instance

		selected_topics = form.cleaned_data.get("topics")
		if selected_topics is not None:
			PollTopic.objects.filter(poll=poll).exclude(topic__in=selected_topics).delete()
			existing_topic_ids = set(PollTopic.objects.filter(poll=poll).values_list("topic_id", flat=True))
			PollTopic.objects.bulk_create(
				[PollTopic(poll=poll, topic=topic) for topic in selected_topics if topic.id not in existing_topic_ids]
			)

		selected_people = form.cleaned_data.get("tagged_people")
		if selected_people is not None:
			PollTagPeople.objects.filter(poll=poll).exclude(user__in=selected_people).delete()
			existing_user_ids = set(PollTagPeople.objects.filter(poll=poll).values_list("user_id", flat=True))
			PollTagPeople.objects.bulk_create(
				[PollTagPeople(poll=poll, user=user) for user in selected_people if user.id not in existing_user_ids]
			)

		tags_input = form.cleaned_data.get("tags_input", "")
		tag_titles = [tag.strip() for tag in tags_input.split(",") if tag.strip()]
		PollTag.objects.filter(poll=poll).exclude(title__in=tag_titles).delete()
		existing_tags = set(PollTag.objects.filter(poll=poll).values_list("title", flat=True))
		PollTag.objects.bulk_create(
			[PollTag(poll=poll, title=title) for title in tag_titles if title not in existing_tags]
		)


# @admin.register(PollOption)
# class PollOptionAdmin(admin.ModelAdmin):
# 	list_display = ("id", "title", "poll")
# 	search_fields = ("title", "poll__title")
# 	raw_id_fields = ("poll",)
	


# @admin.register(PollTopic)
# class PollTopicAdmin(admin.ModelAdmin):
# 	list_display = ("id", "poll", "topic")
# 	search_fields = ("poll__title", "topic__title")
# 	raw_id_fields = ("poll", "topic")


# @admin.register(PollTag)
# class PollTagAdmin(admin.ModelAdmin):
# 	list_display = ("id", "title", "poll")
# 	search_fields = ("title", "poll__title")
# 	raw_id_fields = ("poll",)


# @admin.register(PollTagPeople)
# class PollTagPeopleAdmin(admin.ModelAdmin):
# 	list_display = ("id", "poll", "user")
# 	search_fields = ("poll__title", "user__username", "user__phone")
# 	raw_id_fields = ("poll", "user")


# @admin.register(PollInteraction)
# class PollInteractionAdmin(admin.ModelAdmin):
# 	list_display = ("id", "poll", "user", "type", "option", "is_anonymous", "created_at")
# 	list_filter = ("type", "is_anonymous", "created_at")
# 	search_fields = ("poll__title", "user__username", "user__phone", "content")
# 	raw_id_fields = ("poll", "user", "option", "parent")
# 	readonly_fields = ("created_at",)


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
	list_display = ('topic_name_with_edit', 'topic_image_preview', 'associated_polls_count', 'edit_button', 'created_info')
	search_fields = ('title',)
	readonly_fields = ('image_preview_large', 'total_polls', 'active_polls', 'created_info')
	ordering = ('title',)
	actions = ['export_topics_csv']
	
	fieldsets = (
		('📋 Topic Information', {
			'fields': ('title',)
		}),
		('🖼️ Topic Image', {
			'fields': ('image', 'image_preview_large'),
			'description': 'Upload a representative image for this topic (recommended: 300x300px)'
		}),
		('📊 Associated Polls', {
			'fields': ('total_polls', 'active_polls'),
			'classes': ('collapse',)
		}),
	)
	
	class Media:
		css = {'all': ('admin/css/topic_admin.css',)}
		js = ('admin/js/topic_admin.js',)
	
	def topic_name_with_edit(self, obj):
		"""Clickable topic name that links to edit page"""
		from django.urls import reverse
		url = reverse('admin:polls_topic_change', args=[obj.id])
		return format_html(
			'<a href="{}" style="color: {}; text-decoration: none; font-weight: 600; font-size: 15px;">{}</a>',
			url, MATERIAL_COLORS['primary'], obj.title
		)
	topic_name_with_edit.short_description = 'Topic Title'
	
	def topic_image_preview(self, obj):
		"""Show small thumbnail preview of topic image"""
		if obj.image:
			return format_html(
				'<img src="{}" style="max-width: 60px; max-height: 60px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" alt="Topic image" />',
				obj.image.url
			)
		return format_html(
			'<span style="color: {}; font-style: italic;">No image</span>',
			MATERIAL_COLORS['secondary']
		)
	topic_image_preview.short_description = 'Image'
	
	def image_preview_large(self, obj):
		"""Show large image preview in form"""
		if obj.image:
			return format_html(
				'<img src="{}" style="max-width: 400px; max-height: 400px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.15); margin-top: 10px;" alt="Topic image" />',
				obj.image.url
			)
		return format_html(
			'<span style="color: {};">No image uploaded yet</span>',
			MATERIAL_COLORS['secondary']
		)
	image_preview_large.short_description = 'Image Preview'
	
	def associated_polls_count(self, obj):
		"""Display count of polls associated with this topic"""
		from .models import PollTopic
		poll_count = PollTopic.objects.filter(topic=obj).count()
		
		if poll_count == 0:
			return format_html(
				'<span style="color: {}; font-style: italic;">No polls</span>',
				MATERIAL_COLORS['secondary']
			)
		
		return format_html(
			'<span class="topic-polls-badge" '
			'style="background-color: {}; color: white; padding: 6px 12px; '
			'border-radius: 4px; font-weight: 600; display: inline-block;">'
			'{} poll{}</span>',
			MATERIAL_COLORS['info'], poll_count, 's' if poll_count != 1 else ''
		)
	associated_polls_count.short_description = 'Associated Polls'
	
	def edit_button(self, obj):
		"""Edit button with Material Design styling"""
		from django.urls import reverse
		url = reverse('admin:polls_topic_change', args=[obj.id])
		return format_html(
			'<a href="{}" class="button topic-edit-btn" '
			'style="background-color: {}; color: white; padding: 8px 16px; border-radius: 4px; '
			'text-decoration: none; font-weight: 600; display: inline-block; '
			'transition: all 0.3s ease; cursor: pointer;"'
			'onmouseover="this.style.backgroundColor=\'{}\'; this.style.boxShadow=\'0 4px 8px rgba(0,0,0,0.2)\';" '
			'onmouseout="this.style.backgroundColor=\'{}\'; this.style.boxShadow=\'none\';">'
			'✏️ Edit</a>',
			url, MATERIAL_COLORS['primary'], MATERIAL_COLORS['primary_dark'], MATERIAL_COLORS['primary']
		)
	edit_button.short_description = 'Action'
	
	def created_info(self, obj):
		"""Show creation info with formatted date"""
		if hasattr(obj, 'created_at'):
			return obj.created_at.strftime('%d %b %Y')
		return format_html(
			'<span style="color: {};">—</span>',
			MATERIAL_COLORS['secondary']
		)
	created_info.short_description = 'Created'
	
	def total_polls(self, obj):
		"""Total polls associated with this topic"""
		from .models import PollTopic
		return PollTopic.objects.filter(topic=obj).count()
	total_polls.short_description = 'Total Associated Polls'
	
	def active_polls(self, obj):
		"""Count of active polls for this topic"""
		from .models import PollTopic, Poll
		return PollTopic.objects.filter(
			topic=obj, 
			poll__is_draft=False
		).count()
	active_polls.short_description = 'Active Polls'
	
	def export_topics_csv(self, request, queryset):
		"""Export selected topics to CSV"""
		import csv
		from django.http import HttpResponse
		from .models import PollTopic
		
		response = HttpResponse(content_type='text/csv')
		response['Content-Disposition'] = 'attachment; filename="topics.csv"'
		
		writer = csv.writer(response)
		writer.writerow(['Topic ID', 'Topic Title', 'Total Polls', 'Active Polls', 'Has Image'])
		
		for topic in queryset:
			poll_count = PollTopic.objects.filter(topic=topic).count()
			active_count = PollTopic.objects.filter(topic=topic, poll__is_draft=False).count()
			has_image = 'Yes' if topic.image else 'No'
			
			writer.writerow([topic.id, topic.title, poll_count, active_count, has_image])
		
		return response
	export_topics_csv.short_description = 'Export selected topics to CSV'





