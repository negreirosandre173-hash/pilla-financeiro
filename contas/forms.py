import re
from django import forms
from django.utils import timezone
from django.contrib.auth import authenticate
from .models import Usuario
from django import forms

class CadastroForm(forms.ModelForm):
    lembrar_de_mim = forms.BooleanField(
        label='Lembrar de mim',
        required=False,
        initial=True,
        widget=forms.CheckboxInput()
    )
    email = forms.EmailField(
        label='E-mail',
        widget=forms.EmailInput(attrs={'placeholder': 'seu@email.com', 'autocomplete': 'email'})
    )
    password = forms.CharField(
        label='Senha',
        help_text='Use pelo menos 6 caracteres com letras e números.',
        widget=forms.PasswordInput(attrs={'placeholder': 'Crie sua senha', 'id': 'id_password'})
    )
    aceite_lgpd = forms.BooleanField(
        required=True,
        error_messages={'required': 'Você precisa aceitar a Política de Privacidade para criar sua conta.'}
    )

    class Meta:
        model = Usuario
        fields = ['email', 'password']

    def clean_password(self):
        password = self.cleaned_data.get('password', '')
        if len(password) < 6 or not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            raise forms.ValidationError('A senha deve ter pelo menos 6 caracteres, incluindo letras e números.')
        return password

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data['password'])
        usuario.termos_aceitos = True
        usuario.data_aceite_termos = timezone.now()
        if commit:
            usuario.save()
        return usuario


class LoginForm(forms.Form):
    email = forms.EmailField(label='E-mail')
    password = forms.CharField(label='Senha', widget=forms.PasswordInput(attrs={'id': 'id_password'}))

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')

        if email and password:
            # Passa request para o django-axes rastrear tentativas por IP e e-mail
            self.user_cache = authenticate(self.request, username=email, password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Email ou senha inválidos.")
            if not self.user_cache.is_active:
                raise forms.ValidationError("Email ou senha inválidos.")
        return self.cleaned_data

    def get_user(self):
        return self.user_cache


class NovaSenhaForm(forms.Form):
    new_password1 = forms.CharField(
        label='Nova senha',
        widget=forms.PasswordInput(attrs={'placeholder': 'Crie sua nova senha', 'id': 'id_new_password1'})
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_new_password1(self):
        password = self.cleaned_data.get('new_password1', '')
        if len(password) < 6 or not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            raise forms.ValidationError('A senha deve ter pelo menos 6 caracteres, incluindo letras e números.')
        return password

    def save(self, commit=True):
        self.user.set_password(self.cleaned_data['new_password1'])
        if commit:
            self.user.save()
        return self.user


class LoginForm(forms.Form):
    email = forms.EmailField(label='E-mail')
    password = forms.CharField(label='Senha', widget=forms.PasswordInput)
    lembrar_de_mim = forms.BooleanField(
        label='Lembrar de mim',
        required=False,
        initial=True,
        widget=forms.CheckboxInput()
    )