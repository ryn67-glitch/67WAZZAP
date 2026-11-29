from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('schedule/', views.schedule, name='schedule'),
    path('trainings/', views.trainings, name='trainings'),
    path('trainings/<slug:slug>/', views.training_detail, name='training-detail'),
    path('about/', views.about, name='about'),
    path('contacts/', views.contacts, name='contacts'),
    path('privacy/', views.privacy, name='privacy'),

    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('bookings/', views.booking_create, name='booking-create'),
    path('bookings/<int:pk>/cancel/', views.booking_cancel, name='booking-cancel'),
    path('reviews/', views.review_create, name='review-create'),

    path('my-bookings/', views.my_bookings, name='my-bookings'),
    path('profile/', views.profile, name='profile'),
    path('profile/delete/', views.profile_delete_confirm, name='profile-delete-confirm'),
    path('profile/delete/confirm/', views.profile_delete, name='profile-delete'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/slots/new/', views.slot_create, name='slot-create'),
    path('dashboard/reviews/<int:pk>/publish/', views.review_publish, name='review-publish'),
    path('dashboard/bookings/<int:pk>/cancel/', views.admin_booking_cancel, name='admin-booking-cancel'),

    path('health/', views.health, name='health'),
    path('api/timetable/', views.api_timetable, name='api-timetable'),
    path('api/me/export/', views.api_export, name='api-export'),
]

handler403 = 'fitbook.views.error_403'
handler404 = 'fitbook.views.error_404'
handler500 = 'fitbook.views.error_500'
