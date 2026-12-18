"""Generate project-local development secrets, never replace an existing .env."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
(root / '.local/keys').mkdir(parents=True, exist_ok=True)
env = root / '.env'
if env.exists():
    print('Existing .env preserved.')
else:
    pwd = secrets.token_urlsafe(32)
    env.write_text(f'ZKP_DB_PASSWORD={pwd}\nDATABASE_URL=postgresql+psycopg://zkp_new_owner:{pwd}@127.0.0.1:15440/zkp_ecommerce_new\nKEY_PASSPHRASE={secrets.token_urlsafe(48)}\nDELIVERY_KEY={secrets.token_hex(32)}\nDEMO_PASSWORD={secrets.token_urlsafe(18)}\nAPP_ORIGIN=http://localhost:5179\n', encoding='utf-8')
    print('Created .env with random local credentials (not printed).')
if 'VERIFIER_DATABASE_URL=' not in env.read_text():
    with env.open('a',encoding='utf-8') as f:f.write(f'VERIFIER_DATABASE_URL=postgresql+psycopg://zkp_new_verifier:{secrets.token_urlsafe(32)}@127.0.0.1:15440/zkp_ecommerce_new\n')
