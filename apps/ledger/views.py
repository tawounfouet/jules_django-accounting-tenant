from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.ledger.models import JournalEntry
from apps.ledger.serializers import JournalEntrySerializer
from apps.ledger.services import LedgerService
from apps.ledger.matching import MatchingService
from apps.tenants.models import Membership

class TenantAPIViewMixin:
    """ Extract tenant_id from request context (typically JWT) and enforce permissions. """
    permission_classes = [IsAuthenticated]

    def get_tenant_id(self):
        tenant_id = self.request.headers.get('X-Tenant-Id', self.request.query_params.get('tenant_id'))
        if not tenant_id:
            return None

        # Security: verify user has access to this tenant
        if not Membership.objects.filter(user=self.request.user, tenant_id=tenant_id).exists():
            return None

        return tenant_id

    def get_queryset(self):
        tenant_id = self.get_tenant_id()
        if not tenant_id:
            return super().get_queryset().none()
        return super().get_queryset().filter(tenant_id=tenant_id)

class JournalEntryViewSet(TenantAPIViewMixin, viewsets.ModelViewSet):
    queryset = JournalEntry.objects.all()
    serializer_class = JournalEntrySerializer

    @action(detail=True, methods=['post'])
    def post_entry(self, request, pk=None):
        try:
            # We fetch the object to implicitly check tenant permissions via get_queryset
            entry = self.get_object()
            posted_entry = LedgerService.post_entry(entry.id)
            return Response(JournalEntrySerializer(posted_entry).data)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def automatic_matching(self, request):
        tenant_id = self.get_tenant_id()
        if not tenant_id:
            return Response({"error": "Valid Tenant ID required and you must have access"}, status=status.HTTP_403_FORBIDDEN)

        try:
            matched_count = MatchingService.automatic_reconciliation(tenant_id)
            return Response({"message": f"{matched_count} matches created."})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
