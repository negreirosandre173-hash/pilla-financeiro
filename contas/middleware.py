from django.shortcuts import redirect
from django.urls import reverse

class AssinaturaObrigatoriaMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Caminhos públicos ou de pagamento que não devem ser bloqueados
        caminhos_livres = [
            reverse('login'),
            reverse('cadastro'),
            reverse('politica_privacidade'),  # <--- LIBERA A POLÍTICA DE PRIVACIDADE
            reverse('verificar_email'),
            reverse('checkout_pix'),
            reverse('verificar_pagamento'),
            reverse('webhook_mercadopago'),
            '/admin/',
            '/senha/',
        ]


        if request.user.is_authenticated:
            path = request.path
            eh_livre = any(path.startswith(url) for url in caminhos_livres) or path == reverse('logout')

            if not eh_livre:
                if not request.user.email_verificado and not request.user.is_superuser:
                    return redirect('verificar_email')
                if not request.user.tem_acesso_liberado():
                    return redirect('checkout_pix')

        return self.get_response(request)
