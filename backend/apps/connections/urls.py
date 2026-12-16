from django.urls import path
from .views import (
    CreateConnectionRequestView,
    ConnectionListView,
    RespondConnectionView,
    UpdateConsentView,
    CollaborationMessagesView,
)

urlpatterns = [
    path('', ConnectionListView.as_view(), name='connection_list'),
    path('matches/<uuid:match_id>/request/', CreateConnectionRequestView.as_view(), name='connection_request'),
    path('<uuid:connection_id>/respond/', RespondConnectionView.as_view(), name='connection_respond'),
    path('<uuid:connection_id>/consent/', UpdateConsentView.as_view(), name='connection_consent'),
    path('<uuid:connection_id>/messages/', CollaborationMessagesView.as_view(), name='connection_messages'),
]
