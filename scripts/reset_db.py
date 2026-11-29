import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django

django.setup()

from django.core.management import call_command

database = ROOT / 'db.sqlite3'
if database.exists():
    database.unlink()
    print('Удалена старая база:', database.name)
call_command('migrate', verbosity=0)
call_command('seed_demo', verbosity=0)
print('База создана заново и заполнена демо-данными')
