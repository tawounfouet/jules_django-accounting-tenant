from django.db import models
from apps.tenants.models import Tenant, TenantManager

class Journal(models.Model):
    JOURNAL_TYPES = (
        ('VTE', 'Ventes'),
        ('ACH', 'Achats'),
        ('BQ', 'Banque'),
        ('CA', 'Caisse'),
        ('OD', 'Opérations Diverses'),
    )

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='journals')
    code = models.CharField(max_length=10)
    name = models.CharField(max_length=255)
    journal_type = models.CharField(max_length=5, choices=JOURNAL_TYPES)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        unique_together = ('tenant', 'code')
        ordering = ('code',)

    def __str__(self):
        return f"{self.code} - {self.name}"

class JournalSequence(models.Model):
    """
    To generate sequential numbers per journal, year, and tenant.
    e.g., VTE-2026-T001-000045
    """
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    journal = models.ForeignKey(Journal, on_delete=models.CASCADE)
    year = models.IntegerField()
    last_sequence = models.IntegerField(default=0)

    objects = TenantManager()

    class Meta:
        unique_together = ('tenant', 'journal', 'year')

    def __str__(self):
        return f"{self.journal.code} - {self.year} - {self.last_sequence}"
