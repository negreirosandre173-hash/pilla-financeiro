from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import NovaSenhaForm

urlpatterns = [
    path('cadastro/', views.cadastro_view, name='cadastro'),
    path('verificar-email/', views.verificar_email_view, name='verificar_email'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Recuperação de senha nativa do Django
    path('senha/recuperar/', auth_views.PasswordResetView.as_view(template_name='contas/password_reset.html'), name='password_reset'),
    path('senha/recuperar/enviado/', auth_views.PasswordResetDoneView.as_view(template_name='contas/password_reset_done.html'), name='password_reset_done'),
    path(
        'senha/confirmar/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='contas/password_reset_confirm.html',
            form_class=NovaSenhaForm
        ),
        name='password_reset_confirm'
    ),
    path('senha/concluido/', auth_views.PasswordResetCompleteView.as_view(template_name='contas/password_reset_complete.html'), name='password_reset_complete'),
    path('privacidade/', views.politica_privacidade_view, name='politica_privacidade'),

]
