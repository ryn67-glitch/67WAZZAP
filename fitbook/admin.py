from django.contrib import admin

from .models import AppUser, AuditLog, Booking, Review, Slot, Trainer, Training


@admin.register(AppUser)
class AppUserAdmin(admin.ModelAdmin):
    list_display = ('email', 'full_name', 'phone', 'consent', 'is_staff', 'date_joined')
    list_filter = ('consent', 'is_staff', 'is_active')
    search_fields = ('email', 'full_name', 'phone')
    readonly_fields = ('last_login', 'date_joined', 'consent_at')
    ordering = ('-date_joined',)


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialization')
    search_fields = ('name', 'specialization')


@admin.register(Training)
class TrainingAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'level', 'duration_min', 'trainer', 'active')
    list_filter = ('level', 'active')
    search_fields = ('title', 'description')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ('training', 'trainer', 'starts_at', 'capacity', 'price', 'status')
    list_filter = ('status', 'training', 'trainer')
    date_hierarchy = 'starts_at'


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'slot', 'status', 'created_at', 'cancelled_at')
    list_filter = ('status',)
    search_fields = ('user__email', 'user__full_name')
    date_hierarchy = 'created_at'


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'training', 'rating', 'published', 'created_at')
    list_filter = ('published', 'rating')
    actions = ('publish',)

    @admin.action(description='Опубликовать выбранные отзывы')
    def publish(self, request, queryset):
        queryset.update(published=True)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'detail')
    list_filter = ('action',)
    search_fields = ('user__email', 'action', 'detail')
    readonly_fields = ('created_at',)
