"""
Conversa com a API de posts do painel (backend/social/). Só usa a biblioteca padrão do Python.

  python social/pipeline/api.py historico          últimos 30 posts (para não repetir tema)
  python social/pipeline/api.py ajustes            posts em que você pediu ajuste, com o seu pedido
  python social/pipeline/api.py enviar <pasta>     manda post.json + slide-*.png para a fila de aprovação

Configuração em social/pipeline/.env (veja .env.example): SOCIAL_API_URL e SOCIAL_API_TOKEN.
"""

import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ('title', 'pillar', 'topic', 'caption', 'review_notes', 'scheduled_for', 'post_id')


def config():
    values = {}
    env = HERE / '.env'
    if env.exists():
        for line in env.read_text(encoding='utf-8').splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                key, value = line.split('=', 1)
                values[key.strip()] = value.strip()
    missing = [key for key in ('SOCIAL_API_URL', 'SOCIAL_API_TOKEN') if not values.get(key)]
    if missing:
        sys.exit(f'Falta {", ".join(missing)} em {env}')
    return values['SOCIAL_API_URL'].rstrip('/'), values['SOCIAL_API_TOKEN']


def request(method, path, body=None, content_type=None):
    base, token = config()
    headers = {'Authorization': f'Bearer {token}', 'User-Agent': 'portfolio-pipeline'}
    if content_type:
        headers['Content-Type'] = content_type
    req = urllib.request.Request(f'{base}/api/social/{path}', data=body, method=method, headers=headers)
    try:
        # Timeout longo: o Render free "dorme" e leva ~1 min para acordar.
        with urllib.request.urlopen(req, timeout=150) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        sys.exit(f'Erro {error.code} da API: {error.read().decode(errors="replace")[:800]}')


def multipart(fields, files):
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    for name, path in files:
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{path.name}"\r\n'
            f'Content-Type: image/png\r\n\r\n'.encode() + path.read_bytes() + b'\r\n'
        )
    parts.append(f'--{boundary}--\r\n'.encode())
    return b''.join(parts), f'multipart/form-data; boundary={boundary}'


def summary(post):
    keys = ('id', 'status', 'title', 'pillar', 'topic', 'created_at', 'published_at', 'feedback')
    return {key: post[key] for key in keys if post.get(key)}


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    command = argv[1] if len(argv) > 1 else ''
    if command == 'historico':
        print(json.dumps([summary(p) for p in request('GET', 'posts/?limit=30')['posts']], ensure_ascii=False, indent=1))
    elif command == 'ajustes':
        print(json.dumps(request('GET', 'posts/?status=ajuste')['posts'], ensure_ascii=False, indent=1))
    elif command == 'enviar' and len(argv) > 2:
        folder = Path(argv[2])
        post = json.loads((folder / 'post.json').read_text(encoding='utf-8'))
        slides = sorted(folder.glob('slide-*.png'))
        if len(slides) != len(post['slides']):
            sys.exit(f'{len(post["slides"])} slides no post.json, mas {len(slides)} PNGs na pasta: rode o render.sh.')
        fields = {key: post[key] for key in FIELDS if post.get(key) not in (None, '')}
        fields['sources'] = '\n'.join(post.get('sources', []))
        body, content_type = multipart(fields, [('slides', path) for path in slides])
        result = request('POST', 'posts/', body, content_type)
        (folder / 'enviado.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'Na fila de aprovação: post {result["id"]} (versão {result["revision"]}) · {result["title"]}')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
