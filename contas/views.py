import random
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
from .forms import CadastroForm, LoginForm
from django.contrib.auth import logout
from django.shortcuts import redirect

def cadastro_view(request):
    if request.method == 'POST':
        form = CadastroForm(request.POST)
        if form.is_valid():
            usuario = form.save(commit=False)
            codigo = f"{random.randint(100000, 999999)}"
            usuario.codigo_verificacao = codigo
            usuario.save()

            send_mail(
                subject='PILLA - Código de Verificação',
                message=f'Seu código de verificação é: {codigo}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                fail_silently=False, # Mostra o erro na tela se algo na Brevo estiver errado
                )

            login(request, usuario, backend='django.contrib.auth.backends.ModelBackend')
            request.session.set_expiry(1209600)
            return redirect('verificar_email')
    else:
        form = CadastroForm()
    return render(request, 'contas/cadastro.html', {'form': form})

@login_required
def verificar_email_view(request):
    if request.user.email_verificado:
        return redirect('dashboard')

    if request.method == 'POST':
        codigo_digitado = request.POST.get('codigo', '').strip()
        if codigo_digitado and codigo_digitado == request.user.codigo_verificacao:
            request.user.email_verificado = True
            request.user.codigo_verificacao = None
            request.user.save()
            return redirect('checkout_pix')
        messages.error(request, 'Código inválido. Verifique seu e-mail.')

    return render(request, 'contas/verificar_email.html')

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            lembrar = form.cleaned_data['lembrar_de_mim']

            # Passamos o request para o django-axes monitorar tentativas
            user = authenticate(request, username=email, password=password)

            if user is not None:
                login(request, user)
                
                if lembrar:
                    # Mantém logado por 15 dias (em segundos)
                    request.session.set_expiry(1209600) 
                else:
                    # Expira assim que fechar o navegador (ou use ex: 1800 para 30 min)
                    request.session.set_expiry(0)
                    
                return redirect('dashboard')
            else:
                # Mensagem genérica conforme sua regra de segurança
                form.add_error(None, 'E-mail ou senha inválidos.')
    else:
        form = LoginForm()

    return render(request, 'contas/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')