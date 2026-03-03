from django.db import transaction
from django.db.models import Sum, Q
from apps.ledger.models import JournalEntryLine
import uuid

class MatchingService:
    @staticmethod
    @transaction.atomic
    def automatic_reconciliation(tenant_id):
        # Lettrage for accounts 411 and 401
        postable_accounts = JournalEntryLine.objects.filter(
            tenant_id=tenant_id,
            account__number__startswith=('411', '401'),
            reconciliation_code__isnull=True,
            entry__status='POSTED'
        )

        # Basic exact match logic (1 to 1)
        # Advanced implementations would sum sets of records
        # For this prototype we match positive and negative of exact amounts per account.
        matched = 0
        for line in postable_accounts:
            if line.reconciliation_code:
                continue

            # Look for exact matching line in same account with opposite amount
            opposite_line = postable_accounts.filter(
                account=line.account,
                reconciliation_code__isnull=True,
                debit=line.credit,
                credit=line.debit
            ).exclude(id=line.id).first()

            if opposite_line:
                reconciliation_code = str(uuid.uuid4())[:8].upper()
                line.reconciliation_code = reconciliation_code
                opposite_line.reconciliation_code = reconciliation_code
                line.save()
                opposite_line.save()
                matched += 1

        return matched
