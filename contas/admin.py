from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario

@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ['email']
    list_display = ['email', 'telefone', 'email_verificado', 'assinatura_ativa', 'assinatura_validade', 'is_staff']
    list_filter = ['assinatura_ativa', 'email_verificado', 'is_staff', 'is_active']
    search_fields = ['email', 'telefone']

    fieldsets = (
        ('Credenciais', {'fields': ('email', 'password')}),
        ('Contato', {'fields': ('telefone',)}),
        ('Assinatura e Verificação', {'fields': ('email_verificado', 'codigo_verificacao', 'assinatura_ativa', 'assinatura_validade')}),
        ('Permissões', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Datas Importantes', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'telefone', 'password1', 'password2', 'assinatura_ativa', 'assinatura_validade'),
        }),
    )
