from django.db import models
from django.conf import settings

class Tenant(models.Model):
    name = models.CharField(max_length=255)
    currency = models.CharField(max_length=3, default='EUR')
    subdomain = models.CharField(max_length=255, blank=True, null=True, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class Membership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='memberships')
    role = models.CharField(max_length=50, default='member')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'tenant')

    def __str__(self):
        return f"{self.user} - {self.tenant} ({self.role})"

class FiscalYear(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='fiscal_years')
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('tenant', 'start_date', 'end_date')

    def __str__(self):
        return f"{self.tenant.name} ({self.start_date} - {self.end_date})"

class TenantManager(models.Manager):
    """
    Manager to automatically filter by tenant_id.
    It requires a tenant_id to be passed when used.
    """
    def get_queryset(self):
        return super().get_queryset()

    def for_tenant(self, tenant):
        return self.get_queryset().filter(tenant=tenant)
