"""Update the two owner-approved project labels; roll back unless --apply is set."""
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

LABELS = {
    'pintaebook': ('Proyecto en equipo', 'Proyecto en equipo · IA'),
    'stitchweather': ('Proyecto personal', 'Proyecto personal · API e IA'),
}

try:
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute('SET LOCAL search_path TO public, pg_catalog')
            cursor.execute("SET LOCAL lock_timeout='5s'")
            cursor.execute("SET LOCAL statement_timeout='15s'")
        projects = Proyecto.objects.filter(slug__in=LABELS).order_by('pk')
        before = list(projects.select_for_update().values())
        if len(before) != len(LABELS):
            raise RuntimeError('Expected both published projects.')
        for row in before:
            if row['project_type'] not in LABELS[row['slug']] or not row['is_published']:
                raise RuntimeError('Project differs from expected content.')
        backup = ROOT / 'backups' / ('project-labels-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.json')
        backup.parent.mkdir(exist_ok=True)
        backup.write_text(json.dumps(before, default=str, ensure_ascii=False, indent=2), encoding='utf-8')
        for row in before:
            if Proyecto.objects.filter(pk=row['id'], slug=row['slug']).update(project_type=LABELS[row['slug']][1]) != 1:
                raise RuntimeError('Unexpected affected row count.')
        after = list(projects.values())
        for old, new in zip(before, after):
            if any(old[key] != new[key] for key in old if key != 'project_type'):
                raise RuntimeError('Unrelated fields changed; rolling back.')
        if not args.apply:
            transaction.set_rollback(True)
    print(json.dumps({'applied': args.apply, 'schema': 'public', 'labels': {row['slug']: row['project_type'] for row in after}}, ensure_ascii=True))
except Exception as error:
    print(json.dumps({'applied': False, 'errorType': type(error).__name__}))
    sys.exit(1)
