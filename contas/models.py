from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone

class UsuarioManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('O endereço de e-mail é obrigatório.')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('email_verificado', True)
        extra_fields.setdefault('assinatura_ativa', True)
        return self.create_user(email, password, **extra_fields)

class Usuario(AbstractUser):
    username = None  # Remove o campo username padrão
    email = models.EmailField('E-mail', unique=True)
    telefone = models.CharField('Telefone/WhatsApp', max_length=20, blank=True)
    
    # Controle de Segurança e Assinatura
    email_verificado = models.BooleanField(default=False)
    codigo_verificacao = models.CharField(max_length=6, blank=True, null=True)
    assinatura_ativa = models.BooleanField(default=False)
    assinatura_validade = models.DateTimeField(null=True, blank=True)

    # Consentimento LGPD
    termos_aceitos = models.BooleanField('Aceitou a Política de Privacidade', default=False)
    data_aceite_termos = models.DateTimeField('Data do Aceite', null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UsuarioManager()

    def tem_acesso_liberado(self):
        if self.is_superuser:
            return True
        if self.assinatura_ativa and self.assinatura_validade:
            return self.assinatura_validade >= timezone.now()
        return False

    def __str__(self):
        return self.email


