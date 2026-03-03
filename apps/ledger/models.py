from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Sum

from apps.tenants.models import Tenant, FiscalYear, TenantManager
from apps.journals.models import Journal
from apps.accounts.models import Account

class JournalEntry(models.Model):
    STATUS_CHOICES = (
        ('DRAFT', 'Draft'),
        ('POSTED', 'Posted'),
        ('REVERSED', 'Reversed'),
    )

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='journal_entries')
    journal = models.ForeignKey(Journal, on_delete=models.RESTRICT, related_name='entries')
    entry_number = models.CharField(max_length=50, blank=True)
    date = models.DateField()
    reference = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.RESTRICT, related_name='entries')

    total_debit = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_credit = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TenantManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['entry_number', 'fiscal_year', 'tenant'], name='unique_entry_number_per_year_tenant')
        ]

    def __str__(self):
        return f"{self.entry_number} ({self.date})"

    def clean(self):
        if self.status != 'DRAFT' and self.total_debit != self.total_credit:
            raise ValidationError("Total debit must equal total credit to post the entry.")
        if self.fiscal_year.is_closed:
            raise ValidationError("Cannot create or modify an entry in a closed fiscal year.")

class JournalEntryLine(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines')
    account = models.ForeignKey(Account, on_delete=models.RESTRICT)
    label = models.CharField(max_length=255)
    debit = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Optional lettrage matching
    reconciliation_code = models.CharField(max_length=50, blank=True, null=True)

    objects = TenantManager()

    class Meta:
        constraints = [
            models.CheckConstraint(check=models.Q(debit__gt=0) | models.Q(credit__gt=0), name='line_must_have_amount'),
            models.CheckConstraint(check=~(models.Q(debit__gt=0) & models.Q(credit__gt=0)), name='line_cannot_have_both_debit_and_credit')
        ]

    def __str__(self):
        return f"{self.entry.entry_number} - {self.account.number} - {self.label}"

    def clean(self):
        if not self.account.can_post():
            raise ValidationError(f"Account {self.account.number} is not postable.")
        if self.entry.status != 'DRAFT':
            raise ValidationError("Cannot modify lines of an entry that is not in DRAFT status.")
