from django.db import models
from apps.tenants.models import Tenant, TenantManager
from apps.accounts.models import Account

class VATRate(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='vat_rates')
    rate = models.DecimalField(max_digits=5, decimal_places=2)  # e.g., 20.00
    account_collected = models.ForeignKey(Account, on_delete=models.RESTRICT, related_name='vat_collected_rates')
    account_deductible = models.ForeignKey(Account, on_delete=models.RESTRICT, related_name='vat_deductible_rates')

    objects = TenantManager()

    def __str__(self):
        return f"{self.rate}%"
