
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.cache import cache
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import LoginForm, ProfileForm, RegisterForm, ReviewForm, SlotForm
from .models import AppUser, AuditLog, Booking, Review, Slot, Trainer, Training


def audit(user, action, detail=''):

    AuditLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        action=action,
        detail=str(detail)[:200],
    )


def staff_required(view_func):
    @wraps(view_func)
    @login_required
    @user_passes_test(lambda u: u.is_staff, login_url='/login/')
    def wrapped(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return wrapped


def home(request):
    now = timezone.now()
    context = {
        'trainings': Training.objects.filter(active=True)[:6],
        'trainers': Trainer.objects.all()[:5],
        'slots': Slot.objects.filter(
            starts_at__gte=now, status=Slot.Status.OPEN
        ).select_related('training', 'trainer')[:3],
        'stats': {
            'visitors': AppUser.objects.count(),
            'bookings': Booking.objects.filter(status=Booking.Status.BOOKED).count(),
            'slots': Slot.objects.filter(starts_at__gte=now, status=Slot.Status.OPEN).count(),
            'reviews': Review.objects.filter(published=True).count(),
        },
    }
    return render(request, 'fitbook/home.html', context)


def schedule(request):
    now = timezone.now()
    direction = request.GET.get('direction', '')
    level = request.GET.get('level', '')
    slots = Slot.objects.filter(starts_at__gte=now, status=Slot.Status.OPEN)
    if direction:
        slots = slots.filter(training__slug=direction)
    if level:
        slots = slots.filter(training__level=level)
    return render(request, 'fitbook/schedule.html', {
        'slots': slots.select_related('training', 'trainer'),
        'directions': Training.objects.filter(active=True),
        'levels': Training.Level.values,
        'direction': direction,
        'level': level,
    })


def trainings(request):
    return render(request, 'fitbook/trainings.html', {
        'trainings': Training.objects.filter(active=True).select_related('trainer'),
    })


def training_detail(request, slug):
    training = get_object_or_404(Training, slug=slug, active=True)
    now = timezone.now()
    return render(request, 'fitbook/training_detail.html', {
        'training': training,
        'slots': training.slots.filter(
            starts_at__gte=now, status=Slot.Status.OPEN
        ).select_related('trainer')[:6],
        'reviews': training.reviews.filter(published=True).select_related('user'),
        'form': ReviewForm(),
    })


def about(request):
    return render(request, 'fitbook/about.html', {'trainers': Trainer.objects.all()[:5]})


def contacts(request):
    return render(request, 'fitbook/contacts.html')


def privacy(request):
    return render(request, 'fitbook/privacy.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('my-bookings')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            audit(user, 'register', user.email)
            messages.success(request, 'Готово! Теперь вы можете записаться на тренировку.')
            return redirect('my-bookings')
    else:
        form = RegisterForm()
    return render(request, 'fitbook/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('my-bookings')
    if request.method == 'POST':
        email = request.POST.get('username', '').lower()
        cache_key = f'fitbook_login_fail:{email}'
        if cache.get(cache_key, 0) >= 5:
            messages.error(request, 'Слишком много неудачных попыток. Попробуйте через 15 минут.')
            return render(request, 'fitbook/login.html', {'form': LoginForm(request)})

        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            cache.delete(cache_key)
            login(request, user)
            audit(user, 'login', user.email)
            messages.success(request, f'С возвращением, {user.full_name or user.email}!')
            return redirect('my-bookings')

        attempts = cache.get(cache_key, 0) + 1
        cache.set(cache_key, attempts, 900)
        if attempts >= 5:
            messages.error(request, 'Вход временно заблокирован: 5 неудачных попыток. Попробуйте через 15 минут.')
    else:
        form = LoginForm(request)
    return render(request, 'fitbook/login.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        audit(request.user, 'logout', '')
        logout(request)
        messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('home')


@login_required
def booking_create(request):
    if request.method != 'POST':
        return redirect('schedule')
    slot_id = request.POST.get('slot_id')
    try:
        with transaction.atomic():
            slot = Slot.objects.select_for_update().get(pk=slot_id, status=Slot.Status.OPEN)
            if slot.starts_at <= timezone.now():
                messages.error(request, 'Запись на прошедшее занятие недоступна.')
            elif slot.free <= 0:
                messages.error(request, 'Свободных мест больше нет.')
            elif Booking.objects.filter(
                user=request.user, slot=slot, status=Booking.Status.BOOKED
            ).exists():
                messages.error(request, 'Вы уже записаны на это занятие.')
            else:
                Booking.objects.create(user=request.user, slot=slot)
                audit(request.user, 'booking', str(slot.id))
                messages.success(request, 'Вы записаны! Найдёте занятие в разделе «Мои записи».')
                return redirect('my-bookings')
    except (Slot.DoesNotExist, ValueError, TypeError):
        messages.error(request, 'Слот не найден или недоступен.')
    except IntegrityError:
        messages.error(request, 'Вы уже записаны на это занятие.')
    return redirect('schedule')


@login_required
def booking_cancel(request, pk):
    if request.method == 'POST':
        try:
            with transaction.atomic():
                booking = Booking.objects.select_for_update().select_related('slot').get(
                    pk=pk, user=request.user, status=Booking.Status.BOOKED
                )
                if booking.slot.starts_at - timezone.now() < timedelta(hours=2):
                    messages.error(request, 'Отмена возможна не позднее чем за 2 часа до начала.')
                else:
                    booking.status = Booking.Status.CANCELLED
                    booking.cancelled_at = timezone.now()
                    booking.save(update_fields=['status', 'cancelled_at'])
                    audit(request.user, 'cancel', str(booking.id))
                    messages.success(request, 'Запись отменена, место снова свободно.')
        except Booking.DoesNotExist:
            messages.error(request, 'Активная запись не найдена.')
    return redirect('my-bookings')


@login_required
def review_create(request):
    if request.method != 'POST':
        return redirect('trainings')
    training = get_object_or_404(Training, pk=request.POST.get('training_id'), active=True)
    form = ReviewForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Проверьте оценку и текст отзыва (минимум 10 символов).')
        return redirect('training-detail', slug=training.slug)
    try:
        Review.objects.create(user=request.user, training=training, **form.cleaned_data)
    except IntegrityError:
        messages.info(request, 'Вы уже оставляли отзыв об этом направлении.')
    else:
        audit(request.user, 'review', str(training.id))
        messages.success(request, 'Спасибо! Отзыв появится после модерации.')
    return redirect('training-detail', slug=training.slug)


@login_required
def my_bookings(request):
    now = timezone.now()
    bookings = request.user.bookings.select_related('slot__training', 'slot__trainer')
    return render(request, 'fitbook/my_bookings.html', {
        'upcoming': bookings.filter(
            status=Booking.Status.BOOKED, slot__starts_at__gte=now
        ).order_by('slot__starts_at'),
        'history': bookings.filter(
            Q(status=Booking.Status.CANCELLED) | Q(slot__starts_at__lt=now)
        ).order_by('-id')[:20],
        'now': now,
    })


@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            audit(request.user, 'profile_update', '')
            messages.success(request, 'Профиль обновлён.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'fitbook/profile.html', {'form': form})


@login_required
def profile_delete_confirm(request):
    return render(request, 'fitbook/profile_delete_confirm.html')


@login_required
def profile_delete(request):
    if request.method != 'POST':
        return redirect('profile')
    user = request.user
    email = user.email
    with transaction.atomic():
        Booking.objects.filter(user=user).update(user=None)
        Review.objects.filter(user=user).delete()
        audit(user, 'profile_delete', email)
        logout(request)
        user.delete()
    messages.success(request, 'Ваши данные удалены.')
    return redirect('home')


@staff_required
def dashboard(request):
    now = timezone.now()
    users = AppUser.objects.count()
    active_bookings = Booking.objects.filter(
        status=Booking.Status.BOOKED, slot__starts_at__gte=now
    ).count()
    load_rows = []
    for training in Training.objects.filter(active=True):
        future = list(training.slots.filter(starts_at__gte=now, status=Slot.Status.OPEN))
        capacity = sum(s.capacity for s in future)
        taken = sum(s.taken for s in future)
        load_rows.append({
            'training': training,
            'capacity': capacity,
            'taken': taken,
            'percent': round(taken / capacity * 100) if capacity else 0,
        })
    with_booking = AppUser.objects.filter(bookings__isnull=False).distinct().count()
    return render(request, 'fitbook/dashboard.html', {
        'stats': {
            'users': users,
            'new_users': AppUser.objects.filter(date_joined__gte=now - timedelta(days=7)).count(),
            'active_bookings': active_bookings,
            'cancelled': Booking.objects.filter(status=Booking.Status.CANCELLED).count(),
            'pending_reviews': Review.objects.filter(published=False).count(),
            'upcoming_slots': Slot.objects.filter(starts_at__gte=now, status=Slot.Status.OPEN).count(),
            'conversion': round(with_booking / users * 100) if users else 0,
        },
        'load_rows': load_rows,
        'pending': Review.objects.filter(published=False).select_related('user', 'training'),
        'slots': Slot.objects.filter(starts_at__gte=now).select_related('training', 'trainer')[:10],
        'recent_bookings': Booking.objects.select_related('user', 'slot__training').order_by('-id')[:8],
        'audit': AuditLog.objects.select_related('user').order_by('-id')[:8],
    })


@staff_required
def slot_create(request):
    if request.method == 'POST':
        form = SlotForm(request.POST)
        if form.is_valid():
            slot = form.save()
            audit(request.user, 'slot_create', str(slot.id))
            messages.success(request, 'Слот добавлен в расписание.')
            return redirect('dashboard')
    else:
        form = SlotForm()
    return render(request, 'fitbook/slot_form.html', {'form': form})


@staff_required
def review_publish(request, pk):
    if request.method == 'POST':
        review = get_object_or_404(Review, pk=pk)
        review.published = True
        review.save(update_fields=['published'])
        audit(request.user, 'review_publish', str(review.id))
        messages.success(request, 'Отзыв опубликован.')
    return redirect('dashboard')


@staff_required
def admin_booking_cancel(request, pk):
    if request.method == 'POST':
        booking = get_object_or_404(Booking, pk=pk, status=Booking.Status.BOOKED)
        with transaction.atomic():
            booking.status = Booking.Status.CANCELLED
            booking.cancelled_at = timezone.now()
            booking.save(update_fields=['status', 'cancelled_at'])
            audit(request.user, 'admin_cancel', str(booking.id))
        messages.success(request, 'Запись отменена администратором.')
    return redirect('dashboard')


def health(request):
    return JsonResponse({'ok': True, 'time': timezone.now().isoformat()})


def api_timetable(request):
    items = []
    for slot in Slot.objects.filter(
        starts_at__gte=timezone.now(), status=Slot.Status.OPEN
    ).select_related('training', 'trainer')[:100]:
        items.append({
            'id': slot.id,
            'training': slot.training.title,
            'trainer': slot.trainer.name,
            'starts_at': slot.starts_at.isoformat(),
            'capacity': slot.capacity,
            'free': slot.free,
            'price': slot.price,
        })
    return JsonResponse(items, safe=False, json_dumps_params={'ensure_ascii': False})


@login_required
def api_export(request):
    user = request.user
    data = {
        'user': {
            'email': user.email,
            'full_name': user.full_name,
            'phone': user.phone,
            'consent': user.consent,
            'consent_at': user.consent_at.isoformat() if user.consent_at else None,
            'date_joined': user.date_joined.isoformat(),
        },
        'bookings': [
            {
                'training': b.slot.training.title,
                'starts_at': b.slot.starts_at.isoformat(),
                'status': b.status,
                'created_at': b.created_at.isoformat(),
            }
            for b in user.bookings.select_related('slot__training')
        ],
        'reviews': [
            {
                'training': r.training.title,
                'rating': r.rating,
                'text': r.text,
                'published': r.published,
            }
            for r in user.reviews.select_related('training')
        ],
    }
    response = JsonResponse(data, json_dumps_params={'ensure_ascii': False, 'indent': 2})
    response['Content-Disposition'] = 'attachment; filename="fitbook-data.json"'
    return response


def error_403(request, exception):
    return render(request, 'fitbook/error.html', {'code': 403, 'title': 'Доступ запрещён'}, status=403)


def error_404(request, exception):
    return render(request, 'fitbook/error.html', {'code': 404, 'title': 'Страница не найдена'}, status=404)


def error_500(request):
    return render(request, 'fitbook/error.html', {'code': 500, 'title': 'Ошибка сервера'}, status=500)
