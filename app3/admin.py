
from django.contrib import admin

from .models import (
    Train,
    Station,
    TrainStop,
    Booking,
    Passenger,
    Seat,
    Payment,
    Ticket,
    Document
)


# -----------------------------------
# TRAIN STOP INLINE
# -----------------------------------

class TrainStopInline(admin.TabularInline):

    model = TrainStop
    extra = 1
    ordering = ('stop_order',)


# -----------------------------------
# TRAIN ADMIN
# -----------------------------------

@admin.register(Train)
class TrainAdmin(admin.ModelAdmin):

    list_display = (
        'number',
        'name',
        'source',
        'destination',
        'departure',
        'fare'
    )

    search_fields = (
        'number',
        'name',
        'source',
        'destination'
    )

    ordering = ('number',)

    inlines = [TrainStopInline]


# -----------------------------------
# STATION ADMIN
# -----------------------------------

@admin.register(Station)
class StationAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'city'
    )

    search_fields = (
        'name',
        'city'
    )

    ordering = ('name',)


# -----------------------------------
# TRAIN STOP ADMIN
# -----------------------------------

@admin.register(TrainStop)
class TrainStopAdmin(admin.ModelAdmin):

    list_display = (
        'train',
        'station',
        'stop_order'
    )

    list_filter = (
        'train',
    )

    search_fields = (
        'train__name',
        'station__name'
    )

    ordering = (
        'train',
        'stop_order'
    )


# -----------------------------------
# PASSENGER INLINE
# -----------------------------------

class PassengerInline(admin.TabularInline):

    model = Passenger
    extra = 0


# -----------------------------------
# SEAT INLINE
# -----------------------------------

class SeatInline(admin.TabularInline):

    model = Seat
    extra = 0


# -----------------------------------
# PAYMENT INLINE
# -----------------------------------

class PaymentInline(admin.StackedInline):

    model = Payment
    extra = 0
    max_num = 1


# -----------------------------------
# TICKET INLINE
# -----------------------------------

class TicketInline(admin.TabularInline):

    model = Ticket
    extra = 0


# -----------------------------------
# BOOKING ADMIN
# -----------------------------------

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):

    list_display = (
        'booking_reference',
        'user',
        'train',
        'journey_date',
        'status',
        'booked_at'
    )

    list_filter = (
        'status',
        'journey_date',
        'train'
    )

    search_fields = (
        'booking_reference',
        'user__username',
        'contact_email',
        'train__name'
    )

    ordering = ('-booked_at',)

    inlines = [
        PassengerInline,
        SeatInline,
        PaymentInline,
        TicketInline
    ]


# -----------------------------------
# PASSENGER ADMIN
# -----------------------------------

@admin.register(Passenger)
class PassengerAdmin(admin.ModelAdmin):

    list_display = (
        'passenger_reference',
        'passenger_name',
        'booking',
        'age',
        'gender'
    )

    list_filter = (
        'gender',
    )

    search_fields = (
        'passenger_reference',
        'passenger_name',
        'booking__booking_reference'
    )


# -----------------------------------
# SEAT ADMIN
# -----------------------------------

@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):

    list_display = (
        'seat_reference',
        'train',
        'booking',
        'journey_date',
        'coach',
        'seat_number',
        'seat_class'
    )

    list_filter = (
        'train',
        'journey_date',
        'seat_class'
    )

    search_fields = (
        'seat_reference',
        'coach',
        'seat_number',
        'booking__booking_reference'
    )


# -----------------------------------
# PAYMENT ADMIN
# -----------------------------------

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'payment_reference',
        'booking',
        'amount',
        'payment_method',
        'payment_status',
        'payment_date'
    )

    list_filter = (
        'payment_method',
        'payment_status'
    )

    search_fields = (
        'payment_reference',
        'transaction_id',
        'booking__booking_reference'
    )


# -----------------------------------
# TICKET ADMIN
# -----------------------------------

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):

    list_display = (
        'ticket_number',
        'booking',
        'passenger',
        'seat',
        'status',
        'issued_at'
    )

    list_filter = (
        'status',
        'issued_at'
    )

    search_fields = (
        'ticket_number',
        'booking__booking_reference',
        'passenger__passenger_name'
    )


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'uploaded_at')
    search_fields = ('title', 'description')
    ordering = ('-uploaded_at',)
