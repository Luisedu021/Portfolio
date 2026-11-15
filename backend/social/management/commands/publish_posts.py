from django.core.management.base import BaseCommand

from social.instagram import publish_due


class Command(BaseCommand):
    help = 'Publica no Instagram os posts aprovados cujo horário chegou (o mesmo que POST /api/social/publish/).'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=1)

    def handle(self, *args, limit, **options):
        results = publish_due(limit=limit)
        if not results:
            self.stdout.write('Nenhum post aprovado para agora.')
        for post, ok in results:
            self.stdout.write(f'{"OK" if ok else "ERRO"} · {post.title} · {post.permalink or post.publish_error}')
