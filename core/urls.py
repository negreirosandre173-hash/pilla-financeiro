from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
import os


ADMIN_URL = os.environ.get('ADMIN_URL', 'admin-local-pilla/').strip('/') + '/'

urlpatterns = [
    path(ADMIN_URL, admin.site.urls),
    path('', include('financeiro.urls')),
    path('conta/', include('contas.urls')),
    path('pagamento/', include('assinaturas.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')
