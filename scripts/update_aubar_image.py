"""Update only the published Aubar image in Supabase public; dry run by default."""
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
from portfolio.management.commands.load_aubar_bot import PROJECT

PREVIOUS = 'https://raw.githubusercontent.com/aubarcito48/aubar-bot/754c79173adb40f19819af0f213377c28940ee57/docs/images/aubar-retrato-esp32.jpg'
OLD = 'https://raw.githubusercontent.com/aubarcito48/aubar-bot/e8454ea277a1cf00a5168490accfc7d2c6310462/docs/images/kirby-ojos-semicerrados-ilustracion.png'
try:
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout='5s'")
            cursor.execute("SET LOCAL statement_timeout='15s'")
            cursor.execute('SELECT * FROM public.portfolio_proyecto WHERE slug=%s FOR UPDATE', ['aubar-bot'])
            rows = cursor.fetchall()
            if len(rows) != 1:
                raise RuntimeError('Expected exactly one Aubar Bot project.')
            columns = [column.name for column in cursor.description]
            before = dict(zip(columns, rows[0]))
            if before['repository_url'] != PROJECT['repository_url'] or before['image_url'] not in (OLD, PREVIOUS, PROJECT['image_url']):
                raise RuntimeError('Project was edited; refusing to overwrite.')
            backup = ROOT / 'backups' / ('aubar-image-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.json')
            backup.parent.mkdir(exist_ok=True)
            backup.write_text(json.dumps(before, default=str, ensure_ascii=False, indent=2), encoding='utf-8')
            cursor.execute('UPDATE public.portfolio_proyecto SET image_url=%s,image_alt=%s WHERE slug=%s',
                           [PROJECT['image_url'], PROJECT['image_alt'], 'aubar-bot'])
            if cursor.rowcount != 1:
                raise RuntimeError('Unexpected affected row count.')
            cursor.execute('SELECT * FROM public.portfolio_proyecto WHERE slug=%s', ['aubar-bot'])
            after = dict(zip(columns, cursor.fetchone()))
            changed = [key for key in before if before[key] != after[key]]
            if set(changed) - {'image_url', 'image_alt'}:
                raise RuntimeError('Unrelated project fields changed; rolling back.')
            if not args.apply:
                transaction.set_rollback(True)
    print(json.dumps({'schema': 'public', 'slug': 'aubar-bot', 'applied': args.apply, 'changedFields': changed, 'backup': str(backup.relative_to(ROOT))}))
except Exception as error:
    print(json.dumps({'applied': False, 'errorType': type(error).__name__}))
    sys.exit(1)
