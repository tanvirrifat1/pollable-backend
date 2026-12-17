from django.urls import path
from .views import AdsListView, AdsResponseView

urlpatterns = [
    path('', AdsListView.as_view(), name='ads-list'),
    # Record a response (click) for an ad
    path('<int:ad_id>/response/', AdsResponseView.as_view(), name='ads-response'),
]
