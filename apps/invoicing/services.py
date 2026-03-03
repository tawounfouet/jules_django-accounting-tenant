from django.db import transaction
from decimal import Decimal
from apps.ledger.services import LedgerService
from apps.ledger.models import JournalEntry, JournalEntryLine
from apps.journals.models import Journal
from apps.accounts.models import Account
from apps.invoicing.models import VATRate
from apps.tenants.models import FiscalYear, Tenant

class AccountingService:
    @staticmethod
    @transaction.atomic
    def post_invoice_with_vat(tenant_id, invoice_data):
        tenant = Tenant.objects.get(id=tenant_id)
        fiscal_year = FiscalYear.objects.get(tenant=tenant, start_date__lte=invoice_data['date'], end_date__gte=invoice_data['date'])

        is_sale = invoice_data['type'] == 'SALE'
        journal_type = 'VTE' if is_sale else 'ACH'
        journal = Journal.objects.get(tenant=tenant, journal_type=journal_type)

        third_party_account = Account.objects.get(tenant=tenant, number=invoice_data['third_party_account'])
        product_account = Account.objects.get(tenant=tenant, number=invoice_data['product_account'])
        vat_rate = VATRate.objects.get(tenant=tenant, rate=invoice_data['vat_rate'])

        base_amount = Decimal(invoice_data['amount'])
        vat_amount = base_amount * (vat_rate.rate / 100)
        total_amount = base_amount + vat_amount

        entry = JournalEntry.objects.create(
            tenant=tenant,
            journal=journal,
            date=invoice_data['date'],
            reference=invoice_data['reference'],
            fiscal_year=fiscal_year,
            status='DRAFT'
        )

        if is_sale:
            # 411 Debit
            JournalEntryLine.objects.create(tenant=tenant, entry=entry, account=third_party_account, label=invoice_data['label'], debit=total_amount, credit=0)
            # 70 Product Credit
            JournalEntryLine.objects.create(tenant=tenant, entry=entry, account=product_account, label=invoice_data['label'], debit=0, credit=base_amount)
            # 44571 VAT Collected Credit
            JournalEntryLine.objects.create(tenant=tenant, entry=entry, account=vat_rate.account_collected, label=f"TVA {vat_rate.rate}%", debit=0, credit=vat_amount)
        else:
            # 401 Credit
            JournalEntryLine.objects.create(tenant=tenant, entry=entry, account=third_party_account, label=invoice_data['label'], debit=0, credit=total_amount)
            # 60 Charge Debit
            JournalEntryLine.objects.create(tenant=tenant, entry=entry, account=product_account, label=invoice_data['label'], debit=base_amount, credit=0)
            # 44566 VAT Deductible Debit
            JournalEntryLine.objects.create(tenant=tenant, entry=entry, account=vat_rate.account_deductible, label=f"TVA {vat_rate.rate}%", debit=vat_amount, credit=0)

        return LedgerService.post_entry(entry.id)
