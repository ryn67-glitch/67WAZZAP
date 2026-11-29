from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import AppUser, Review, Slot


class RegisterForm(forms.ModelForm):
    full_name = forms.CharField(label='ФИО', max_length=120, widget=forms.TextInput(attrs={
        'placeholder': 'Иван Иванов', 'autocomplete': 'name',
    }))
    email = forms.EmailField(label='E-mail', widget=forms.EmailInput(attrs={
        'placeholder': 'you@example.ru', 'autocomplete': 'email',
    }))
    phone = forms.CharField(label='Телефон', required=False, max_length=40, widget=forms.TextInput(attrs={
        'placeholder': '+7 999 123-45-67', 'autocomplete': 'tel',
    }))
    password1 = forms.CharField(label='Пароль', min_length=8, widget=forms.PasswordInput(attrs={
        'placeholder': 'Не менее 8 символов', 'autocomplete': 'new-password',
    }))
    password2 = forms.CharField(label='Повторите пароль', min_length=8, widget=forms.PasswordInput(attrs={
        'placeholder': 'Ещё раз', 'autocomplete': 'new-password',
    }))
    consent = forms.BooleanField(
        label='Согласен(на) на обработку персональных данных и принимаю политику конфиденциальности',
        required=True,
    )

    class Meta:
        model = AppUser
        fields = ('full_name', 'email', 'phone')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if AppUser.objects.filter(email__iexact=email).exists():
            raise ValidationError('Пользователь с таким e-mail уже зарегистрирован.')
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Пароли не совпадают.')
        if p1:
            candidate = AppUser(email=cleaned.get('email', 'user@example.ru'), full_name=cleaned.get('full_name', ''))
            try:
                validate_password(p1, user=candidate)
            except ValidationError as exc:
                self.add_error('password1', '; '.join(exc.messages))
        return cleaned

    def save(self, commit=True):
        user = AppUser(
            email=self.cleaned_data['email'],
            full_name=self.cleaned_data['full_name'],
            phone=self.cleaned_data.get('phone', ''),
            consent=True,
            consent_at=timezone.now(),
        )
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label='E-mail', widget=forms.EmailInput(attrs={
        'placeholder': 'you@example.ru', 'autocomplete': 'email',
    }))
    password = forms.CharField(label='Пароль', strip=False, widget=forms.PasswordInput(attrs={
        'placeholder': 'Ваш пароль', 'autocomplete': 'current-password',
    }))

    error_messages = {
        'invalid_login': 'Неверный e-mail или пароль.',
        'inactive': 'Этот аккаунт деактивирован.',
    }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = AppUser
        fields = ('full_name', 'phone')
        labels = {'full_name': 'ФИО', 'phone': 'Телефон'}


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ('rating', 'text')
        labels = {'rating': 'Оценка', 'text': 'Ваш отзыв'}
        widgets = {
            'rating': forms.Select(choices=[(i, f'{i} ★') for i in range(1, 6)]),
            'text': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Что понравилось в тренировке?'}),
        }

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if len(text) < 10:
            raise ValidationError('Напишите хотя бы 10 символов.')
        return text


class SlotForm(forms.ModelForm):
    class Meta:
        model = Slot
        fields = ('training', 'trainer', 'starts_at', 'capacity', 'price')
        labels = {
            'training': 'Направление', 'trainer': 'Тренер',
            'starts_at': 'Дата и время начала', 'capacity': 'Ёмкость', 'price': 'Цена, ₽',
        }
        widgets = {
            'starts_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def clean_starts_at(self):
        value = self.cleaned_data['starts_at']
        if value <= timezone.now():
            raise ValidationError('Слот должен начинаться в будущем.')
        return value

    def clean_capacity(self):
        value = self.cleaned_data['capacity']
        if value < 1:
            raise ValidationError('Ёмкость должна быть не меньше 1.')
        return value

    def clean_price(self):
        value = self.cleaned_data['price']
        if value < 1:
            raise ValidationError('Укажите цену больше нуля.')
        return value
