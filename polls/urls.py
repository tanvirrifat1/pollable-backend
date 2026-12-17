from django.urls import path
from .views import (
    PollView, PollReactView, PollVotePeopleView, PollVoteView, PollCommentView, 
    PollReportView, PollBookmarkView, PollTagPeopleView,
    PollTopicListView, PollDemographicsView,
    PollInsightsView, PollCommentPeopleView, PollReactPeopleView,
    PollVotesBreakdownView, NotificationsListView, SharePollDetailView, TagActionView,
    PollShareView, PollFeedView, PollTrendingView, PollOfTheDayView, PollSearchView,
)

urlpatterns = [
    # Notifications
    path('notifications/', NotificationsListView.as_view(), name='notifications'),

    # Poll CRUD operations - single unified endpoint
    path('', PollView.as_view(), name='poll-crud'),
    path('feed/', PollFeedView.as_view(), name='poll-feed'),
    path('trending/', PollTrendingView.as_view(), name='poll-trending'),
    path('search/', PollSearchView.as_view(), name='poll-search'),
    path('poll-of-the-day/', PollOfTheDayView.as_view(), name='poll-of-the-day'),
    path('share/details/<int:poll_id>/', SharePollDetailView.as_view(), name='share-poll-detail'),

    # Poll interactions
    path('<int:poll_id>/react/', PollReactView.as_view(), name='poll-react'),
    path('<int:poll_id>/vote/', PollVoteView.as_view(), name='poll-vote'),
    path('<int:poll_id>/comment/', PollCommentView.as_view(), name='poll-comment'),
    path('<int:poll_id>/report/', PollReportView.as_view(), name='poll-report'),
    path('<int:poll_id>/bookmark/', PollBookmarkView.as_view(), name='poll-bookmark'),
    path('<int:poll_id>/share/', PollShareView.as_view(), name='poll-share'),

    # Tag people
    path('<int:poll_id>/tag-people/', PollTagPeopleView.as_view(), name='poll-tag-people'),
    path('<int:poll_id>/tag-people/action/', TagActionView.as_view(), name='tag-action'),


    # Poll Analytics
    path('<int:poll_id>/demographics/', PollDemographicsView.as_view(), name='poll-demographics'),
    path('<int:poll_id>/insights/', PollInsightsView.as_view(), name='poll-insights'),
    path('<int:poll_id>/votes-breakdown/', PollVotesBreakdownView.as_view(), name='votes-breakdown'),
    path('<int:poll_id>/comment-people/', PollCommentPeopleView.as_view(), name='comment-people'),
    path('<int:poll_id>/react-people/', PollReactPeopleView.as_view(), name='react-people'),
    path('<int:poll_id>/vote-people/', PollVotePeopleView.as_view(), name='vote-people'),

    # Topics
    path('topics/', PollTopicListView.as_view(), name='topic-list'),
]
