"""django.po va djangojs.po -> .mo. Windows da gettext dasturi bo'lmasa ham ishlaydi (compilemessages uni talab qiladi)."""

import ast
import re
import struct
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

LOCALE = Path(__file__).resolve().parents[2] / 'locale' / 'uz' / 'LC_MESSAGES'
ENTRY = re.compile(
    r'^(?:msgctxt (?P<context>(?:".*"\n)+))?'
    r'msgid (?P<one>(?:".*"\n)+)'
    r'(?:msgid_plural (?P<many>(?:".*"\n)+))?'
    r'msgstr(?:\[0\])? (?P<text>(?:".*"(?:\n|\Z))+)',
    re.M,
)


def unquote(block):
    return ''.join(ast.literal_eval(line) for line in block.strip().split('\n'))


def read_po(text):
    catalog = {}
    for match in ENTRY.finditer(text):
        key = unquote(match['one'])
        if match['context']:
            key = unquote(match['context']) + '\4' + key
        if match['many']:
            key += '\0' + unquote(match['many'])
        if key in catalog:
            raise CommandError(f'Takrorlangan matn: {key!r}')
        catalog[key] = unquote(match['text'])
    return catalog


def build_mo(catalog):
    pairs = sorted((key.encode(), value.encode()) for key, value in catalog.items())
    start = 7 * 4 + 16 * len(pairs)
    keys = b''.join(key + b'\0' for key, _ in pairs)
    table_keys, table_values = [], []
    key_at, value_at = start, start + len(keys)
    for key, value in pairs:
        table_keys += [len(key), key_at]
        table_values += [len(value), value_at]
        key_at += len(key) + 1
        value_at += len(value) + 1
    header = struct.pack(
        '<7I', 0x950412DE, 0, len(pairs), 28, 28 + 8 * len(pairs), 0, start
    )
    tables = struct.pack(f'<{4 * len(pairs)}I', *table_keys, *table_values)
    return header + tables + keys + b''.join(value + b'\0' for _, value in pairs)


class Command(BaseCommand):
    help = "Admin panelning o'zbekcha matnlarini yig'adi (locale/uz/LC_MESSAGES/*.mo)."

    def handle(self, *args, **options):
        for source in sorted(LOCALE.glob('*.po')):
            catalog = read_po(source.read_text(encoding='utf-8'))
            source.with_suffix('.mo').write_bytes(build_mo(catalog))
            self.stdout.write(f"{source.stem}: {len(catalog) - 1} ta matn yig'ildi.")
