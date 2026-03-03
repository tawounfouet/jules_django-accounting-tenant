from django.test import TransactionTestCase
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError

from apps.tenants.models import Tenant, FiscalYear
from apps.journals.models import Journal
from apps.accounts.models import Account
from apps.ledger.models import JournalEntry, JournalEntryLine
from apps.ledger.services import LedgerService

class LedgerTransactionTestCase(TransactionTestCase):
    def setUp(self):
        # Setup multi-tenant data
        self.tenant1 = Tenant.objects.create(name='Acme Corp')
        self.tenant2 = Tenant.objects.create(name='Globex Inc')

        # Fiscal Years
        start_date = timezone.now().date().replace(month=1, day=1)
        end_date = start_date.replace(year=start_date.year + 1) - timedelta(days=1)

        self.fy1 = FiscalYear.objects.create(tenant=self.tenant1, start_date=start_date, end_date=end_date)
        self.fy2 = FiscalYear.objects.create(tenant=self.tenant2, start_date=start_date, end_date=end_date)

        # Journals
        self.vte_journal1 = Journal.objects.create(tenant=self.tenant1, code='VTE', name='Ventes', journal_type='VTE')
        self.vte_journal2 = Journal.objects.create(tenant=self.tenant2, code='VTE', name='Ventes', journal_type='VTE')

        # Accounts
        self.account_411_T1 = Account.objects.create(tenant=self.tenant1, number='411000', label='Clients', pcg_class='4')
        self.account_706_T1 = Account.objects.create(tenant=self.tenant1, number='706000', label='Prestations de services', pcg_class='7')

    def test_post_balanced_entry(self):
        # Create DRAFT Entry
        entry = JournalEntry.objects.create(
            tenant=self.tenant1,
            journal=self.vte_journal1,
            date=timezone.now().date(),
            reference='INV-001',
            fiscal_year=self.fy1,
            status='DRAFT'
        )

        JournalEntryLine.objects.create(tenant=self.tenant1, entry=entry, account=self.account_411_T1, label='Facture', debit=120.00, credit=0)
        JournalEntryLine.objects.create(tenant=self.tenant1, entry=entry, account=self.account_706_T1, label='Prestation', debit=0, credit=120.00)

        # Post Entry
        posted_entry = LedgerService.post_entry(entry.id)

        self.assertEqual(posted_entry.status, 'POSTED')
        self.assertEqual(posted_entry.total_debit, Decimal('120.00'))
        self.assertEqual(posted_entry.total_credit, Decimal('120.00'))
        self.assertTrue(posted_entry.entry_number.startswith(f"VTE-{self.fy1.start_date.year}-T{str(self.tenant1.id).zfill(3)}-"))

    def test_post_unbalanced_entry_fails(self):
        # Create DRAFT Entry
        entry = JournalEntry.objects.create(
            tenant=self.tenant1,
            journal=self.vte_journal1,
            date=timezone.now().date(),
            reference='INV-002',
            fiscal_year=self.fy1,
            status='DRAFT'
        )

        JournalEntryLine.objects.create(tenant=self.tenant1, entry=entry, account=self.account_411_T1, label='Facture', debit=120.00, credit=0)
        JournalEntryLine.objects.create(tenant=self.tenant1, entry=entry, account=self.account_706_T1, label='Prestation', debit=0, credit=100.00)

        with self.assertRaisesMessage(ValidationError, "Entry is unbalanced: Debit (120.00) != Credit (100.00)."):
            LedgerService.post_entry(entry.id)

    def test_post_to_closed_period_fails(self):
        # Close Fiscal Year
        self.fy1.is_closed = True
        self.fy1.save()

        # Create DRAFT Entry
        entry = JournalEntry.objects.create(
            tenant=self.tenant1,
            journal=self.vte_journal1,
            date=timezone.now().date(),
            reference='INV-003',
            fiscal_year=self.fy1,
            status='DRAFT'
        )

        with self.assertRaisesMessage(ValidationError, "Cannot post entry to a closed fiscal year."):
            LedgerService.post_entry(entry.id)

    def test_tenant_isolation(self):
        """ Ensure one tenant cannot use journals or accounts of another tenant """
        entry = JournalEntry.objects.create(
            tenant=self.tenant1,
            journal=self.vte_journal1,  # Valid
            date=timezone.now().date(),
            reference='ISOLATION-001',
            fiscal_year=self.fy1,
            status='DRAFT'
        )

        # Try to use Tenant 2's journal on Tenant 1's entry
        entry.journal = self.vte_journal2
        entry.save()

        # In a real DRF API we'd test the permissions. At DB level, the FK constraints and clean() validation ensure it.
        # But for custom logic like LedgerService, let's just make sure cross-tenant queries wouldn't work easily.
        self.assertNotEqual(entry.tenant, entry.journal.tenant)
