"""Refresh Aubar's description and add AI tags to the two published cards."""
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
from django.db.models import Max
from portfolio.models import Proyecto, Tecnologia
from portfolio.management.commands.load_aubar_bot import PROJECT, NEW_TECHNOLOGIES

OLD = (
    'Asistente de escritorio con ESP32-S3, avatar animado y control por voz. '
    'Desarrollado en C++ y Python, integra conversaciones con IA mediante Groq, '
    'respuestas habladas con Dora y reproducción de videos de YouTube.'
)
SLUGS = ('aubar-bot', 'stitchweather')
TAGS = ('AI', 'Machine Learning')


def snapshot():
    return {
        'projects': list(Proyecto.objects.order_by('pk').values()),
        'technologies': list(Tecnologia.objects.order_by('pk').values()),
        'relations': list(Proyecto.technologies.through.objects.order_by('pk').values()),
    }


with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute('SET LOCAL search_path TO public, pg_catalog')
        cursor.execute("SET LOCAL lock_timeout='5s'")
        cursor.execute("SET LOCAL statement_timeout='15s'")
        cursor.execute('LOCK TABLE portfolio_proyecto, portfolio_tecnologia, '
                       'portfolio_proyecto_technologies IN SHARE ROW EXCLUSIVE MODE')
    before = snapshot()
    projects = list(Proyecto.objects.filter(slug__in=SLUGS).order_by('pk'))
    if len(projects) != 2 or any(not p.is_published for p in projects):
        raise RuntimeError('Expected both published projects.')
    aubar = next(p for p in projects if p.slug == 'aubar-bot')
    if aubar.repository_url != PROJECT['repository_url'] or aubar.description not in (OLD, PROJECT['description']):
        raise RuntimeError('Aubar differs from expected content; refusing to overwrite.')
    backup = ROOT / 'backups' / ('ai-project-cards-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    backup.parent.mkdir(exist_ok=True)
    backup.write_text(json.dumps(before, default=str, ensure_ascii=False, indent=2), encoding='utf-8')
    tags = []
    next_order = (Tecnologia.objects.aggregate(last=Max('order'))['last'] or 0) + 1
    for name in TAGS:
        matches = list(Tecnologia.objects.filter(name__iexact=name))
        if len(matches) > 1 or (matches and not matches[0].is_published):
            raise RuntimeError('Ambiguous or unpublished AI tag.')
        if matches:
            tag = matches[0]
        else:
            tag = Tecnologia(name=name, category='Inteligencia artificial',
                url=NEW_TECHNOLOGIES[name], order=next_order, is_published=True)
            tag.save()
            next_order += 1
        tags.append(tag)
    Proyecto.objects.filter(pk=aubar.pk).update(description=PROJECT['description'])
    for project in projects:
        project.technologies.add(*tags)
    after = snapshot()
    for old, new in zip(before['projects'], after['projects'], strict=True):
        expected = dict(old)
        if old['id'] == aubar.pk:
            expected['description'] = PROJECT['description']
        if new != expected:
            raise RuntimeError('Unexpected project change; rolling back.')
    if after['technologies'][:len(before['technologies'])] != before['technologies']:
        raise RuntimeError('Existing technology changed; rolling back.')
    existing_relations = {row['id']: row for row in before['relations']}
    for row in after['relations']:
        if row['id'] in existing_relations:
            if row != existing_relations[row['id']]:
                raise RuntimeError('Existing relation changed; rolling back.')
        elif row['proyecto_id'] not in {p.pk for p in projects} or row['tecnologia_id'] not in {t.pk for t in tags}:
            raise RuntimeError('Unexpected relation added; rolling back.')
    if not existing_relations.keys() <= {row['id'] for row in after['relations']}:
        raise RuntimeError('Existing relation removed; rolling back.')
    result = [Proyecto.objects.get(pk=p.pk).to_public_dict() for p in projects]
    if any(not set(TAGS) <= set(p['technologies']) for p in result):
        raise RuntimeError('Missing tags; rolling back.')
    if not args.apply:
        transaction.set_rollback(True)
print(json.dumps({'applied': args.apply, 'projects': result}, ensure_ascii=True))
