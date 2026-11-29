
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from fitbook.models import AppUser, AuditLog, Booking, Review, Slot, Trainer, Training


TRAINERS = [
    ('Анна Соколова', 'Йога и дыхательные практики', '8 лет опыта, сертификат RYT-500.', 'trainer-1.svg'),
    ('Дмитрий Волков', 'Силовые и функциональные тренировки', 'Мастер спорта, работаю с новичками.', 'trainer-2.svg'),
    ('Мария Белова', 'Пилатес и коррекция осанки', 'Сертификат Balanced Body, 6 лет.', 'trainer-3.svg'),
    ('Илья Козлов', 'Стретчинг и мобильность', 'Специалист по восстановлению после нагрузок.', 'trainer-4.svg'),
    ('Ольга Никитина', 'Танцевальные тренировки', 'Хореограф, 10 лет преподавательской работы.', 'trainer-5.svg'),
]

TRAININGS = [
    {
        'slug': 'yoga', 'title': 'Йога для всех', 'image': 'yoga.svg', 'level': Training.Level.ALL,
        'duration': 60, 'trainer': 0,
        'description': 'Мягкая практика для гибкости, баланса и спокойствия. Подходит новичкам.',
    },
    {
        'slug': 'pilates', 'title': 'Пилатес', 'image': 'pilates.svg', 'level': Training.Level.BEGINNER,
        'duration': 55, 'trainer': 2,
        'description': 'Работа с глубокими мышцами, осанкой и стабильностью корпуса.',
    },
    {
        'slug': 'functional', 'title': 'Функциональный тренинг', 'image': 'functional.svg',
        'level': Training.Level.INTERMEDIATE, 'duration': 50, 'trainer': 1,
        'description': 'Двигательные паттерны и сила через упражнения с собственным весом.',
    },
    {
        'slug': 'stretching', 'title': 'Стретчинг', 'image': 'stretching.svg', 'level': Training.Level.ALL,
        'duration': 45, 'trainer': 3,
        'description': 'Растяжка и мобильность суставов после рабочего дня.',
    },
    {
        'slug': 'strength', 'title': 'Силовая тренировка', 'image': 'strength.svg',
        'level': Training.Level.INTERMEDIATE, 'duration': 60, 'trainer': 1,
        'description': 'Силовая нагрузка на основные группы мышц в групповом формате.',
    },
    {
        'slug': 'dance', 'title': 'Танцевальная тренировка', 'image': 'dance.svg', 'level': Training.Level.ALL,
        'duration': 55, 'trainer': 4,
        'description': 'Энергичная хореография, кардио и хорошее настроение.',
    },
]


SLOT_PLAN = [
    (0, 8, 0, 0, 0, 12, 850), (0, 12, 0, 1, 2, 10, 950), (0, 19, 0, 2, 1, 14, 1200),
    (1, 9, 0, 3, 3, 12, 800), (1, 18, 30, 4, 1, 14, 1250), (1, 20, 0, 5, 4, 16, 1100),
    (2, 8, 0, 0, 0, 12, 850), (2, 13, 0, 1, 2, 10, 950), (2, 19, 0, 2, 1, 14, 1200),
    (3, 10, 0, 3, 3, 12, 800), (3, 18, 30, 5, 4, 16, 1100),
    (4, 8, 0, 4, 1, 14, 1250), (4, 12, 0, 0, 0, 12, 850), (4, 20, 0, 2, 1, 14, 1200),
    (5, 9, 0, 1, 2, 10, 950), (5, 19, 0, 3, 3, 12, 800), (5, 20, 30, 5, 4, 16, 1100),
    (6, 11, 0, 0, 0, 12, 850), (6, 18, 0, 4, 1, 14, 1250),
    (7, 8, 0, 2, 1, 14, 1200), (7, 12, 30, 1, 2, 10, 950), (7, 19, 30, 5, 4, 16, 1100),
    (8, 10, 0, 3, 3, 12, 800), (8, 18, 30, 0, 0, 12, 850),
]


class Command(BaseCommand):
    help = 'Создаёт демо-данные FitBook (безопасно повторять несколько раз)'

    def handle(self, *args, **options):
        now = timezone.now()
        trainers = []
        for name, specialization, bio, avatar in TRAINERS:
            trainer, _ = Trainer.objects.get_or_create(
                name=name,
                defaults={'specialization': specialization, 'bio': bio, 'avatar': avatar},
            )
            trainers.append(trainer)

        trainings = []
        for item in TRAININGS:
            training, _ = Training.objects.get_or_create(
                slug=item['slug'],
                defaults={
                    'title': item['title'],
                    'description': item['description'],
                    'level': item['level'],
                    'duration_min': item['duration'],
                    'image': item['image'],
                    'trainer': trainers[item['trainer']],
                    'active': True,
                },
            )
            trainings.append(training)

        base_date = now.date() + timedelta(days=1)
        created_slots = 0
        for day, hour, minute, training_idx, trainer_idx, capacity, price in SLOT_PLAN:
            starts_at = datetime.combine(base_date + timedelta(days=day), time(hour, minute))
            _, created = Slot.objects.get_or_create(
                training=trainings[training_idx],
                trainer=trainers[trainer_idx],
                starts_at=starts_at,
                defaults={'capacity': capacity, 'price': price, 'status': Slot.Status.OPEN},
            )
            created_slots += int(created)

        admin, _ = AppUser.objects.get_or_create(
            email='admin@fitbook.ru',
            defaults={
                'full_name': 'Администратор FitBook', 'phone': '+7 (495) 120-45-67',
                'consent': True, 'consent_at': now, 'is_staff': True, 'is_superuser': True,
            },
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.is_active = True
        admin.set_password('Admin123!')
        admin.save()

        user, _ = AppUser.objects.get_or_create(
            email='user@fitbook.ru',
            defaults={
                'full_name': 'Иван Посетитель', 'phone': '+7 999 111-22-33',
                'consent': True, 'consent_at': now,
            },
        )
        user.is_staff = False
        user.is_active = True
        user.set_password('User123!')
        user.save()

        for index, training in enumerate(trainings[:4]):
            Review.objects.get_or_create(
                user=user,
                training=training,
                defaults={
                    'rating': 5,
                    'text': [
                        'Очень спокойная атмосфера, тренер внимательно следит за техникой.',
                        'Отличная тренировка после рабочего дня, ушла в хорошем настроении.',
                        'Понравилось, что нагрузку можно адаптировать под свой уровень.',
                        'Хорошая растяжка, стало легче держать осанку.',
                    ][index],
                    'published': True,
                },
            )

        if not Booking.objects.filter(user=user).exists():
            for slot in Slot.objects.filter(starts_at__gte=now, status=Slot.Status.OPEN).order_by('starts_at')[:2]:
                Booking.objects.get_or_create(user=user, slot=slot)

        if not AuditLog.objects.exists():
            AuditLog.objects.create(user=user, action='demo_seed', detail='Демо-данные загружены')

        self.stdout.write(self.style.SUCCESS(
            f'Готово: тренеров {len(trainers)}, направлений {len(trainings)}, '
            f'новых слотов {created_slots}. Логины: user@fitbook.ru / User123!, '
            f'admin@fitbook.ru / Admin123!'
        ))
