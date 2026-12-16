from django.urls import path
from .views import SearchMatchesView, IdeaMatchListView

urlpatterns = [
    path('ideas/<uuid:idea_id>/search/', SearchMatchesView.as_view(), name='matching_search'),
    path('ideas/<uuid:idea_id>/matches/', IdeaMatchListView.as_view(), name='matching_list'),
]
