

import django.db.models.deletion
import django.utils.timezone
import fitbook.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='Trainer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, verbose_name='Имя')),
                ('specialization', models.CharField(max_length=160, verbose_name='Специализация')),
                ('bio', models.TextField(verbose_name='О себе')),
                ('avatar', models.CharField(max_length=200, verbose_name='Аватар')),
            ],
            options={
                'verbose_name': 'тренера',
                'verbose_name_plural': 'Тренеры',
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='AppUser',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('first_name', models.CharField(blank=True, max_length=150, verbose_name='first name')),
                ('last_name', models.CharField(blank=True, max_length=150, verbose_name='last name')),
                ('is_staff', models.BooleanField(default=False, help_text='Designates whether the user can log into this admin site.', verbose_name='staff status')),
                ('is_active', models.BooleanField(default=True, help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.', verbose_name='active')),
                ('date_joined', models.DateTimeField(default=django.utils.timezone.now, verbose_name='date joined')),
                ('email', models.EmailField(max_length=254, unique=True, verbose_name='E-mail')),
                ('full_name', models.CharField(blank=True, max_length=120, verbose_name='ФИО')),
                ('phone', models.CharField(blank=True, max_length=40, verbose_name='Телефон')),
                ('consent', models.BooleanField(default=False, verbose_name='Согласие на обработку ПДн')),
                ('consent_at', models.DateTimeField(blank=True, null=True, verbose_name='Дата согласия')),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
            ],
            options={
                'verbose_name': 'посетителя',
                'verbose_name_plural': 'Посетители',
            },
            managers=[
                ('objects', fitbook.models.AppUserManager()),
            ],
        ),
        migrations.CreateModel(
            name='AuditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(max_length=40, verbose_name='Действие')),
                ('detail', models.CharField(blank=True, max_length=200, verbose_name='Детали')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL, verbose_name='Пользователь')),
            ],
            options={
                'verbose_name': 'журнал действий',
                'verbose_name_plural': 'Журнал действий',
                'ordering': ['-id'],
            },
        ),
        migrations.CreateModel(
            name='Training',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slug', models.SlugField(unique=True, verbose_name='Адрес')),
                ('title', models.CharField(max_length=160, verbose_name='Название')),
                ('description', models.TextField(verbose_name='Описание')),
                ('level', models.CharField(choices=[('Начальный', 'Начальный'), ('Для всех', 'Для всех'), ('Средний', 'Средний')], default='Для всех', max_length=20, verbose_name='Уровень')),
                ('duration_min', models.PositiveIntegerField(verbose_name='Длительность, мин')),
                ('image', models.CharField(max_length=200, verbose_name='Иллюстрация')),
                ('active', models.BooleanField(default=True, verbose_name='Активно')),
                ('trainer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='fitbook.trainer', verbose_name='Тренер')),
            ],
            options={
                'verbose_name': 'направление',
                'verbose_name_plural': 'Направления',
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Slot',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('starts_at', models.DateTimeField(db_index=True, verbose_name='Дата и время начала')),
                ('capacity', models.PositiveIntegerField(verbose_name='Ёмкость')),
                ('price', models.PositiveIntegerField(verbose_name='Цена, ₽')),
                ('status', models.CharField(choices=[('open', 'Открыто'), ('cancelled', 'Отменено')], default='open', max_length=10, verbose_name='Статус')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Создано')),
                ('trainer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='fitbook.trainer', verbose_name='Тренер')),
                ('training', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='slots', to='fitbook.training', verbose_name='Направление')),
            ],
            options={
                'verbose_name': 'слот расписания',
                'verbose_name_plural': 'Расписание',
                'ordering': ['starts_at', 'id'],
            },
        ),
        migrations.CreateModel(
            name='Booking',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('booked', 'Записан'), ('cancelled', 'Отменена')], default='booked', max_length=10, verbose_name='Статус')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата записи')),
                ('cancelled_at', models.DateTimeField(blank=True, null=True, verbose_name='Дата отмены')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='bookings', to=settings.AUTH_USER_MODEL, verbose_name='Посетитель')),
                ('slot', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='bookings', to='fitbook.slot', verbose_name='Слот')),
            ],
            options={
                'verbose_name': 'запись',
                'verbose_name_plural': 'Записи',
                'ordering': ['-id'],
                'constraints': [models.UniqueConstraint(condition=models.Q(('status', 'booked')), fields=('user', 'slot'), name='unique_active_booking')],
            },
        ),
        migrations.CreateModel(
            name='Review',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('rating', models.PositiveSmallIntegerField(verbose_name='Оценка')),
                ('text', models.TextField(verbose_name='Текст')),
                ('published', models.BooleanField(default=False, verbose_name='Опубликован')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reviews', to=settings.AUTH_USER_MODEL, verbose_name='Автор')),
                ('training', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reviews', to='fitbook.training', verbose_name='Направление')),
            ],
            options={
                'verbose_name': 'отзыв',
                'verbose_name_plural': 'Отзывы',
                'ordering': ['-id'],
                'constraints': [models.UniqueConstraint(fields=('user', 'training'), name='unique_user_review')],
            },
        ),
    ]
