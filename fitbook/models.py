from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class AppUserManager(UserManager):


    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('E-mail обязателен')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if not extra_fields.get('is_staff') or not extra_fields.get('is_superuser'):
            raise ValueError('Суперпользователь должен быть is_staff и is_superuser')
        return self._create_user(email, password, **extra_fields)


class AppUser(AbstractUser):
    username = None
    email = models.EmailField('E-mail', unique=True)
    full_name = models.CharField('ФИО', max_length=120, blank=True)
    phone = models.CharField('Телефон', max_length=40, blank=True)
    consent = models.BooleanField('Согласие на обработку ПДн', default=False)
    consent_at = models.DateTimeField('Дата согласия', null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']
    objects = AppUserManager()

    class Meta:
        verbose_name = 'посетителя'
        verbose_name_plural = 'Посетители'

    def __str__(self):
        return self.full_name or self.email

    @property
    def role_display(self):
        return 'Администратор' if self.is_staff else 'Посетитель'


class Trainer(models.Model):
    name = models.CharField('Имя', max_length=120)
    specialization = models.CharField('Специализация', max_length=160)
    bio = models.TextField('О себе')
    avatar = models.CharField('Аватар', max_length=200)

    class Meta:
        verbose_name = 'тренера'
        verbose_name_plural = 'Тренеры'
        ordering = ['id']

    def __str__(self):
        return self.name

    @property
    def avatar_url(self):
        return f'fitbook/img/{self.avatar}'


class Training(models.Model):
    class Level(models.TextChoices):
        BEGINNER = 'Начальный', 'Начальный'
        ALL = 'Для всех', 'Для всех'
        INTERMEDIATE = 'Средний', 'Средний'

    slug = models.SlugField('Адрес', unique=True)
    title = models.CharField('Название', max_length=160)
    description = models.TextField('Описание')
    level = models.CharField('Уровень', max_length=20, choices=Level.choices, default=Level.ALL)
    duration_min = models.PositiveIntegerField('Длительность, мин')
    image = models.CharField('Иллюстрация', max_length=200)
    trainer = models.ForeignKey(Trainer, on_delete=models.PROTECT, verbose_name='Тренер')
    active = models.BooleanField('Активно', default=True)

    class Meta:
        verbose_name = 'направление'
        verbose_name_plural = 'Направления'
        ordering = ['id']

    def __str__(self):
        return self.title

    @property
    def image_url(self):
        return f'fitbook/img/{self.image}'

    def get_absolute_url(self):
        return f'/trainings/{self.slug}/'


class Slot(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', 'Открыто'
        CANCELLED = 'cancelled', 'Отменено'

    training = models.ForeignKey(Training, on_delete=models.CASCADE, verbose_name='Направление', related_name='slots')
    trainer = models.ForeignKey(Trainer, on_delete=models.PROTECT, verbose_name='Тренер')
    starts_at = models.DateTimeField('Дата и время начала', db_index=True)
    capacity = models.PositiveIntegerField('Ёмкость')
    price = models.PositiveIntegerField('Цена, ₽')
    status = models.CharField('Статус', max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        verbose_name = 'слот расписания'
        verbose_name_plural = 'Расписание'
        ordering = ['starts_at', 'id']

    def __str__(self):
        return f'{self.training.title} — {self.starts_at:%d.%m.%Y %H:%M}'

    @property
    def taken(self):
        return self.bookings.filter(status=Booking.Status.BOOKED).count()

    @property
    def free(self):
        return max(0, self.capacity - self.taken)


class Booking(models.Model):
    class Status(models.TextChoices):
        BOOKED = 'booked', 'Записан'
        CANCELLED = 'cancelled', 'Отменена'

    user = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True,
                             verbose_name='Посетитель', related_name='bookings')
    slot = models.ForeignKey(Slot, on_delete=models.CASCADE, verbose_name='Слот', related_name='bookings')
    status = models.CharField('Статус', max_length=10, choices=Status.choices, default=Status.BOOKED)
    created_at = models.DateTimeField('Дата записи', auto_now_add=True)
    cancelled_at = models.DateTimeField('Дата отмены', null=True, blank=True)

    class Meta:
        verbose_name = 'запись'
        verbose_name_plural = 'Записи'
        ordering = ['-id']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'slot'],
                condition=models.Q(status='booked'),
                name='unique_active_booking',
            ),
        ]

    def __str__(self):
        return f'{self.user or "без пользователя"} — {self.slot}'


class Review(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, verbose_name='Автор', related_name='reviews')
    training = models.ForeignKey(Training, on_delete=models.CASCADE, verbose_name='Направление', related_name='reviews')
    rating = models.PositiveSmallIntegerField('Оценка')
    text = models.TextField('Текст')
    published = models.BooleanField('Опубликован', default=False)
    created_at = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-id']
        constraints = [models.UniqueConstraint(fields=['user', 'training'], name='unique_user_review')]

    def __str__(self):
        return f'{self.user} — {self.rating}/5'


class AuditLog(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True,
                             verbose_name='Пользователь')
    action = models.CharField('Действие', max_length=40)
    detail = models.CharField('Детали', max_length=200, blank=True)
    created_at = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'журнал действий'
        verbose_name_plural = 'Журнал действий'
        ordering = ['-id']

    def __str__(self):
        return f'{self.action}: {self.detail}'
