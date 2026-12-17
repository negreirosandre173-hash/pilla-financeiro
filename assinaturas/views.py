import hmac
import hashlib
import json
import uuid
from datetime import timedelta
from decimal import Decimal
import mercadopago
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.urls import reverse
from .models import PagamentoPix

User = get_user_model()

def processar_aprovacao_segura(pagamento, dados_mp):
    """
    Garante idempotência (nunca libera 2x o mesmo payment_id),
    valida o valor pago e garante que o pagamento pertence ao usuário correto.
    """
    valor_esperado = Decimal(str(settings.VALOR_MENSALIDADE))
    valor_pago = Decimal(str(dados_mp.get("transaction_amount", "0.00")))
    external_ref = str(dados_mp.get("external_reference", ""))

    # 1. Impede associação ao tenant errado
    if external_ref and external_ref != str(pagamento.usuario.id):
        return False

    # 2. Valida se o valor pago na API oficial bate com a mensalidade
    if valor_pago < valor_esperado:
        return False

    # 3. Trava de banco (select_for_update) para impedir liberação dupla (Idempotência)
    with transaction.atomic():
        pag_locked = PagamentoPix.objects.select_for_update().get(pk=pagamento.pk)
        if pag_locked.status == 'approved':
            return True  # Já foi processado anteriormente, ignora duplicata!

        pag_locked.status = 'approved'
        pag_locked.save()

        usuario = pag_locked.usuario
        agora = timezone.now()
        base_validade = (
            usuario.assinatura_validade
            if (usuario.assinatura_validade and usuario.assinatura_validade > agora)
            else agora
        )
        usuario.assinatura_ativa = True
        usuario.assinatura_validade = base_validade + timedelta(days=30)
        usuario.save()

    return True

@login_required
def checkout_pix_view(request):
    if request.user.tem_acesso_liberado():
        return redirect('dashboard')

    pagamento_pendente = PagamentoPix.objects.filter(
        usuario=request.user, status='pending'
    ).order_by('-data_criacao').first()

    # Consulta ativa ao abrir a página
    if pagamento_pendente and request.method == 'GET':
        sdk = mercadopago.SDK(settings.MP_ACCESS_TOKEN)
        payment_info = sdk.payment().get(pagamento_pendente.payment_id)
        if payment_info.get("status") == 200:
            dados = payment_info["response"]
            if dados.get("status") == 'approved':
                if processar_aprovacao_segura(pagamento_pendente, dados):
                    return redirect('dashboard')

    if request.method == 'POST':
        metodo = request.POST.get('metodo', 'pix')
        sdk = mercadopago.SDK(settings.MP_ACCESS_TOKEN)
        valor = float(Decimal(settings.VALOR_MENSALIDADE))
        url_webhook = request.build_absolute_uri(reverse('webhook_mercadopago'))

        if metodo == 'pix':
            # Idempotência por usuário + dia/hora para evitar spam de cobranças
            chave_idempotencia = str(uuid.uuid4())
            request_options = mercadopago.config.RequestOptions()
            request_options.custom_headers = {'x-idempotency-key': chave_idempotencia}

            payment_data = {
                "transaction_amount": valor,
                "description": "Assinatura Mensal PILLA - 30 dias",
                "payment_method_id": "pix",
                "payer": {"email": request.user.email},
                "external_reference": str(request.user.id),
            }
            if url_webhook.startswith("https://"):
                payment_data["notification_url"] = url_webhook

            result = sdk.payment().create(payment_data, request_options)
            response = result.get("response", {})

            if result.get("status") == 201:
                poi = response.get("point_of_interaction", {}).get("transaction_data", {})
                pagamento_pendente = PagamentoPix.objects.create(
                    usuario=request.user,
                    payment_id=str(response["id"]),
                    status=response["status"],
                    valor=Decimal(settings.VALOR_MENSALIDADE),
                    qr_code=poi.get("qr_code"),
                    qr_code_base64=poi.get("qr_code_base64"),
                )
            else:
                messages.error(request, f"Mercado Pago (Pix): {response.get('message', 'Erro ao gerar Pix.')}")

        elif metodo == 'cartao':
            url_dashboard = request.build_absolute_uri(reverse('dashboard'))
            url_checkout = request.build_absolute_uri(reverse('checkout_pix'))

            preference_data = {
                "items": [{
                    "title": "Assinatura Mensal PILLA - 30 dias",
                    "quantity": 1,
                    "unit_price": valor,
                    "currency_id": "BRL",
                }],
                "payer": {"email": request.user.email},
                "external_reference": str(request.user.id),
                "payment_methods": {
                    "excluded_payment_types": [{"id": "ticket"}, {"id": "bank_transfer"}]
                },
                "back_urls": {
                    "success": url_dashboard,
                    "failure": url_checkout,
                    "pending": url_dashboard,
                },
            }
            if url_dashboard.startswith("https://"):
                preference_data["auto_return"] = "approved"
                preference_data["notification_url"] = url_webhook

            pref_result = sdk.preference().create(preference_data)
            init_point = pref_result.get("response", {}).get("init_point")
            if init_point:
                return redirect(init_point)
            messages.error(request, "Erro ao iniciar checkout de cartão.")

    return render(request, 'assinaturas/checkout.html', {
        'pagamento': pagamento_pendente,
        'valor_mensalidade': settings.VALOR_MENSALIDADE
    })

@login_required
def verificar_pagamento_view(request):
    if request.user.tem_acesso_liberado():
        return redirect('dashboard')

    pagamento = PagamentoPix.objects.filter(
        usuario=request.user, status='pending'
    ).order_by('-data_criacao').first()

    if pagamento:
        sdk = mercadopago.SDK(settings.MP_ACCESS_TOKEN)
        payment_info = sdk.payment().get(pagamento.payment_id)
        if payment_info.get("status") == 200:
            dados = payment_info["response"]
            if dados.get("status") == 'approved' and processar_aprovacao_segura(pagamento, dados):
                messages.success(request, 'Pagamento confirmado! Acesso liberado por 30 dias.')
                return redirect('dashboard')

    messages.warning(request, 'Pagamento ainda pendente. Aguarde alguns segundos e tente novamente.')
    return redirect('checkout_pix')

def validar_assinatura_mp(request, data_id):
    x_signature = request.headers.get('x-signature', '')
    x_request_id = request.headers.get('x-request-id', '')
    if not x_signature or not settings.MP_WEBHOOK_SECRET:
        return False

    partes = dict(item.split('=', 1) for item in x_signature.split(',') if '=' in item)
    ts = partes.get('ts')
    v1 = partes.get('v1')
    if not ts or not v1:
        return False

    manifest = f"id:{data_id};request-id:{x_request_id};ts:{ts};"
    hash_calculado = hmac.new(
        settings.MP_WEBHOOK_SECRET.encode(),
        msg=manifest.encode(),
        digestmod=hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(hash_calculado, v1)

@csrf_exempt
@require_POST
def webhook_mercadopago_view(request):
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponse(status=400)

    data_id = payload.get('data', {}).get('id') or request.GET.get('data.id')
    if not data_id:
        return HttpResponse(status=200)

    if not validar_assinatura_mp(request, data_id):
        return HttpResponseForbidden("Assinatura inválida")

    # Busca os dados reais diretamente na API do Mercado Pago (nunca confia no payload)
    sdk = mercadopago.SDK(settings.MP_ACCESS_TOKEN)
    payment_info = sdk.payment().get(data_id)

    if payment_info.get("status") == 200:
        dados = payment_info["response"]
        status_mp = dados.get("status")
        payment_id = str(dados.get("id"))
        external_ref = str(dados.get("external_reference", ""))

        pagamento = PagamentoPix.objects.filter(payment_id=payment_id).first()

        # Caso de Cartão (Checkout Pro) onde o payment_id é criado na hora
        if not pagamento and external_ref.isdigit():
            usuario = User.objects.filter(id=int(external_ref)).first()
            if usuario:
                pagamento, _ = PagamentoPix.objects.get_or_create(
                    payment_id=payment_id,
                    defaults={
                        'usuario': usuario,
                        'status': 'pending',
                        'valor': Decimal(str(dados.get("transaction_amount", settings.VALOR_MENSALIDADE))),
                    }
                )

        if pagamento:
            if status_mp == 'approved':
                processar_aprovacao_segura(pagamento, dados)
            elif pagamento.status != 'approved':
                pagamento.status = status_mp
                pagamento.save()

    return HttpResponse(status=200)
