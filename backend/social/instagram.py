"""
Publicação no Instagram pela API com Login do Instagram (graph.instagram.com).

Fluxo de um carrossel: 1 contêiner por imagem (is_carousel_item) → contêiner CAROUSEL com os filhos e a
legenda → espera o status FINISHED → media_publish. Com 1 imagem só, vira um post simples.
O Instagram baixa as imagens pela URL, então elas precisam estar num endereço público (R2 em produção).
"""

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import InstagramAccount, Post

logger = logging.getLogger('portfolio')

MAX_CAPTION = 2200
MAX_SLIDES = 10
# Renova o token quando faltar menos que isso para expirar (o token de longa duração vale 60 dias).
REFRESH_WINDOW = timedelta(days=15)


class InstagramError(RuntimeError):
    pass


def api_url(path):
    return f'https://graph.instagram.com/{settings.INSTAGRAM_API_VERSION}/{path.lstrip("/")}'


def call(method, url, params):
    """GET/POST com parâmetros de formulário. Erros da API viram InstagramError com a mensagem deles."""
    data = urllib.parse.urlencode(params).encode()
    if method == 'GET':
        request = urllib.request.Request(f'{url}?{data.decode()}', headers={'User-Agent': 'portfolio-api'})
    else:
        request = urllib.request.Request(url, data=data, method='POST', headers={'User-Agent': 'portfolio-api'})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        body = error.read().decode(errors='replace')
        try:
            message = json.loads(body)['error']['message']
        except (ValueError, KeyError, TypeError):
            message = body[:500]
        raise InstagramError(f'{error.code}: {message}') from error


def get_account():
    """A conta salva no banco; na primeira vez, criada a partir do INSTAGRAM_ACCESS_TOKEN do .env."""
    account = InstagramAccount.objects.first()
    if account:
        return account
    if not settings.INSTAGRAM_ACCESS_TOKEN:
        raise InstagramError('Instagram não configurado: defina INSTAGRAM_ACCESS_TOKEN no ambiente.')
    me = call('GET', api_url('me'), {'fields': 'user_id,username', 'access_token': settings.INSTAGRAM_ACCESS_TOKEN})
    return InstagramAccount.objects.create(
        user_id=settings.INSTAGRAM_USER_ID or str(me.get('user_id') or me.get('id')),
        username=me.get('username', ''),
        access_token=settings.INSTAGRAM_ACCESS_TOKEN,
        # Sem a data real, supõe-se um token recém-gerado (60 dias).
        expires_at=timezone.now() + timedelta(days=60),
    )


def refresh_token_if_needed(account):
    """Troca o token por um novo de 60 dias quando estiver perto de expirar. Falha aqui não impede publicar."""
    if account.expires_at and account.expires_at - timezone.now() > REFRESH_WINDOW:
        return account
    try:
        data = call('GET', 'https://graph.instagram.com/refresh_access_token', {
            'grant_type': 'ig_refresh_token', 'access_token': account.access_token,
        })
    except InstagramError as error:
        logger.warning('Não foi possível renovar o token do Instagram: %s', error)
        return account
    account.access_token = data['access_token']
    account.expires_at = timezone.now() + timedelta(seconds=int(data.get('expires_in', 60 * 86400)))
    account.refreshed_at = timezone.now()
    account.save()
    return account


def public_url(image):
    url = image.url
    if url.startswith('/'):
        url = f'{settings.PUBLIC_URL}{url}'
    if not url.startswith('https://'):
        raise InstagramError(
            f'A imagem precisa de uma URL pública com https (veio "{url}"). Configure o R2 (R2_*) no servidor.'
        )
    return url


def wait_until_ready(container_id, token, attempts=15, delay=2):
    for _ in range(attempts):
        status = call('GET', api_url(container_id), {'fields': 'status_code', 'access_token': token}).get('status_code')
        if status == 'FINISHED':
            return
        if status in ('ERROR', 'EXPIRED'):
            raise InstagramError(f'O Instagram recusou o conteúdo (status {status}).')
        time.sleep(delay)
    raise InstagramError('O Instagram demorou demais para processar as imagens. Tente publicar de novo.')


def publish(post):
    """Publica o post e grava o resultado nele (publicado ou erro). Retorna True se publicou."""
    slides = list(post.slides.all())
    try:
        if not slides:
            raise InstagramError('O post não tem slides.')
        if len(slides) > MAX_SLIDES:
            raise InstagramError(f'O Instagram aceita até {MAX_SLIDES} imagens por carrossel ({len(slides)} enviadas).')
        if len(post.caption) > MAX_CAPTION:
            raise InstagramError(f'Legenda com {len(post.caption)} caracteres (máximo {MAX_CAPTION}).')

        account = refresh_token_if_needed(get_account())
        token, user = account.access_token, account.user_id
        urls = [public_url(slide.image) for slide in slides]

        if len(urls) == 1:
            container = call('POST', api_url(f'{user}/media'), {
                'image_url': urls[0], 'caption': post.caption, 'access_token': token,
            })['id']
        else:
            children = [
                call('POST', api_url(f'{user}/media'), {
                    'image_url': url, 'is_carousel_item': 'true', 'access_token': token,
                })['id']
                for url in urls
            ]
            for child in children:
                wait_until_ready(child, token)
            container = call('POST', api_url(f'{user}/media'), {
                'media_type': 'CAROUSEL', 'children': ','.join(children), 'caption': post.caption, 'access_token': token,
            })['id']
        wait_until_ready(container, token)

        media_id = call('POST', api_url(f'{user}/media_publish'), {'creation_id': container, 'access_token': token})['id']
        try:
            permalink = call('GET', api_url(media_id), {'fields': 'permalink', 'access_token': token}).get('permalink', '')
        except InstagramError:
            permalink = ''
    except InstagramError as error:
        logger.error('Falha ao publicar o post %s: %s', post.pk, error)
        post.status = Post.Status.FAILED
        post.publish_error = str(error)
        post.save(update_fields=['status', 'publish_error', 'updated_at'])
        return False

    post.status = Post.Status.PUBLISHED
    post.published_at = timezone.now()
    post.instagram_media_id = media_id
    post.permalink = permalink
    post.publish_error = ''
    post.save()
    return True


def publish_due(limit=1):
    """Publica até `limit` posts aprovados cujo horário chegou. Retorna a lista de (post, publicou)."""
    return [(post, publish(post)) for post in Post.due()[:limit]]
