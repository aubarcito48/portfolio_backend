"""Update only StitchWeather's description with the owner-approved text."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--apply', action='store_true')
args = parser.parse_args()
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings_supabase'
import django
django.setup()
from django.db import connection, transaction
from portfolio.models import Proyecto
from portfolio.management.commands.load_stitchweather import PROJECT

OLD = ('Aplicación del clima con búsqueda de ciudades, geolocalización y pronóstico. '
       'Integra OpenWeather y recomendaciones con IA mediante Groq, con interfaz '
       'en español e inglés. Desarrollada con Angular, Tailwind CSS, Python y Django.')

try:
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute('SET LOCAL search_path TO public, pg_catalog')
            cursor.execute("SET LOCAL lock_timeout='5s'")
            cursor.execute("SET LOCAL statement_timeout='15s'")
        query = Proyecto.objects.filter(slug='stitchweather')
        before = query.select_for_update().values().get()
        previous = PROJECT['description'] + ' Desarrollada con Angular, Tailwind CSS, Python y Django.'
        if before['description'] not in (OLD, previous, PROJECT['description']) or before['repository_url'] != PROJECT['repository_url']:
            raise RuntimeError('Existing content differs; refusing to overwrite.')
        backup = ROOT / 'backups' / ('stitchweather-description-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.json')
        backup.parent.mkdir(exist_ok=True)
        backup.write_text(json.dumps(before, default=str, ensure_ascii=False, indent=2), encoding='utf-8')
        if query.update(description=PROJECT['description']) != 1:
            raise RuntimeError('Unexpected affected row count.')
        after = query.values().get()
        if any(before[key] != after[key] for key in before if key != 'description'):
            raise RuntimeError('Unrelated fields changed; rolling back.')
        if not args.apply:
            transaction.set_rollback(True)
    print(json.dumps({'applied': args.apply, 'schema': 'public', 'slug': 'stitchweather', 'description': after['description']}, ensure_ascii=True))
except Exception as error:
    print(json.dumps({'applied': False, 'errorType': type(error).__name__}))
    sys.exit(1)
