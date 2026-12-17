import json
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.apps import apps
from django.contrib import admin
from django.contrib import messages
from django.db.models import CharField, Count, DateField, DateTimeField
from django.db.models.functions import TruncDate
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from accounts.models import CustomUser
from accounts.models import UserInterest
from billing.models import PollBoost, Subscription, SubscriptionPlan
from polls.models import Topic
from social.models import Activity


CHART_COLORS = [
	"rgba(54, 162, 235, 0.7)",
	"rgba(75, 192, 192, 0.7)",
	"rgba(255, 159, 64, 0.7)",
	"rgba(255, 99, 132, 0.7)",
	"rgba(153, 102, 255, 0.7)",
	"rgba(255, 205, 86, 0.7)",
	"rgba(99, 255, 132, 0.7)",
]


def get_dashboard_models():
	return [model for model in apps.get_models() if model._meta.app_label != "admin"]


def get_first_date_field(model):
	for field in model._meta.get_fields():
		if isinstance(field, (DateTimeField, DateField)):
			return field.name
	return None


def get_first_grouping_field(model):
	for field in model._meta.get_fields():
		if isinstance(field, CharField) and (
			field.choices or "status" in field.name or "type" in field.name or "category" in field.name
		):
			return field.name
	return None


def get_record_counts(models):
	model_counts = []
	for model in models:
		try:
			model_counts.append(
				{
					"label": model._meta.verbose_name_plural.title(),
					"count": model.objects.count(),
					"app_label": model._meta.app_label,
				}
			)
		except Exception:
			continue
	return model_counts


def build_stat_cards(user_model=None, poll_model=None):
	user_count = user_model.objects.count() if user_model else 0
	poll_count = poll_model.objects.count() if poll_model else 0
	premium_user_count = user_model.objects.filter(is_premium=True).count() if user_model else 0
	return [
		{"label": "User Count", "value": user_count},
		{"label": "Poll Count", "value": poll_count},
		{"label": "Premium User Count", "value": premium_user_count},
	]


def build_records_per_model_chart(model_counts):
	return {
		"labels": [item["label"] for item in model_counts],
		"datasets": [
			{
				"label": "Records per Model",
				"data": [item["count"] for item in model_counts],
				"backgroundColor": CHART_COLORS[0],
				"borderColor": "rgba(54, 162, 235, 1)",
				"borderWidth": 2,
			}
		],
	}


def build_single_model_activity_chart(models):
	today = timezone.now().date()
	labels = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
	for model in models:
		date_field_name = get_first_date_field(model)
		if not date_field_name:
			continue
		try:
			data = (
				model.objects.annotate(day=TruncDate(date_field_name))
				.values("day")
				.annotate(count=Count("id"))
				.order_by("day")
			)
		except Exception:
			continue
		count_map = {entry["day"].strftime("%Y-%m-%d"): entry["count"] for entry in data if entry["day"]}
		return {
			"labels": labels,
			"datasets": [
				{
					"label": f"{model._meta.verbose_name_plural.title()} Activity",
					"data": [count_map.get(label, 0) for label in labels],
					"backgroundColor": "rgba(75, 192, 192, 0.2)",
					"borderColor": "rgba(75, 192, 192, 1)",
					"borderWidth": 2,
					"fill": True,
					"tension": 0.35,
				}
			],
		}
	return {
		"labels": labels,
		"datasets": [
			{
				"label": "7-Day Activity",
				"data": [0] * len(labels),
				"backgroundColor": "rgba(75, 192, 192, 0.2)",
				"borderColor": "rgba(75, 192, 192, 1)",
				"borderWidth": 2,
				"fill": True,
				"tension": 0.35,
			}
		],
	}


def build_breakdown_chart(models):
	for model in models:
		field_name = get_first_grouping_field(model)
		if not field_name:
			continue
		try:
			data = model.objects.values(field_name).annotate(count=Count("id")).order_by("-count")[:7]
		except Exception:
			continue
		labels = [str(item[field_name] or "Unknown") for item in data]
		values = [item["count"] for item in data]
		return {
			"labels": labels,
			"datasets": [
				{
					"label": f"{model._meta.verbose_name.title()} Breakdown",
					"data": values,
					"backgroundColor": CHART_COLORS[: len(labels)],
				}
			],
		}
	return {
		"labels": ["No data"],
		"datasets": [{"label": "Breakdown", "data": [1], "backgroundColor": ["rgba(108, 117, 125, 0.5)"]}],
	}


def build_top_models_chart(model_counts):
	top_models = sorted(model_counts, key=lambda item: item["count"], reverse=True)[:5]
	return {
		"labels": [item["label"] for item in top_models],
		"datasets": [
			{
				"label": "Top Models",
				"data": [item["count"] for item in top_models],
				"backgroundColor": CHART_COLORS[2],
				"borderColor": "rgba(255, 159, 64, 1)",
				"borderWidth": 2,
			}
		],
	}


def build_app_distribution_chart(model_counts):
	app_totals = defaultdict(int)
	for item in model_counts:
		app_totals[item["app_label"]] += item["count"]
	labels = list(app_totals.keys())
	values = [app_totals[label] for label in labels]
	if not labels:
		labels = ["No apps"]
		values = [1]
	return {
		"labels": labels,
		"datasets": [
			{
				"label": "Records by App",
				"data": values,
				"backgroundColor": CHART_COLORS[: len(labels)] or ["rgba(108, 117, 125, 0.5)"],
			}
		],
	}


def build_multi_model_activity_chart(models):
	today = timezone.now().date()
	labels = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
	datasets = []
	for index, model in enumerate(models[:8]):
		date_field_name = get_first_date_field(model)
		if not date_field_name:
			continue
		try:
			data = (
				model.objects.annotate(day=TruncDate(date_field_name))
				.values("day")
				.annotate(count=Count("id"))
				.order_by("day")
			)
		except Exception:
			continue
		count_map = {entry["day"].strftime("%Y-%m-%d"): entry["count"] for entry in data if entry["day"]}
		values = [count_map.get(label, 0) for label in labels]
		if any(values):
			color = CHART_COLORS[index % len(CHART_COLORS)]
			datasets.append(
				{
					"label": model._meta.verbose_name_plural.title(),
					"data": values,
					"borderColor": color.replace("0.7", "1"),
					"backgroundColor": color,
					"fill": False,
					"tension": 0.35,
					"borderWidth": 2,
				}
			)
		if len(datasets) == 3:
			break
	if not datasets:
		datasets.append(
			{
				"label": "No recent activity",
				"data": [0] * len(labels),
				"borderColor": "rgba(108, 117, 125, 1)",
				"backgroundColor": "rgba(108, 117, 125, 0.3)",
				"fill": False,
				"tension": 0.35,
				"borderWidth": 2,
			}
		)
	return {"labels": labels, "datasets": datasets}


def get_model_or_none(app_label, model_name):
	try:
		return apps.get_model(app_label, model_name)
	except LookupError:
		return None


def get_last_days_labels(days=7):
	today = timezone.now().date()
	return [(today - timedelta(days=index)).strftime("%Y-%m-%d") for index in range(days - 1, -1, -1)]


def build_daily_count_chart(model, date_field, label, color_index=0, days=7):
	labels = get_last_days_labels(days)
	if not model:
		return {
			"labels": labels,
			"datasets": [{
				"label": label,
				"data": [0] * len(labels),
				"backgroundColor": CHART_COLORS[color_index % len(CHART_COLORS)],
				"borderColor": CHART_COLORS[color_index % len(CHART_COLORS)].replace("0.7", "1"),
				"borderWidth": 2,
				"fill": True,
				"tension": 0.35,
			}],
		}

	entries = (
		model.objects.annotate(day=TruncDate(date_field))
		.values("day")
		.annotate(count=Count("id"))
		.order_by("day")
	)
	count_map = {entry["day"].strftime("%Y-%m-%d"): entry["count"] for entry in entries if entry["day"]}
	color = CHART_COLORS[color_index % len(CHART_COLORS)]
	return {
		"labels": labels,
		"datasets": [{
			"label": label,
			"data": [count_map.get(item, 0) for item in labels],
			"backgroundColor": color,
			"borderColor": color.replace("0.7", "1"),
			"borderWidth": 2,
			"fill": True,
			"tension": 0.35,
		}],
	}


def build_status_chart(model, label, color_offset=0):
	if not model:
		return {
			"labels": ["No data"],
			"datasets": [{"label": label, "data": [1], "backgroundColor": ["rgba(108, 117, 125, 0.5)"]}],
		}

	entries = model.objects.values("status").annotate(count=Count("id")).order_by("-count")
	labels = [str(entry["status"] or "Unknown").title() for entry in entries] or ["No data"]
	values = [entry["count"] for entry in entries] or [1]
	colors = [CHART_COLORS[(color_offset + index) % len(CHART_COLORS)] for index in range(len(labels))]
	return {
		"labels": labels,
		"datasets": [{"label": label, "data": values, "backgroundColor": colors}],
	}


def get_month_labels(months=6):
	now = timezone.now().date().replace(day=1)
	labels = []
	for offset in range(months - 1, -1, -1):
		year = now.year
		month = now.month - offset
		while month <= 0:
			month += 12
			year -= 1
		labels.append(f"{year}-{month:02d}")
	return labels


def build_revenue_charts():
	Subscription = get_model_or_none("billing", "Subscription")
	PollBoost = get_model_or_none("billing", "PollBoost")
	month_labels = get_month_labels(6)
	subscription_map = defaultdict(lambda: Decimal("0"))
	boost_map = defaultdict(lambda: Decimal("0"))

	if Subscription:
		for entry in Subscription.objects.filter(status="premium").values("created_at", "price"):
			created_at = entry.get("created_at")
			if created_at:
				key = created_at.strftime("%Y-%m")
				subscription_map[key] += entry.get("price") or Decimal("0")

	if PollBoost:
		for entry in PollBoost.objects.filter(status__in=["active", "expired", "canceled"]).values("created_at", "boost_duration_days"):
			created_at = entry.get("created_at")
			if created_at:
				key = created_at.strftime("%Y-%m")
				boost_map[key] += Decimal(entry.get("boost_duration_days") or 0)

	subscription_values = [float(subscription_map[label]) for label in month_labels]
	boost_values = [float(boost_map[label]) for label in month_labels]
	total_subscription = float(sum(subscription_map.values(), Decimal("0")))
	total_boost = float(sum(boost_map.values(), Decimal("0")))

	monthly_revenue = {
		"labels": month_labels,
		"datasets": [
			{
				"label": "Subscription Revenue",
				"data": subscription_values,
				"backgroundColor": CHART_COLORS[3],
				"borderColor": CHART_COLORS[3].replace("0.7", "1"),
				"borderWidth": 2,
			},
			{
				"label": "Boost Revenue",
				"data": boost_values,
				"backgroundColor": CHART_COLORS[4],
				"borderColor": CHART_COLORS[4].replace("0.7", "1"),
				"borderWidth": 2,
			},
		],
	}

	revenue_split = {
		"labels": ["Subscription Revenue", "Boost Revenue"],
		"datasets": [{
			"label": "Revenue Split",
			"data": [total_subscription, total_boost],
			"backgroundColor": [CHART_COLORS[3], CHART_COLORS[4]],
		}],
	}

	return monthly_revenue, revenue_split

class JazminAdminSite(admin.AdminSite):
	site_header = "Jazmin Admin"
	site_title = "Jazmin Admin"
	index_title = "Dashboard"

	def app_index(self, request, app_label, extra_context=None):
		if app_label == "polls":
			return HttpResponseRedirect(reverse(f"{self.name}:polls_poll_changelist"))
		return super().app_index(request, app_label, extra_context=extra_context)

	def index(self, request, extra_context=None):
		models = get_dashboard_models()
		User = get_model_or_none("accounts", "CustomUser")
		Poll = get_model_or_none("polls", "Poll")
		Subscription = get_model_or_none("billing", "Subscription")
		PollBoost = get_model_or_none("billing", "PollBoost")
		monthly_revenue_data, revenue_split_data = build_revenue_charts()

		context = {
			"stat_cards": build_stat_cards(User, Poll),
			"users_chart_data": json.dumps(build_daily_count_chart(User, "created_at", "New Users", color_index=0)),
			"polls_chart_data": json.dumps(build_daily_count_chart(Poll, "created_at", "New Polls", color_index=1)),
			"subscriptions_chart_data": json.dumps(build_status_chart(Subscription, "Subscriptions", color_offset=2)),
			"boosts_chart_data": json.dumps(build_status_chart(PollBoost, "Boosts", color_offset=4)),
			"monthly_revenue_data": json.dumps(monthly_revenue_data),
			"revenue_split_data": json.dumps(revenue_split_data),
		}
		if extra_context:
			context.update(extra_context)
		return super().index(request, extra_context=context)


class DashboardCustomUserAdmin(admin.ModelAdmin):
	list_display = (
		"username",
		"phone",
		"email",
		"is_active_badge",
		"is_verified",
		"is_premium",
		"quick_actions",
		"created_at",
	)
	list_filter = ("is_active", "is_verified", "is_premium", "created_at")
	search_fields = ("username", "phone", "email", "name")
	ordering = ("-created_at",)
	actions = ("make_users_active", "make_users_inactive")

	def get_urls(self):
		urls = super().get_urls()
		custom_urls = [
			path(
				"<int:user_id>/toggle-active/",
				self.admin_site.admin_view(self.toggle_active_view),
				name="accounts_customuser_toggle_active",
			),
		]
		return custom_urls + urls

	def is_active_badge(self, obj):
		if obj.is_active:
			return format_html('<span style="background:#198754;color:#fff;padding:4px 10px;border-radius:999px;">Active</span>')
		return format_html('<span style="background:#dc3545;color:#fff;padding:4px 10px;border-radius:999px;">Inactive</span>')

	is_active_badge.short_description = "Status"

	def quick_actions(self, obj):
		label = "Deactivate" if obj.is_active else "Activate"
		button_class = "#dc3545" if obj.is_active else "#198754"
		url = reverse(f"{self.admin_site.name}:accounts_customuser_toggle_active", args=[obj.pk])
		return format_html(
			'<a href="{}" style="background:{};color:#fff;padding:6px 12px;border-radius:999px;text-decoration:none;font-size:12px;font-weight:600;">{}</a>',
			url,
			button_class,
			label,
		)

	quick_actions.short_description = "Actions"

	def toggle_active_view(self, request, user_id):
		user = get_object_or_404(CustomUser, pk=user_id)
		user.is_active = not user.is_active
		user.save(update_fields=["is_active"])
		status_text = "activated" if user.is_active else "deactivated"
		self.message_user(request, f"User {user.username} {status_text} successfully.", level=messages.SUCCESS)
		changelist_url = reverse(f"{self.admin_site.name}:accounts_customuser_changelist")
		return HttpResponseRedirect(changelist_url)

	@admin.action(description="Mark selected users as active")
	def make_users_active(self, request, queryset):
		updated = queryset.update(is_active=True)
		self.message_user(request, f"{updated} user(s) marked as active.", level=messages.SUCCESS)

	@admin.action(description="Mark selected users as inactive")
	def make_users_inactive(self, request, queryset):
		updated = queryset.update(is_active=False)
		self.message_user(request, f"{updated} user(s) marked as inactive.", level=messages.SUCCESS)


class DashboardUserInterestAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "topic")
	search_fields = ("user__phone", "user__username", "topic__title")
	list_select_related = ("user", "topic")
	ordering = ("-id",)


class DashboardPollBoostAdmin(admin.ModelAdmin):
	list_display = ("id", "poll", "user", "status", "boost_duration_days", "started_at", "expires_at")
	list_filter = ("status", "started_at", "expires_at")
	search_fields = ("poll__title", "user__phone", "user__username")
	list_select_related = ("poll", "user")
	ordering = ("-created_at",)


class DashboardSubscriptionPlanAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "monthly_price", "yearly_price", "updated_at")
	search_fields = ("name", "apple_product_id", "google_product_id")
	ordering = ("name",)


class DashboardSubscriptionAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "plan", "status", "provider", "is_active", "end_date")
	list_filter = ("status", "provider", "is_active", "auto_renew")
	search_fields = ("user__phone", "user__username", "user__email", "stripe_subscription_id")
	list_select_related = ("user", "plan")
	ordering = ("-created_at",)


class DashboardTopicAdmin(admin.ModelAdmin):
	list_display = ("id", "title")
	search_fields = ("title",)
	ordering = ("title",)


class DashboardActivityAdmin(admin.ModelAdmin):
	list_display = ("id", "actor", "receiver", "type", "poll", "created_at")
	list_filter = ("type", "is_deleted", "created_at")
	search_fields = ("actor__phone", "actor__username", "receiver__phone", "receiver__username", "content")
	list_select_related = ("actor", "receiver", "poll")
	ordering = ("-created_at",)

# Register all models with the custom admin, including Django built-ins.
# Use a distinct admin namespace so Jazmin dashboard URLs reverse under
# /jazmin-admin/ rather than the default /admin/ site.
admin_site = JazminAdminSite(name="admin")
admin_site.register(CustomUser, DashboardCustomUserAdmin)

# Register Poll with the full-featured PollAdmin
from polls.admin import PollAdmin
from polls.models import Poll as PollModel
admin_site.register(PollModel, PollAdmin)

# Register selected sidebar models with explicit table-format admins.
admin_site.register(UserInterest, DashboardUserInterestAdmin)
admin_site.register(PollBoost, DashboardPollBoostAdmin)
admin_site.register(SubscriptionPlan, DashboardSubscriptionPlanAdmin)
admin_site.register(Subscription, DashboardSubscriptionAdmin)
admin_site.register(Topic, DashboardTopicAdmin)
admin_site.register(Activity, DashboardActivityAdmin)

from django.apps import apps as django_apps
for app_config in django_apps.get_app_configs():
	for model in app_config.get_models():
		# Only skip models from the 'admin' app itself
		if model._meta.app_label == 'admin' or model in {
			CustomUser,
			PollModel,
			UserInterest,
			PollBoost,
			SubscriptionPlan,
			Subscription,
			Topic,
			Activity,
		}:
			continue
		try:
			admin_site.register(model)
		except admin.sites.AlreadyRegistered:
			pass
