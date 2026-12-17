from django.contrib import admin
from .models import PagamentoPix

@admin.register(PagamentoPix)
class PagamentoPixAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'payment_id', 'valor', 'status', 'data_criacao', 'data_expiracao']
    list_filter = ['status', 'data_criacao']
    search_fields = ['usuario__email', 'payment_id']
    readonly_fields = ['payment_id', 'qr_code', 'qr_code_base64', 'data_criacao']
