from django.db import models
from django.conf import settings

class PagamentoPix(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('approved', 'Aprovado'),
        ('rejected', 'Rejeitado'),
        ('cancelled', 'Cancelado'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pagamentos')
    payment_id = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    valor = models.DecimalField(max_digits=8, decimal_places=2)
    qr_code = models.TextField(blank=True, null=True)  # Código Copia e Cola
    qr_code_base64 = models.TextField(blank=True, null=True)  # Imagem QR Code
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_expiracao = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.usuario.email} - {self.payment_id} ({self.status})"


