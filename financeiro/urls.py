from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('custos-fixos/', views.configurar_custos_fixos_view, name='configurar_custos_fixos'),
    path('novo-lancamento/', views.novo_lancamento_view, name='novo_lancamento'),
    path('editar-lancamento/<int:pk>/', views.editar_lancamento_view, name='editar_lancamento'),
    path('metas/', views.metas_view, name='metas'),
]
