from django import forms
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from portfolio.admin import badge

from . import instagram
from .models import InstagramAccount, Post

STATUS_BADGE = {
    Post.Status.PENDING: 'new',
    Post.Status.CHANGES: 'muted',
    Post.Status.APPROVED: 'ok',
    Post.Status.PUBLISHED: 'ok',
    Post.Status.FAILED: 'error',
    Post.Status.DISCARDED: 'muted',
}
# Botões da tela do post (templates/admin/social/post/change_form.html) → novo status.
BUTTONS = {
    '_approve': Post.Status.APPROVED,
    '_changes': Post.Status.CHANGES,
    '_discard': Post.Status.DISCARDED,
    '_publish': Post.Status.APPROVED,
}


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = '__all__'

    def clean(self):
        cleaned = super().clean()
        if '_changes' in self.data and not cleaned.get('feedback', '').strip():
            self.add_error('feedback', 'Escreva o que precisa mudar para o pipeline refazer.')
        return cleaned


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    form = PostForm
    change_form_template = 'admin/social/post/change_form.html'
    list_display = ('cover', 'title', 'status_badge', 'pillar', 'scheduled_for', 'revision', 'created_at', 'link')
    list_display_links = ('cover', 'title')
    list_filter = ('status', 'pillar')
    search_fields = ('title', 'topic', 'caption')
    date_hierarchy = 'created_at'
    readonly_fields = (
        'gallery', 'status', 'revision', 'created_at', 'published_at', 'permalink', 'instagram_media_id',
        'publish_error', 'review_notes', 'sources_links',
    )
    fieldsets = (
        (None, {'fields': ('gallery',)}),
        ('Texto', {'fields': ('title', 'caption', 'feedback')}),
        ('Agenda', {'fields': ('status', 'scheduled_for', 'revision')}),
        ('Pauta e revisão', {'fields': ('pillar', 'topic', 'sources_links', 'review_notes'), 'classes': ('collapse',)}),
        ('Publicação', {'fields': ('created_at', 'published_at', 'permalink', 'instagram_media_id', 'publish_error'),
                        'classes': ('collapse',)}),
    )
    actions = ('approve', 'discard', 'publish_now')

    def has_add_permission(self, request):
        # Posts entram pelo pipeline (POST /api/social/posts/).
        return False

    @admin.display(description='')
    def cover(self, obj):
        first = obj.slides.first()
        if not first:
            return '—'
        return format_html('<img src="{}" style="height:80px;aspect-ratio:4/5;object-fit:cover;border-radius:6px" />',
                           first.image.url)

    @admin.display(description='status', ordering='status')
    def status_badge(self, obj):
        return badge(obj.get_status_display(), STATUS_BADGE[obj.status])

    @admin.display(description='')
    def link(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">Ver no Instagram</a>', obj.permalink) if obj.permalink else ''

    @admin.display(description='slides')
    def gallery(self, obj):
        slides = obj.slides.all()
        if not slides:
            return '—'
        items = format_html_join(
            '', '<a href="{}" target="_blank" rel="noopener" class="post-slide"><img src="{}" alt="Slide {}" /></a>',
            ((s.image.url, s.image.url, s.order) for s in slides),
        )
        return format_html('<div class="post-gallery">{}</div>', items)

    @admin.display(description='fontes')
    def sources_links(self, obj):
        lines = [line.strip() for line in obj.sources.splitlines() if line.strip()]
        if not lines:
            return '—'
        return format_html_join(
            '', '<div><a href="{}" target="_blank" rel="noopener">{}</a></div>', ((line, line) for line in lines)
        )

    def save_model(self, request, obj, form, change):
        for button, status in BUTTONS.items():
            if button in request.POST:
                obj.status = status
                break
        super().save_model(request, obj, form, change)

    def response_change(self, request, obj):
        if '_publish' in request.POST:
            if instagram.publish(obj):
                self.message_user(request, f'Publicado no Instagram: {obj.permalink or obj.instagram_media_id}')
            else:
                self.message_user(request, f'Não foi possível publicar: {obj.publish_error}', messages.ERROR)
        elif '_approve' in request.POST:
            when = timezone.localtime(obj.scheduled_for).strftime('%d/%m às %H:%M') if obj.scheduled_for else 'na próxima rodada'
            self.message_user(request, f'Aprovado. Vai ao ar {when}.')
        elif '_changes' in request.POST:
            self.message_user(request, 'Ajuste pedido. O pipeline refaz o post no próximo ciclo.')
        elif '_discard' in request.POST:
            self.message_user(request, 'Post descartado.')
        return super().response_change(request, obj)

    @admin.action(description='Aprovar')
    def approve(self, request, queryset):
        count = queryset.filter(status__in=[Post.Status.PENDING, Post.Status.FAILED]).update(status=Post.Status.APPROVED)
        self.message_user(request, f'{count} post(s) aprovado(s).')

    @admin.action(description='Descartar')
    def discard(self, request, queryset):
        count = queryset.exclude(status=Post.Status.PUBLISHED).update(status=Post.Status.DISCARDED)
        self.message_user(request, f'{count} post(s) descartado(s).')

    @admin.action(description='Publicar agora no Instagram')
    def publish_now(self, request, queryset):
        for post in queryset.exclude(status=Post.Status.PUBLISHED):
            if instagram.publish(post):
                self.message_user(request, f'Publicado: {post.title}')
            else:
                self.message_user(request, f'{post.title}: {post.publish_error}', messages.ERROR)


@admin.register(InstagramAccount)
class InstagramAccountAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'user_id', 'expires_at', 'refreshed_at')
    readonly_fields = ('user_id', 'username', 'expires_at', 'refreshed_at')
    fields = ('username', 'user_id', 'access_token', 'expires_at', 'refreshed_at')

    def has_add_permission(self, request):
        # A conta é criada sozinha na primeira publicação, a partir do INSTAGRAM_ACCESS_TOKEN.
        return False
