from pathlib import Path
from decouple import config
import os
import dj_database_url


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-sua-chave-local-aqui')
DEBUG = config('DEBUG', default=True, cast=bool)

ALLOWED_HOSTS = [
    'localhost',
    '127.0.0.1',
    '.onrender.com',
    'pilladrive.com.br',
    'www.pilladrive.com.br',
]


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Terceiros
    'axes',
    # Apps do PILLA
    'contas',
    'core',
    'financeiro',
    'assinaturas',
    'anymail',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

AUTH_USER_MODEL = 'contas.Usuario'


# Banco PostgreSQL
DATABASES = {
    'default': dj_database_url.config(
        default=f"postgres://{config('DB_USER', default='postgres')}:{config('DB_PASSWORD', default='')}@{config('DB_HOST', default='localhost')}:{config('DB_PORT', default='5432')}/{config('DB_NAME', default='pilla')}",
        conn_max_age=600,
        conn_health_checks=True,
    )
}


# Hash Forte de Senha (Argon2 prioritário)
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
]

# Política Mínima de Senha (mínimo 8 caracteres, bloqueia iguais ao email/comuns)
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Backends de Autenticação (Axes + Padrão)
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# Configuração do Bloqueio de Força Bruta (5 tentativas -> 15 min de bloqueio)
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 0.25  # 0.25 horas = 15 minutos
AXES_LOCKOUT_PARAMETERS = ['ip_address', 'username'] # username mapeia para o email no login
AXES_RESET_ON_SUCCESS = True

# Segurança de Sessão e Cookies
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG

CSRF_TRUSTED_ORIGINS = [
    'https://*.onrender.com',
    'https://pilladrive.com.br',
    'https://pilladrive.com.br',
]


SESSION_COOKIE_AGE = 1800  # Expira após 1 hora de inatividade
SESSION_SAVE_EVERY_REQUEST = True  # Renova o tempo enquanto o usuário estiver ativo
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True      # Use False apenas em localhost sem HTTPS
SESSION_COOKIE_SAMESITE = 'Lax'

# Em produção (quando DEBUG=False), ativa HTTPS obrigatório automaticamente
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


MP_ACCESS_TOKEN = config('MP_ACCESS_TOKEN', default='')
MP_WEBHOOK_SECRET = config('MP_WEBHOOK_SECRET', default='')
VALOR_MENSALIDADE = config('VALOR_MENSALIDADE', default='11.90')

EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
EMAIL_HOST = config('EMAIL_HOST', default='https://brevo.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="pillasuporte@gmail.com").strip()
ANYMAIL = {
    "BREVO_API_KEY": config("BREVO_API_KEY", default="").strip(),
}



LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware', 
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'contas.middleware.AssinaturaObrigatoriaMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'axes.middleware.AxesMiddleware',
]

STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')


AXES_IPWARE_PROXY_COUNT = 1
AXES_IPWARE_META_PRECEDENCE_ORDER = ['HTTP_X_FORWARDED_FOR', 'REMOTE_ADDR']


CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'pilla_cache_table',
    }
}


STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}