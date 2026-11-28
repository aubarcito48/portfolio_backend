"""Container settings supplied through environment variables, not secret files."""
import os
import re

from django.core.exceptions import ImproperlyConfigured
from django.db.backends.signals import connection_created
from psycopg import sql

from .settings import *  # noqa: F403


def docker_bool(name, default=False):
    value = os.getenv(name, str(default)).strip().lower()
    if value not in {'true', 'false'}:
        raise ImproperlyConfigured(f'{name} debe ser True o False.')
    return value == 'true'


SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = docker_bool('DJANGO_COOKIE_SECURE')
SECURE_PROXY_SSL_HEADER = (
    ('HTTP_X_FORWARDED_PROTO', 'https') if docker_bool('DJANGO_TRUST_PROXY_HTTPS') else None
)
SECURE_SSL_REDIRECT = docker_bool('DJANGO_SECURE_SSL_REDIRECT')
SECURE_REDIRECT_EXEMPT = [r'^health/$']

_sslmode = os.getenv('POSTGRES_SSLMODE', 'require')
if _sslmode not in {'disable', 'prefer', 'require', 'verify-ca', 'verify-full'}:
    raise ImproperlyConfigured('POSTGRES_SSLMODE inválido.')
DATABASES['default']['OPTIONS']['sslmode'] = _sslmode  # noqa: F405
if os.getenv('POSTGRES_SSLROOTCERT'):
    DATABASES['default']['OPTIONS']['sslrootcert'] = os.environ['POSTGRES_SSLROOTCERT']  # noqa: F405
DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True  # noqa: F405

_schema = os.getenv('POSTGRES_SCHEMA', 'public')
if not re.fullmatch(r'[a-z_][a-z0-9_]{0,62}', _schema):
    raise ImproperlyConfigured('POSTGRES_SCHEMA debe ser un identificador simple en minúsculas.')


def select_docker_schema(sender, connection, **kwargs):
    with connection.cursor() as cursor:
        cursor.execute(sql.SQL('SET search_path TO {}, pg_catalog').format(sql.Identifier(_schema)))


connection_created.connect(select_docker_schema, weak=False, dispatch_uid='portfolio_docker_schema')
