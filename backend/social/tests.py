import io
import shutil
import tempfile
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from . import instagram
from .models import InstagramAccount, Post, Slide

MEDIA = tempfile.mkdtemp()
AUTH = {'HTTP_AUTHORIZATION': 'Bearer segredo'}


def png(color='navy'):
    buffer = io.BytesIO()
    Image.new('RGBA', (108, 135), color).save(buffer, 'PNG')
    return SimpleUploadedFile('slide.png', buffer.getvalue(), content_type='image/png')


def make_post(slides=2, **fields):
    post = Post.objects.create(title='IA no WhatsApp da loja', caption='Legenda #ia', **fields)
    for index in range(1, slides + 1):
        Slide.objects.create(post=post, order=index, image=png())
    return post


@override_settings(
    MEDIA_ROOT=MEDIA, SOCIAL_API_TOKEN='segredo', PUBLIC_URL='https://api.example.com', NOTIFY_EMAIL='',
    INSTAGRAM_ACCESS_TOKEN='tok', INSTAGRAM_USER_ID='', INSTAGRAM_API_VERSION='v23.0',
)
class SocialTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)


class ApiTests(SocialTestCase):
    def test_requires_token(self):
        self.assertEqual(self.client.get('/api/social/posts/').status_code, 401)
        self.assertEqual(self.client.get('/api/social/posts/', HTTP_AUTHORIZATION='Bearer errado').status_code, 401)
        with self.settings(SOCIAL_API_TOKEN=''):
            self.assertEqual(self.client.get('/api/social/posts/', **AUTH).status_code, 503)

    def test_creates_pending_post_with_slides_as_jpeg(self):
        response = self.client.post('/api/social/posts/', {
            'title': 'IA no WhatsApp da loja', 'caption': 'Legenda', 'pillar': 'vender',
            'sources': 'https://example.com/a', 'scheduled_for': '2026-11-16T12:00:00-03:00',
            'slides': [png('red'), png('blue')],
        }, **AUTH)
        self.assertEqual(response.status_code, 201, response.content)
        post = Post.objects.get()
        self.assertEqual(post.status, Post.Status.PENDING)
        self.assertEqual(post.pillar, 'vender')
        self.assertEqual(post.scheduled_for.hour, 15)  # 12h em Brasília = 15h UTC
        slides = list(post.slides.all())
        self.assertEqual([s.order for s in slides], [1, 2])
        self.assertTrue(slides[0].image.name.endswith('-v1-01.jpg'))
        with Image.open(slides[0].image.path) as image:
            self.assertEqual(image.format, 'JPEG')

    def test_revision_replaces_slides_and_clears_feedback(self):
        post = make_post(slides=3, status=Post.Status.CHANGES, feedback='Trocar a capa')
        response = self.client.post('/api/social/posts/', {
            'post_id': post.pk, 'title': 'Novo título', 'caption': 'Nova legenda', 'slides': [png()],
        }, **AUTH)
        self.assertEqual(response.status_code, 201)
        post.refresh_from_db()
        self.assertEqual((post.status, post.revision, post.feedback, post.slides.count()), ('aguardando', 2, '', 1))

    def test_rejects_invalid_payload(self):
        response = self.client.post('/api/social/posts/', {'title': '', 'caption': 'x' * 2201, 'pillar': 'outro'}, **AUTH)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()['errors']), {'title', 'caption', 'pillar', 'slides'})
        self.assertFalse(Post.objects.exists())

    def test_lists_posts_filtered_by_status(self):
        make_post(status=Post.Status.CHANGES, feedback='Mais curto')
        make_post(status=Post.Status.PUBLISHED)
        posts = self.client.get('/api/social/posts/?status=ajuste', **AUTH).json()['posts']
        self.assertEqual([p['feedback'] for p in posts], ['Mais curto'])


def fake_api(calls):
    """Simula a API do Instagram e guarda (método, url, params) de cada chamada."""
    counter = iter(range(100, 200))

    def call(method, url, params):
        calls.append((method, url, params))
        if url.endswith('/me'):
            return {'user_id': '999', 'username': 'luisdev.design'}
        if url.endswith('/media'):
            return {'id': str(next(counter))}
        if url.endswith('/media_publish'):
            return {'id': 'MEDIA1'}
        if params.get('fields') == 'status_code':
            return {'status_code': 'FINISHED'}
        if params.get('fields') == 'permalink':
            return {'permalink': 'https://www.instagram.com/p/abc/'}
        if 'refresh_access_token' in url:
            return {'access_token': 'novo', 'expires_in': 5184000}
        raise AssertionError(url)

    return call


class PublishTests(SocialTestCase):
    def test_publishes_carousel(self):
        post = make_post(slides=2, status=Post.Status.APPROVED)
        calls = []
        with mock.patch.object(instagram, 'call', fake_api(calls)):
            self.assertTrue(instagram.publish(post))
        post.refresh_from_db()
        self.assertEqual(post.status, Post.Status.PUBLISHED)
        self.assertEqual(post.permalink, 'https://www.instagram.com/p/abc/')
        children = [p for m, u, p in calls if p.get('is_carousel_item')]
        self.assertEqual(len(children), 2)
        self.assertTrue(children[0]['image_url'].startswith('https://api.example.com/'))
        carousel = next(p for m, u, p in calls if p.get('media_type') == 'CAROUSEL')
        self.assertEqual((carousel['children'], carousel['caption']), ('100,101', 'Legenda #ia'))
        self.assertIn(('POST', 'https://graph.instagram.com/v23.0/999/media_publish'),
                      [(m, u) for m, u, p in calls])
        self.assertEqual(InstagramAccount.objects.get().username, 'luisdev.design')

    def test_single_image_is_a_simple_post(self):
        post = make_post(slides=1, status=Post.Status.APPROVED)
        calls = []
        with mock.patch.object(instagram, 'call', fake_api(calls)):
            self.assertTrue(instagram.publish(post))
        media = [p for m, u, p in calls if u.endswith('/media')]
        self.assertEqual(len(media), 1)
        self.assertEqual(media[0]['caption'], 'Legenda #ia')

    def test_api_error_marks_post_as_failed(self):
        post = make_post(status=Post.Status.APPROVED)
        with mock.patch.object(instagram, 'call', side_effect=instagram.InstagramError('400: Invalid image')):
            self.assertFalse(instagram.publish(post))
        post.refresh_from_db()
        self.assertEqual((post.status, post.publish_error), ('erro', '400: Invalid image'))

    def test_refreshes_token_close_to_expiry(self):
        InstagramAccount.objects.create(user_id='999', access_token='velho', expires_at=timezone.now() + timedelta(days=3))
        calls = []
        with mock.patch.object(instagram, 'call', fake_api(calls)):
            instagram.publish(make_post(status=Post.Status.APPROVED))
        account = InstagramAccount.objects.get()
        self.assertEqual(account.access_token, 'novo')
        self.assertGreater(account.expires_at, timezone.now() + timedelta(days=55))

    def test_endpoint_publishes_only_due_approved_posts(self):
        future = make_post(status=Post.Status.APPROVED, scheduled_for=timezone.now() + timedelta(hours=2))
        pending = make_post(status=Post.Status.PENDING)
        due = make_post(status=Post.Status.APPROVED, scheduled_for=timezone.now() - timedelta(minutes=5))
        with mock.patch.object(instagram, 'call', fake_api([])):
            response = self.client.post('/api/social/publish/', **AUTH)
        self.assertEqual([p['id'] for p in response.json()['published']], [due.pk])
        statuses = dict(Post.objects.values_list('pk', 'status'))
        self.assertEqual((statuses[future.pk], statuses[pending.pk]), ('aprovado', 'aguardando'))


class AdminTests(SocialTestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser('admin', 'a@example.com', 'x'))
        self.post = make_post()
        self.url = f'/admin/social/post/{self.post.pk}/change/'

    def submit(self, button, **extra):
        data = {'title': self.post.title, 'caption': self.post.caption, 'feedback': '', 'pillar': 'educar',
                'topic': '', 'scheduled_for_0': '', 'scheduled_for_1': '', button: '1', **extra}
        return self.client.post(self.url, data)

    def test_change_page_shows_gallery_and_decision_buttons(self):
        page = self.client.get(self.url).content.decode()
        self.assertEqual(page.count('class="post-slide"'), 2)
        self.assertIn('name="_approve"', page)
        self.assertIn('name="_changes"', page)

    def test_approve(self):
        self.assertEqual(self.submit('_approve').status_code, 302)
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, Post.Status.APPROVED)

    def test_request_changes_needs_feedback(self):
        self.assertEqual(self.submit('_changes').status_code, 200)  # formulário volta com erro
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, Post.Status.PENDING)
        self.submit('_changes', feedback='Capa com mais contraste')
        self.post.refresh_from_db()
        self.assertEqual((self.post.status, self.post.feedback), ('ajuste', 'Capa com mais contraste'))

    def test_list_page_renders(self):
        page = self.client.get('/admin/social/post/').content.decode()
        self.assertIn('Aguardando aprovação', page)
