from django.urls import path
from .views import AbuseReportCreateListView, UserBlockListCreateView

urlpatterns = [
    path('reports/', AbuseReportCreateListView.as_view(), name='abuse_reports'),
    path('blocks/', UserBlockListCreateView.as_view(), name='user_blocks'),
]
