from django.db import models
from apps.tenants.models import Tenant, TenantManager

class Account(models.Model):
    ACCOUNT_CLASSES = (
        ('1', 'Comptes de capitaux'),
        ('2', 'Comptes d\'immobilisations'),
        ('3', 'Comptes de stocks et en-cours'),
        ('4', 'Comptes de tiers'),
        ('5', 'Comptes financiers'),
        ('6', 'Comptes de charges'),
        ('7', 'Comptes de produits'),
        ('8', 'Comptes spéciaux'),
    )

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='accounts')
    number = models.CharField(max_length=20)
    label = models.CharField(max_length=255)
    pcg_class = models.CharField(max_length=1, choices=ACCOUNT_CLASSES)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
    is_postable = models.BooleanField(default=True)
    vat_applicable = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    objects = TenantManager()

    class Meta:
        unique_together = ('tenant', 'number')
        ordering = ('number',)

    def __str__(self):
        return f"{self.number} - {self.label}"

    def can_post(self):
        return self.is_postable and self.is_active and self.pcg_class != '8'
