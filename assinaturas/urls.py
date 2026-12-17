from django.urls import path
from . import views

urlpatterns = [
    path('assinar/', views.checkout_pix_view, name='checkout_pix'),
    path('verificar-pagamento/', views.verificar_pagamento_view, name='verificar_pagamento'),
    path('webhook/mercadopago/', views.webhook_mercadopago_view, name='webhook_mercadopago'),
]

