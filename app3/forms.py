
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import inlineformset_factory
from django.utils import timezone

from .models import Booking, Passenger, Payment


# 1. SIGNUP FORM
class SignupForm(UserCreationForm):

    email = forms.EmailField()

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2'
        ]

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email address already exists.'
            )

        return email


# 2. BOOKING FORM
class BookingForm(forms.ModelForm):

    payment_method = forms.ChoiceField(
        choices=[('', 'Select Payment Method')] + Payment.METHOD_CHOICES,
        required=False,
        label='Payment Method'
    )

    preferred_seat_class = forms.ChoiceField(
        choices=[
            ('', 'Select Preferred Seat Class'),
            ('SL', 'Sleeper'),
            ('3A', 'AC 3 Tier'),
            ('2A', 'AC 2 Tier'),
            ('1A', 'First AC'),
        ],
        required=True,
        label='Preferred Seat Class'
    )

    class Meta:
        model = Booking

        fields = [
            'train',
            'journey_date',
            'contact_email',
            'preferred_seat_class',
            'remarks'
        ]

        widgets = {
            'journey_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'train': forms.Select(
                attrs={'id': 'id_train'}
            ),

            'remarks': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    def clean_journey_date(self):
        journey_date = self.cleaned_data.get('journey_date')

        if journey_date and journey_date < timezone.localdate():
            raise forms.ValidationError(
                'You cannot book tickets for past dates.'
            )

        return journey_date


# 3. PASSENGER FORM
class PassengerForm(forms.ModelForm):

    class Meta:
        model = Passenger

        fields = [
            'passenger_name',
            'age',
            'gender',
            'id_proof'
        ]

        widgets = {
            'passenger_name': forms.TextInput(
                attrs={'placeholder': 'Enter passenger name'}
            ),

            'age': forms.NumberInput(
                attrs={'min': 1, 'max': 120}
            ),
        }

    def clean_age(self):
        age = self.cleaned_data.get('age')

        if age is not None and not 1 <= age <= 120:
            raise forms.ValidationError(
                'Passenger age must be between 1 and 120.'
            )

        return age


# 4. MULTIPLE PASSENGER FORMSET
PassengerFormSet = inlineformset_factory(
    Booking,
    Passenger,
    form=PassengerForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True
)
