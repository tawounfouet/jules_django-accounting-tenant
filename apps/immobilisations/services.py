from django.db import transaction
from decimal import Decimal
from apps.immobilisations.models import Asset, AmortizationEntry
from apps.ledger.services import LedgerService
from apps.ledger.models import JournalEntry, JournalEntryLine
from apps.journals.models import Journal
from apps.accounts.models import Account
from apps.tenants.models import FiscalYear

class AssetService:
    @staticmethod
    @transaction.atomic
    def generate_amortization(tenant_id, fiscal_year_id):
        tenant = FiscalYear.objects.get(id=fiscal_year_id).tenant
        fiscal_year = FiscalYear.objects.get(id=fiscal_year_id, tenant=tenant)
        assets = Asset.objects.filter(tenant=tenant, is_active=True)

        od_journal = Journal.objects.filter(tenant=tenant, journal_type='OD').first()
        depreciation_expense_account = Account.objects.filter(tenant=tenant, number__startswith='681').first()
        accumulated_depreciation_account = Account.objects.filter(tenant=tenant, number__startswith='28').first()

        generated_count = 0
        for asset in assets:
            # Check if amortization already exists for this year
            if AmortizationEntry.objects.filter(asset=asset, fiscal_year=fiscal_year).exists():
                continue

            # Linear amortization
            if asset.amortization_method == 'LINEAR':
                annual_amount = asset.acquisition_cost / Decimal(asset.useful_life_years)
            else:
                annual_amount = Decimal(0)  # Defaulting to 0 for unsupported

            # Create entry
            entry = JournalEntry.objects.create(
                tenant=tenant,
                journal=od_journal,
                date=fiscal_year.end_date,
                reference=f"Amortization {asset.name} {fiscal_year.end_date.year}",
                fiscal_year=fiscal_year,
                status='DRAFT'
            )

            JournalEntryLine.objects.create(
                tenant=tenant,
                entry=entry,
                account=depreciation_expense_account,
                label=f"Dotation {asset.name}",
                debit=annual_amount,
                credit=0
            )

            JournalEntryLine.objects.create(
                tenant=tenant,
                entry=entry,
                account=accumulated_depreciation_account,
                label=f"Amortissement {asset.name}",
                debit=0,
                credit=annual_amount
            )

            posted_entry = LedgerService.post_entry(entry.id)

            AmortizationEntry.objects.create(
                tenant=tenant,
                asset=asset,
                fiscal_year=fiscal_year,
                amount=annual_amount,
                journal_entry=posted_entry
            )
            generated_count += 1

        return generated_count
