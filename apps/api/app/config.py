from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[3]
if (ROOT / '.env').exists():
    for line in (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines():
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1)
            os.environ.setdefault(k, v)
DATABASE_URL = os.environ['DATABASE_URL']
ORIGIN = os.environ.get('APP_ORIGIN', 'http://localhost:5179')
