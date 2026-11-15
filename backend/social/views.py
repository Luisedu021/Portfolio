"""
API do pipeline de posts. Tudo exige o cabeçalho `Authorization: Bearer <SOCIAL_API_TOKEN>`.

- GET  /api/social/posts/            histórico recente (o pipeline usa para não repetir tema e achar pedidos de ajuste)
- POST /api/social/posts/            cria um post "aguardando" (multipart, arquivos em `slides`), ou refaz um com `post_id`
- POST /api/social/publish/          publica o aprovado cujo horário chegou (chamado pelo GitHub Actions)
"""

import hmac
import io
import logging

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import JsonResponse
from django.utils.dateparse import parse_datetime
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from PIL import Image

from . import instagram
from .models import Post, Slide
from .notifications import notify_new_post

logger = logging.getLogger('portfolio')


def authorized(request):
    expected = settings.SOCIAL_API_TOKEN
    given = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    return bool(expected) and hmac.compare_digest(given, expected)


def require_token(view):
    def wrapper(request, *args, **kwargs):
        if not settings.SOCIAL_API_TOKEN:
            return JsonResponse({'error': 'SOCIAL_API_TOKEN não configurado no servidor.'}, status=503)
        if not authorized(request):
            return JsonResponse({'error': 'Token inválido.'}, status=401)
        return view(request, *args, **kwargs)

    return wrapper


def serialize(post):
    return {
        'id': post.pk,
        'title': post.title,
        'pillar': post.pillar,
        'topic': post.topic,
        'status': post.status,
        'revision': post.revision,
        'feedback': post.feedback,
        'caption': post.caption,
        'scheduled_for': post.scheduled_for.isoformat() if post.scheduled_for else None,
        'created_at': post.created_at.isoformat(),
        'published_at': post.published_at.isoformat() if post.published_at else None,
        'permalink': post.permalink,
    }


def to_jpeg(upload):
    """O Instagram só aceita JPEG oficialmente: qualquer imagem enviada é convertida aqui."""
    image = Image.open(upload)
    image = image.convert('RGB')
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=92, optimize=True)
    return buffer.getvalue()


@csrf_exempt
@require_http_methods(['GET', 'POST'])
@require_token
def posts(request):
    if request.method == 'GET':
        queryset = Post.objects.all()
        if request.GET.get('status'):
            queryset = queryset.filter(status=request.GET['status'])
        limit = min(int(request.GET.get('limit', 30)), 100)
        return JsonResponse({'posts': [serialize(post) for post in queryset[:limit]]})

    data, files = request.POST, request.FILES.getlist('slides')
    errors = {field: 'Obrigatório.' for field in ('title', 'caption') if not data.get(field, '').strip()}
    if not files:
        errors['slides'] = 'Envie ao menos 1 imagem.'
    elif len(files) > instagram.MAX_SLIDES:
        errors['slides'] = f'Máximo de {instagram.MAX_SLIDES} imagens.'
    if len(data.get('caption', '')) > instagram.MAX_CAPTION:
        errors['caption'] = f'Máximo de {instagram.MAX_CAPTION} caracteres.'
    if data.get('pillar') and data['pillar'] not in Post.Pillar.values:
        errors['pillar'] = f'Use um de: {", ".join(Post.Pillar.values)}.'
    scheduled_for = parse_datetime(data['scheduled_for']) if data.get('scheduled_for') else None
    if data.get('scheduled_for') and not scheduled_for:
        errors['scheduled_for'] = 'Data inválida (use ISO 8601, ex.: 2026-11-16T12:00:00-03:00).'
    try:
        images = [to_jpeg(file) for file in files]
    except Exception:  # Pillow levanta vários tipos para arquivo inválido
        errors['slides'] = 'Alguma imagem não pôde ser lida.'
    if errors:
        return JsonResponse({'errors': errors}, status=400)

    with transaction.atomic():
        if data.get('post_id'):
            post = Post.objects.filter(pk=data['post_id']).first()
            if not post:
                return JsonResponse({'errors': {'post_id': 'Post não encontrado.'}}, status=404)
            post.slides.all().delete()
            post.revision += 1
            post.feedback = ''
        else:
            post = Post()
        post.title = data['title'].strip()[:160]
        post.pillar = data.get('pillar') or Post.Pillar.EDUCATE
        post.topic = data.get('topic', '')[:200]
        post.caption = data['caption'].strip()
        post.sources = data.get('sources', '')
        post.review_notes = data.get('review_notes', '')
        post.scheduled_for = scheduled_for
        post.status = Post.Status.PENDING
        post.publish_error = ''
        post.save()
        base = slugify(post.title)[:40] or 'post'
        for index, content in enumerate(images, start=1):
            slide = Slide(post=post, order=index)
            slide.image.save(f'{base}-v{post.revision}-{index:02d}.jpg', ContentFile(content), save=True)

    try:
        notify_new_post(post)
    except Exception as error:  # o aviso nunca impede o post de entrar na fila
        logger.warning('Aviso do post %s não enviado: %s', post.pk, error)
    return JsonResponse(serialize(post), status=201)


@csrf_exempt
@require_http_methods(['POST'])
@require_token
def publish(request):
    results = instagram.publish_due(limit=1)
    return JsonResponse({
        'published': [serialize(post) for post, ok in results if ok],
        'failed': [{**serialize(post), 'error': post.publish_error} for post, ok in results if not ok],
    })
