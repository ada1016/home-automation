"""Assemble a local HAOS app folder from the current PWA; never include secrets."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parent.parent
app = root / 'haos' / 'gas_reading'
for name in ('server.py', 'gas_company.py', 'requirements.txt'):
    shutil.copy2(root / name, app / name)
target = app / 'static'
if target.exists():
    shutil.rmtree(target)
shutil.copytree(root / 'static', target, ignore=shutil.ignore_patterns('.DS_Store'))
print('Prepared:', app)
