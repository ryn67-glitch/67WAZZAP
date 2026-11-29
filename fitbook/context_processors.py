from django.conf import settings


def studio(request):

    return {
        'studio_name': 'FitBook',
        'studio_phone': '+7 (495) 120-45-67',
        'studio_email': 'hello@fitbook.ru',
        'studio_address': 'Москва, ул. Спортивная, 12',
        'year': 2026,
        'debug': settings.DEBUG,
    }
