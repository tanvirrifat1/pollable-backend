from django.contrib import admin
from .models import DeviceToken, UserRelationship, Activity, Notification

admin.site.register(UserRelationship)
admin.site.register(Activity)
# admin.site.register(Notification)
# admin.site.register(DeviceToken)