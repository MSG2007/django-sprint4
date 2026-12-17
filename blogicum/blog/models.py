from django.conf import settings
from django.db import models
from django.utils import timezone


class PublicationState(models.Model):
    is_published = models.BooleanField(
        'Опубликовано', default=True,
        help_text='Снимите отметку, чтобы скрыть запись от посетителей.',
    )
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        abstract = True


class Category(PublicationState):
    title = models.CharField('Название категории', max_length=256)
    slug = models.SlugField('Адрес категории', unique=True)
    description = models.TextField('Описание')

    class Meta:
        verbose_name = 'категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.title


class Location(PublicationState):
    name = models.CharField('Местоположение', max_length=256)

    class Meta:
        verbose_name = 'местоположение'
        verbose_name_plural = 'Местоположения'

    def __str__(self):
        return self.name


class PostQuerySet(models.QuerySet):
    def public(self):
        """Посты, которые уже можно показывать любому посетителю."""
        return self.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now(),
        )

    def visible_to(self, user):
        """Собственные посты видны автору независимо от статуса публикации."""
        published = self.public()
        if user.is_authenticated:
            return published | self.filter(author=user)
        return published

    def with_details(self):
        return self.select_related(
            'author', 'category', 'location',
        ).annotate(
            comment_count=models.Count('comments'),
        ).order_by('-pub_date', '-pk')


class Post(PublicationState):
    title = models.CharField('Заголовок', max_length=256)
    text = models.TextField('Текст публикации')
    pub_date = models.DateTimeField('Дата публикации')
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Автор',
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True,
        verbose_name='Категория',
    )
    location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Местоположение',
    )
    image = models.ImageField(
        'Изображение', upload_to='post_images/', blank=True,
    )

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ['-pub_date', '-id']
        verbose_name = 'публикация'
        verbose_name_plural = 'Публикации'

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, related_name='comments',
        verbose_name='Публикация',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name='Автор',
    )
    text = models.TextField('Комментарий')
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        verbose_name = 'комментарий'
        verbose_name_plural = 'Комментарии'

    def __str__(self):
        return self.text[:50]
