from django.urls import path
from .views import PublicEntityListView, PublicEntityDetailView

urlpatterns = [
    path('', PublicEntityListView.as_view(), name='public_entity_list'),
    path('<uuid:pk>/', PublicEntityDetailView.as_view(), name='public_entity_detail'),
]
