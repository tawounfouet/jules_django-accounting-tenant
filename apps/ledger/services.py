from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.ledger.models import JournalEntry, JournalEntryLine
from apps.journals.models import JournalSequence
from apps.tenants.models import Tenant

class LedgerService:
    @staticmethod
    def _generate_entry_number(tenant, journal, year):
        # Transaction block to lock sequence
        sequence, created = JournalSequence.objects.select_for_update().get_or_create(
            tenant=tenant,
            journal=journal,
            year=year,
            defaults={'last_sequence': 0}
        )
        sequence.last_sequence += 1
        sequence.save()
        return f"{journal.code}-{year}-T{str(tenant.id).zfill(3)}-{str(sequence.last_sequence).zfill(6)}"

    @staticmethod
    @transaction.atomic
    def post_entry(entry_id):
        try:
            entry = JournalEntry.objects.select_for_update().get(id=entry_id)
        except JournalEntry.DoesNotExist:
            raise ValidationError("Journal entry not found.")

        if entry.status != 'DRAFT':
            raise ValidationError("Only DRAFT entries can be posted.")

        if entry.fiscal_year.is_closed:
            raise ValidationError("Cannot post entry to a closed fiscal year.")

        total_debit = sum(line.debit for line in entry.lines.all())
        total_credit = sum(line.credit for line in entry.lines.all())

        if total_debit != total_credit:
            raise ValidationError(f"Entry is unbalanced: Debit ({total_debit}) != Credit ({total_credit}).")

        if total_debit == 0:
            raise ValidationError("Entry amounts cannot be zero.")

        # Update totals
        entry.total_debit = total_debit
        entry.total_credit = total_credit

        # Assign sequence number
        entry.entry_number = LedgerService._generate_entry_number(
            tenant=entry.tenant,
            journal=entry.journal,
            year=entry.fiscal_year.start_date.year
        )
        entry.status = 'POSTED'
        entry.save()
        return entry

    @staticmethod
    @transaction.atomic
    def reverse_entry(entry_id, new_date=None, new_reference=""):
        try:
            entry = JournalEntry.objects.select_for_update().get(id=entry_id)
        except JournalEntry.DoesNotExist:
            raise ValidationError("Journal entry not found.")

        if entry.status != 'POSTED':
            raise ValidationError("Only POSTED entries can be reversed.")

        if entry.fiscal_year.is_closed:
            raise ValidationError("Cannot reverse entry from a closed fiscal year.")

        # Reversal Logic
        new_entry = JournalEntry.objects.create(
            tenant=entry.tenant,
            journal=entry.journal,
            date=new_date or timezone.now().date(),
            reference=new_reference or f"Reversal of {entry.entry_number}",
            fiscal_year=entry.fiscal_year,
            status='DRAFT'
        )

        for line in entry.lines.all():
            JournalEntryLine.objects.create(
                tenant=line.tenant,
                entry=new_entry,
                account=line.account,
                label=f"Reversal: {line.label}",
                debit=line.credit,   # Swap debit/credit
                credit=line.debit,   # Swap debit/credit
            )

        entry.status = 'REVERSED'
        entry.save()

        # Post the reversal
        return LedgerService.post_entry(new_entry.id)
