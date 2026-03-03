from django.db import transaction
from apps.banking.models import BankTransaction
from apps.ledger.models import JournalEntryLine

class BankReconciliationService:
    @staticmethod
    @transaction.atomic
    def reconcile(tenant_id, bank_account_id):
        unreconciled_transactions = BankTransaction.objects.filter(
            bank_account__tenant_id=tenant_id,
            bank_account_id=bank_account_id,
            reconciled_with__isnull=True
        )

        unreconciled_ledger_lines = JournalEntryLine.objects.filter(
            tenant_id=tenant_id,
            account__pcg_class='5',  # Bank accounts
            entry__status='POSTED',
            banktransaction__isnull=True  # Has no related bank transaction yet
        )

        reconciled_count = 0
        for tx in unreconciled_transactions:
            # Simple matching by exact amount within a small timeframe could be done here.
            # Debit/Credit check based on amount sign
            target_amount = abs(tx.amount)
            is_debit = tx.amount > 0 # Incoming money is a debit to bank account (class 512)

            possible_matches = unreconciled_ledger_lines.filter(
                debit=target_amount if is_debit else 0,
                credit=target_amount if not is_debit else 0
            )

            # Match first exact match (Simplistic, for prototype)
            match = possible_matches.first()
            if match:
                tx.reconciled_with = match
                tx.save()
                reconciled_count += 1
                unreconciled_ledger_lines = unreconciled_ledger_lines.exclude(id=match.id)

        return reconciled_count
