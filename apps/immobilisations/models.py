from django.db import models
from apps.tenants.models import Tenant, FiscalYear, TenantManager
from apps.accounts.models import Account
from apps.ledger.models import JournalEntry

class Asset(models.Model):
    AMORTIZATION_METHODS = (
        ('LINEAR', 'Linear'),
        ('DECLINING', 'Declining Balance'),
    )

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='assets')
    name = models.CharField(max_length=255)
    acquisition_date = models.DateField()
    acquisition_cost = models.DecimalField(max_digits=15, decimal_places=2)
    account = models.ForeignKey(Account, on_delete=models.RESTRICT, related_name='assets')
    amortization_method = models.CharField(max_length=20, choices=AMORTIZATION_METHODS, default='LINEAR')
    useful_life_years = models.IntegerField()
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    def __str__(self):
        return self.name

class AmortizationEntry(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='amortizations')
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='amortizations')
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.RESTRICT)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    journal_entry = models.ForeignKey(JournalEntry, null=True, blank=True, on_delete=models.SET_NULL)

    objects = TenantManager()

    class Meta:
        unique_together = ('asset', 'fiscal_year')

    def __str__(self):
        return f"{self.asset.name} - {self.fiscal_year.start_date.year}"
