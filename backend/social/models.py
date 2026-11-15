from django.db import models
from django.utils import timezone


class Post(models.Model):
    """
    Um post do Instagram gerado pelo pipeline (social/pipeline/). Ciclo:
    aguardando → (você) aprovado | ajuste | descartado → publicado | erro.
    "ajuste" volta para o pipeline, que refaz e devolve como "aguardando".
    """

    class Status(models.TextChoices):
        PENDING = 'aguardando', 'Aguardando aprovação'
        CHANGES = 'ajuste', 'Ajuste pedido'
        APPROVED = 'aprovado', 'Aprovado'
        PUBLISHED = 'publicado', 'Publicado'
        FAILED = 'erro', 'Erro ao publicar'
        DISCARDED = 'descartado', 'Descartado'

    class Pillar(models.TextChoices):
        EDUCATE = 'educar', 'Educar (tendência)'
        PROVE = 'provar', 'Provar (case/bastidor)'
        SELL = 'vender', 'Vender (serviço)'

    title = models.CharField('título interno', max_length=160)
    pillar = models.CharField('pilar', max_length=10, choices=Pillar.choices, default=Pillar.EDUCATE)
    topic = models.CharField('tema / tendência', max_length=200, blank=True)
    caption = models.TextField('legenda', help_text='Texto completo da legenda, com hashtags. Máx. 2.200 caracteres.')
    sources = models.TextField('fontes', blank=True, help_text='Um link por linha: de onde vieram os fatos do post.')
    review_notes = models.TextField('parecer da revisão', blank=True, help_text='O que o agente revisor conferiu e ajustou.')
    feedback = models.TextField(
        'seu pedido de ajuste', blank=True, help_text='Preencha e clique em "Pedir ajuste": o pipeline refaz no próximo ciclo.'
    )

    status = models.CharField('status', max_length=12, choices=Status.choices, default=Status.PENDING)
    scheduled_for = models.DateTimeField(
        'publicar em', null=True, blank=True, help_text='Vazio = publica na próxima rodada depois de aprovado.'
    )
    revision = models.PositiveIntegerField('versão', default=1)

    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)
    published_at = models.DateTimeField('publicado em', null=True, blank=True)
    instagram_media_id = models.CharField('ID no Instagram', max_length=64, blank=True)
    permalink = models.URLField('link do post', blank=True)
    publish_error = models.TextField('erro ao publicar', blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'post do Instagram'
        verbose_name_plural = 'posts do Instagram'

    def __str__(self):
        return self.title

    @classmethod
    def due(cls):
        """Aprovados cujo horário chegou (ou sem horário), do mais antigo para o mais novo."""
        now = timezone.now()
        return cls.objects.filter(status=cls.Status.APPROVED).filter(
            models.Q(scheduled_for__isnull=True) | models.Q(scheduled_for__lte=now)
        ).order_by('scheduled_for', 'created_at')


class Slide(models.Model):
    """Uma imagem do carrossel (JPEG 1080×1350). O Instagram baixa pela URL pública, então em produção ela fica no R2."""

    post = models.ForeignKey(Post, related_name='slides', on_delete=models.CASCADE)
    order = models.PositiveIntegerField('ordem', default=0)
    image = models.ImageField('imagem', upload_to='social/')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'slide'
        verbose_name_plural = 'slides'

    def __str__(self):
        return f'{self.post} · slide {self.order}'


class InstagramAccount(models.Model):
    """
    Token da conta do Instagram (só existe 1 linha). Fica no banco, e não só no .env, porque o token de longa
    duração vale 60 dias e é renovado automaticamente pela publicação; o INSTAGRAM_ACCESS_TOKEN do .env só
    serve de valor inicial.
    """

    user_id = models.CharField('ID da conta', max_length=64, blank=True)
    username = models.CharField('usuário', max_length=64, blank=True)
    access_token = models.TextField('token de acesso')
    expires_at = models.DateTimeField('token expira em', null=True, blank=True)
    refreshed_at = models.DateTimeField('renovado em', null=True, blank=True)

    class Meta:
        verbose_name = 'conta do Instagram'
        verbose_name_plural = 'conta do Instagram'

    def __str__(self):
        return f'@{self.username}' if self.username else 'Conta do Instagram'
