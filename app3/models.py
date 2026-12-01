
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


def generate_ticket_number():
    return uuid.uuid4().hex[:12].upper()


# 1. TRAIN MODEL
class Train(models.Model):
    number = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    source = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    departure = models.CharField(max_length=10)
    fare = models.IntegerField()

    stations = models.ManyToManyField(
        'Station',
        through='TrainStop',
        related_name='trains',
        blank=True
    )

    def __str__(self):
        return f"{self.number} - {self.name}"


# 2. STATION MODEL
class Station(models.Model):
    name = models.CharField(max_length=100, unique=True)
    city = models.CharField(max_length=100)

    def __str__(self):
        return self.name


# TRAIN STOP MODEL (JUNCTION TABLE)
class TrainStop(models.Model):
    train = models.ForeignKey(
        Train,
        on_delete=models.CASCADE,
        related_name='train_stops'
    )
    station = models.ForeignKey(
        Station,
        on_delete=models.CASCADE,
        related_name='train_stops'
    )
    stop_order = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['train', 'station'],
                name='unique_station_per_train'
            ),
            models.UniqueConstraint(
                fields=['train', 'stop_order'],
                name='unique_stop_order_per_train'
            )
        ]
        ordering = ['train', 'stop_order']

    def __str__(self):
        return f"{self.train.name} - {self.station.name}"


# 3. BOOKING MODEL
class Booking(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
    ]

    booking_reference = models.CharField(
        max_length=10,
        unique=True,
        editable=False,
        blank=True
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookings'
    )

    train = models.ForeignKey(
        Train,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    journey_date = models.DateField()
    contact_email = models.EmailField()
    preferred_seat_class = models.CharField(
        max_length=2,
        choices=[
            ('SL', 'Sleeper'),
            ('3A', 'AC 3 Tier'),
            ('2A', 'AC 2 Tier'),
            ('1A', 'First AC'),
        ],
        null=True,
        blank=True
    )

    remarks = models.TextField(blank=True)

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    booked_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = (
                f"B{uuid.uuid4().hex[:8].upper()}"
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.booking_reference


# 4. PASSENGER MODEL
class Passenger(models.Model):

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    passenger_reference = models.CharField(
        max_length=10,
        unique=True,
        editable=False,
        blank=True
    )

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='passengers'
    )

    passenger_name = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)

    id_proof = models.FileField(
        upload_to='booking_documents/',
        blank=True,
        null=True
    )

    def save(self, *args, **kwargs):
        if not self.passenger_reference:
            self.passenger_reference = (
                f"P{uuid.uuid4().hex[:8].upper()}"
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.passenger_reference + " - " + self.passenger_name


# 5. SEAT MODEL
class Seat(models.Model):

    CLASS_CHOICES = [
        ('SL', 'Sleeper'),
        ('3A', 'AC 3 Tier'),
        ('2A', 'AC 2 Tier'),
        ('1A', 'First AC'),
    ]

    seat_reference = models.CharField(
        max_length=10,
        unique=True,
        editable=False,
        blank=True
    )

    train = models.ForeignKey(
        Train,
        on_delete=models.PROTECT,
        related_name='seats'
    )

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='allocated_seats'
    )
    passenger = models.OneToOneField(
        Passenger,
        on_delete=models.CASCADE,
        related_name='allocated_seat',
        null=True,
        blank=True
    )

    journey_date = models.DateField()
    coach = models.CharField(max_length=10)
    seat_number = models.CharField(max_length=10)

    seat_class = models.CharField(
        max_length=2,
        choices=CLASS_CHOICES
    )

    def save(self, *args, **kwargs):
        if not self.seat_reference:
            self.seat_reference = (
                f"S{uuid.uuid4().hex[:8].upper()}"
            )
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'train',
                    'journey_date',
                    'coach',
                    'seat_number'
                ],
                name='unique_train_seat_per_journey'
            )
        ]

    def __str__(self):
        return (
            f"{self.seat_reference} - "
            f"{self.coach}-{self.seat_number}"
        )


# 6. PAYMENT MODEL
class Payment(models.Model):

    METHOD_CHOICES = [
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('CASH', 'Cash'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Successful'),
        ('FAILED', 'Failed'),
    ]

    payment_reference = models.CharField(
        max_length=12,
        unique=True,
        editable=False,
        blank=True
    )

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name='payment'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=10,
        choices=METHOD_CHOICES
    )

    payment_status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    transaction_id = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )

    payment_date = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if not self.payment_reference:
            self.payment_reference = (
                f"PAY{uuid.uuid4().hex[:8].upper()}"
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.payment_reference


# 7. TICKET MODEL
class Ticket(models.Model):

    STATUS_CHOICES = [
        ('VALID', 'Valid'),
        ('CANCELLED', 'Cancelled'),
    ]

    ticket_number = models.CharField(
        max_length=20,
        unique=True,
        default=generate_ticket_number
    )

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='tickets'
    )

    passenger = models.OneToOneField(
        Passenger,
        on_delete=models.CASCADE,
        related_name='ticket'
    )

    seat = models.OneToOneField(
        Seat,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ticket'
    )

    issued_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='VALID'
    )

    def __str__(self):
        return self.ticket_number


# 8. DOCUMENT MODEL
class Document(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='documents/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# 9. PROFILE MODEL
class Profile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    profile_image = models.ImageField(
        upload_to='profile_images/',
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.user.username}'s Profile"
