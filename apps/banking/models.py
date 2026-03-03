from django.db import models
from apps.tenants.models import Tenant, TenantManager

class BankAccount(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='bank_accounts')
    number = models.CharField(max_length=50)
    bank_name = models.CharField(max_length=255)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    objects = TenantManager()

    def __str__(self):
        return f"{self.bank_name} - {self.number}"

class BankTransaction(models.Model):
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    date = models.DateField()
    reference = models.CharField(max_length=255)
    reconciled_with = models.ForeignKey('ledger.JournalEntryLine', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.date} - {self.reference} - {self.amount}"
