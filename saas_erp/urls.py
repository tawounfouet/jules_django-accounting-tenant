from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.ledger.views import JournalEntryViewSet

router = DefaultRouter()
router.register(r'ledger/entries', JournalEntryViewSet)

urlpatterns = [
    path('api/v1/', include(router.urls)),
]