"""Generate local Compose secrets without replacing existing configuration."""
from pathlib import Path
import secrets
import base64
p = Path(__file__).resolve().parent.parent / '.env'
if p.exists():
    raise SystemExit('Existing .env preserved; remove it manually only if regeneration is intended.')
p.write_text('\n'.join([
    'DJANGO_SECRET_KEY=' + secrets.token_urlsafe(48),
    'JWT_SECRET=' + secrets.token_urlsafe(48),
    'CRON_SECRET_KEY=' + secrets.token_urlsafe(48),
    'ENCRYPTION_KEY=' + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
]) + '\n', encoding='utf-8')
print('Created local .env. Run docker compose up --build.')
