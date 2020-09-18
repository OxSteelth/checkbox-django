from django.db import models

# Create your models here.

class IcpQuery(models.Model):
    
    icp_identifier = models.CharField(max_length=15)
    
    class Meta:
        verbose_name_plural = "Produce ICP list [PR-010]"

    def __str__(self):
        return self.icp_identifier
