from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario

@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    model = Usuario
    list_display = ('email', 'nome', 'email_verificado', 'assinatura_ativa', 'is_staff')
    list_filter = ('email_verificado', 'assinatura_ativa', 'is_staff')
    search_fields = ('email', 'nome', 'telefone')
    ordering = ('email',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Informações Pessoais', {'fields': ('nome', 'telefone')}),
        ('Status da Conta', {'fields': ('email_verificado', 'assinatura_ativa', 'assinatura_expira_em')}),
        ('Permissões', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'nome', 'password1', 'password2', 'is_staff', 'is_active')}
        ),
    )
