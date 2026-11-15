"""Avisos por e-mail do pipeline de posts (mesma configuração do formulário: NOTIFY_EMAIL + Resend ou SMTP)."""

from django.conf import settings
from django.core.mail import send_mail
from django.utils.html import escape

from portfolio.notifications import RESEND_URL, post_json


def send(subject, text, html):
    if not settings.NOTIFY_EMAIL:
        return False
    if settings.RESEND_API_KEY:
        return post_json(RESEND_URL, {
            'from': settings.DEFAULT_FROM_EMAIL, 'to': [settings.NOTIFY_EMAIL],
            'subject': subject, 'text': text, 'html': html,
        }, settings.RESEND_API_KEY)
    send_mail(subject, text, settings.DEFAULT_FROM_EMAIL, [settings.NOTIFY_EMAIL], html_message=html)
    return True


def admin_link(post):
    return f'{settings.PUBLIC_URL}/admin/social/post/{post.pk}/change/' if settings.PUBLIC_URL else ''


def notify_new_post(post):
    link = admin_link(post)
    subject = f'Post para aprovar: {post.title}' + (f' (versão {post.revision})' if post.revision > 1 else '')
    first = post.slides.first()
    cover = f'<p><img src="{escape(first.image.url)}" width="270" style="border-radius:12px" /></p>' if first else ''
    html = (
        f'<p>Tem um post novo esperando sua aprovação.</p><h2>{escape(post.title)}</h2>{cover}'
        f'<p style="white-space:pre-line">{escape(post.caption[:600])}</p>'
        + (f'<p><a href="{link}">Abrir no painel para aprovar</a></p>' if link else '')
    )
    text = f'Post novo esperando aprovação: {post.title}\n\n{post.caption[:600]}\n\n{link}'
    return send(subject, text, html)
