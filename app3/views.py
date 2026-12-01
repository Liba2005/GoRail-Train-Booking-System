
from functools import wraps
from uuid import uuid4
import mimetypes

from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group, User
from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse
from django.db import transaction, IntegrityError, models
from django.views.decorators.http import require_POST
from django.db.models import Q

from datetime import datetime, timedelta, time
from django.utils import timezone

from io import BytesIO
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.lib.utils import simpleSplit

from .forms import SignupForm, BookingForm, PassengerFormSet
from .models import (
    Train, Booking, Passenger, Seat, Payment,
    Ticket, Document, Profile
)


# -----------------------------------
# PROFILE IMAGE FORM
# -----------------------------------

class ProfileImageForm(forms.Form):

    profile_image = forms.ImageField(
        required=True,
        error_messages={
            'required': 'Please select a profile image.',
            'invalid': 'Please upload a valid image file.'
        }
    )


# -----------------------------------
# USER DETAILS FORM
# -----------------------------------

class UserDetailsForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        labels = {
            'first_name': 'First Name',
            'last_name': 'Last Name',
            'email': 'Email Address'
        }


# -----------------------------------
# ROLE CHECKING DECORATOR
# -----------------------------------

def role_required(role):

    def decorator(view_func):

        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):

            if (
                request.user.is_superuser
                or request.user.groups.filter(name=role).exists()
            ):
                return view_func(request, *args, **kwargs)

            return render(
                request,
                'app3/access_denied.html',
                status=403
            )

        return wrapper

    return decorator


# -----------------------------------
# SIGNUP
# -----------------------------------

def signup(request):

    if request.method == 'POST':

        form = SignupForm(request.POST)

        if form.is_valid():

            user = form.save()

            user_group, created = Group.objects.get_or_create(
                name='User'
            )

            user.groups.add(user_group)

            Profile.objects.get_or_create(user=user)

            login(request, user)

            messages.success(
                request,
                'Account created successfully!'
            )

            return redirect('user_dashboard')

    else:
        form = SignupForm()

    return render(
        request,
        'app3/signup.html',
        {'form': form}
    )


# -----------------------------------
# LOGIN
# -----------------------------------

def user_login(request):

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()
            login(request, user)

            if (
                user.is_superuser
                or user.groups.filter(name='Admin').exists()
            ):
                return redirect('admin_dashboard')

            elif user.groups.filter(name='User').exists():
                return redirect('user_dashboard')

            return render(
                request,
                'app3/access_denied.html',
                status=403
            )

    else:
        form = AuthenticationForm()

    return render(
        request,
        'app3/login.html',
        {'form': form}
    )


# -----------------------------------
# LOGOUT
# -----------------------------------

def user_logout(request):

    if request.method == 'POST':

        logout(request)

        messages.success(
            request,
            'You have been logged out.'
        )

        return redirect('login')

    return redirect('trains')



# -----------------------------------
# ADMIN DASHBOARD
# -----------------------------------

@role_required('Admin')
def admin_dashboard(request):

    search_query = request.GET.get('q', '').strip()
    search_results = Passenger.objects.none()

    if search_query:

        search_results = Passenger.objects.filter(
            Q(passenger_name__icontains=search_query) |
            Q(passenger_reference__icontains=search_query) |
            Q(booking__booking_reference__icontains=search_query) |
            Q(allocated_seat__seat_reference__icontains=search_query) |
            Q(ticket__seat__seat_reference__icontains=search_query) |
            Q(ticket__ticket_number__icontains=search_query) |
            Q(booking__payment__payment_reference__icontains=search_query)
        ).select_related(
            'booking',
            'booking__train',
            'booking__payment',
            'allocated_seat',
            'ticket',
            'ticket__seat'
        ).distinct()

    return render(
        request,
        'app3/admin_dashboard.html',
        {
            'train_count': Train.objects.count(),
            'booking_count': Booking.objects.count(),
            'passenger_count': Passenger.objects.count(),
            'seat_count': Seat.objects.count(),
            'payment_count': Payment.objects.count(),
            'ticket_count': Ticket.objects.count(),
            'search_query': search_query,
            'search_results': search_results
        }
    )



# -----------------------------------
# USER DASHBOARD
# -----------------------------------


@role_required('User')
def user_dashboard(request):

    bookings = Booking.objects.filter(
        user=request.user
    ).select_related(
        'train',
        'payment'
    ).prefetch_related(
        'passengers__ticket__seat',
        'passengers__allocated_seat'
    ).order_by('-booked_at')

    # Resolve seat details for both old and new bookings
    for booking in bookings:

        for passenger in booking.passengers.all():

            direct_seat = getattr(
                passenger,
                'allocated_seat',
                None
            )

            ticket = getattr(
                passenger,
                'ticket',
                None
            )

            ticket_seat = ticket.seat if ticket else None

            passenger.display_seat = direct_seat or ticket_seat

    return render(
        request,
        'app3/user_dashboard.html',
        {'bookings': bookings}
    )



# -----------------------------------
# PROFILE MANAGEMENT
# -----------------------------------

@login_required
def manage_profile(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == 'POST':

        action = request.POST.get('action')

        # REMOVE PROFILE IMAGE
        if action == 'remove':

            if profile.profile_image:

                profile.profile_image.delete(save=False)
                profile.profile_image = None

                profile.save(
                    update_fields=['profile_image']
                )

                messages.success(
                    request,
                    'Profile image removed successfully.'
                )

            else:

                messages.info(
                    request,
                    'You do not have a profile image to remove.'
                )

            return redirect('manage_profile')

        # UPDATE PERSONAL DETAILS
        elif action == 'update_details':

            details_form = UserDetailsForm(
                request.POST,
                instance=request.user
            )

            image_form = ProfileImageForm()

            if details_form.is_valid():

                details_form.save()

                messages.success(
                    request,
                    'Your profile details have been updated successfully.'
                )

                return redirect('manage_profile')

            else:

                messages.error(
                    request,
                    'Please correct the errors in your details.'
                )

        # UPLOAD OR REPLACE PROFILE IMAGE
        else:

            image_form = ProfileImageForm(
                request.POST,
                request.FILES
            )

            details_form = UserDetailsForm(
                instance=request.user
            )

            if image_form.is_valid():

                old_image_name = (
                    profile.profile_image.name
                    if profile.profile_image
                    else None
                )

                profile.profile_image = (
                    image_form.cleaned_data['profile_image']
                )

                profile.save()

                # Delete previous image after replacement
                if (
                    old_image_name
                    and old_image_name != profile.profile_image.name
                ):

                    profile.profile_image.storage.delete(
                        old_image_name
                    )

                messages.success(
                    request,
                    'Profile image uploaded successfully.'
                )

                return redirect('manage_profile')

            else:

                messages.error(
                    request,
                    'Please select a valid image.'
                )

    else:

        image_form = ProfileImageForm()

        details_form = UserDetailsForm(
            instance=request.user
        )

    return render(
        request,
        'app3/profile.html',
        {
            'profile': profile,
            'form': image_form,
            'details_form': details_form
        }
    )


# -----------------------------------
# HOME PAGE
# -----------------------------------

@login_required
def index(request):

    documents = Document.objects.all().order_by('-uploaded_at')

    context = {
        'title': 'Online Train Ticket Booking System',
        'message': 'Book your train tickets easily and quickly',
        'services': [
            'Easy online cancellation and refund',
            '24/7 customer support',
            'Instant ticket confirmation'
        ],
        'notice': 'Please carry your original ID proof while traveling.',
        'documents': documents
    }

    return render(
        request,
        'app3/index.html',
        context
    )


# -----------------------------------
# VIEW DOCUMENT
# -----------------------------------

def view_document(request, id):

    document = get_object_or_404(Document, id=id)

    if not document.file:
        raise Http404('Document file not found.')

    content_type, encoding = mimetypes.guess_type(
        document.file.name
    )

    return FileResponse(
        document.file.open('rb'),
        as_attachment=False,
        filename=document.file.name.rsplit('/', 1)[-1],
        content_type=content_type or 'application/octet-stream'
    )


# -----------------------------------
# DOWNLOAD DOCUMENT
# -----------------------------------

def download_document(request, id):

    document = get_object_or_404(Document, id=id)

    if not document.file:
        raise Http404('Document file not found.')

    content_type, encoding = mimetypes.guess_type(
        document.file.name
    )

    return FileResponse(
        document.file.open('rb'),
        as_attachment=True,
        filename=document.file.name.rsplit('/', 1)[-1],
        content_type=content_type or 'application/octet-stream'
    )



# -----------------------------------
# READ: VIEW TRAINS WITH SEARCH & FILTERS
# -----------------------------------

from django.http import JsonResponse
from django.template.loader import render_to_string


def trains(request):

    train_list = Train.objects.all().prefetch_related(
        'train_stops__station'
    )

    # SEARCH BY TRAIN NUMBER OR NAME
    search_query = request.GET.get('q', '').strip()

    if search_query:
        train_list = train_list.filter(
            models.Q(number__icontains=search_query)
            | models.Q(name__icontains=search_query)
            | models.Q(source__icontains=search_query)
            | models.Q(destination__icontains=search_query)
        )

    # FILTER BY SOURCE
    source = request.GET.get('source', '').strip()

    if source:
        train_list = train_list.filter(
            source__icontains=source
        )

    # FILTER BY DESTINATION
    destination = request.GET.get('destination', '').strip()

    if destination:
        train_list = train_list.filter(
            destination__icontains=destination
        )

    # FILTER BY MAXIMUM FARE
    max_fare = request.GET.get('max_fare', '').strip()

    if max_fare:
        try:
            max_fare_value = float(max_fare)

            if max_fare_value < 0:
                raise ValueError

            train_list = train_list.filter(
                fare__lte=max_fare_value
            )

        except ValueError:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Please enter a valid non-negative maximum fare.'
                }, status=400)

            messages.error(
                request,
                'Please enter a valid non-negative maximum fare.'
            )

            train_list = train_list.none()

    # SORTING
    sort_option = request.GET.get('sort', '')

    if sort_option == 'fare_asc':
        train_list = train_list.order_by('fare', 'number')

    elif sort_option == 'fare_desc':
        train_list = train_list.order_by('-fare', 'number')

    elif sort_option == 'departure':
        train_list = train_list.order_by('departure', 'number')

    else:
        train_list = train_list.order_by('number')

    # CHECK ADMIN STATUS
    is_admin = (
        request.user.is_authenticated
        and (
            request.user.is_superuser
            or request.user.groups.filter(name='Admin').exists()
        )
    )

    # FETCH API JSON RESPONSE
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':

        html = render_to_string(
            'app3/partials/train_results.html',
            {
                'train_list': train_list,
                'is_admin': is_admin,
                'user': request.user
            },
            request=request
        )

        return JsonResponse({
            'success': True,
            'html': html
        })

    # NORMAL PAGE RESPONSE
    return render(
        request,
        'app3/trains.html',
        {
            'train_list': train_list,
            'is_admin': is_admin
        }
    )


# -----------------------------------
# CREATE: ADD TRAIN
# -----------------------------------

@role_required('Admin')
def add_train(request):

    if request.method == 'POST':

        try:

            Train.objects.create(
                number=request.POST['number'],
                name=request.POST['name'],
                source=request.POST['source'],
                destination=request.POST['destination'],
                departure=request.POST['departure'],
                fare=int(request.POST['fare'])
            )

            messages.success(
                request,
                'Train added successfully!'
            )

            return redirect('trains')

        except ValueError:

            messages.error(
                request,
                'Please enter a valid fare.'
            )

        except IntegrityError:

            messages.error(
                request,
                'This train number already exists.'
            )

    return render(
        request,
        'app3/add_train.html'
    )


# -----------------------------------
# UPDATE: UPDATE TRAIN
# -----------------------------------

@role_required('Admin')
def update_train(request, id):

    train = get_object_or_404(Train, id=id)

    if request.method == 'POST':

        try:

            train.number = request.POST['number']
            train.name = request.POST['name']
            train.source = request.POST['source']
            train.destination = request.POST['destination']
            train.departure = request.POST['departure']
            train.fare = int(request.POST['fare'])

            train.save()

            messages.success(
                request,
                'Train updated successfully!'
            )

            return redirect('trains')

        except ValueError:

            messages.error(
                request,
                'Please enter a valid fare.'
            )

        except IntegrityError:

            messages.error(
                request,
                'This train number already exists.'
            )

    return render(
        request,
        'app3/update_train.html',
        {'train': train}
    )


# -----------------------------------
# DELETE: DELETE TRAIN
# -----------------------------------

@role_required('Admin')
@require_POST
def delete_train(request, id):

    train = get_object_or_404(Train, id=id)
    train.delete()

    messages.success(
        request,
        'Train deleted successfully!'
    )

    return redirect('trains')


# -----------------------------------
# MULTIPLE PASSENGER BOOKING
# -----------------------------------


# -----------------------------------
# MULTIPLE PASSENGER BOOKING
# -----------------------------------

@login_required
def booking(request):

    train_list = Train.objects.all().order_by('number')

    visits = request.session.get('booking_visits', 0)

    if request.method == 'GET':

        visits += 1
        request.session['booking_visits'] = visits

        preferred_train_id = request.COOKIES.get(
            'preferred_train'
        )

        initial = {}

        if preferred_train_id:
            preferred_train = Train.objects.filter(
                id=preferred_train_id
            ).first()

            if preferred_train:
                initial['train'] = preferred_train.id

        booking_form = BookingForm(initial=initial)

        passenger_formset = PassengerFormSet(
            instance=Booking()
        )

    else:

        booking_form = BookingForm(request.POST)

        booking_instance = Booking(user=request.user)

        passenger_formset = PassengerFormSet(
            request.POST,
            request.FILES,
            instance=booking_instance
        )

        if (
            booking_form.is_valid()
            and passenger_formset.is_valid()
        ):

            selected_train = booking_form.cleaned_data['train']
            journey_date = booking_form.cleaned_data['journey_date']

            current_time = timezone.now()
            today = timezone.localdate()

            booking_allowed = True

            # CHECK 1: PREVENT PAST JOURNEY DATES
            if journey_date < today:

                messages.error(
                    request,
                    'You cannot book tickets for past dates.'
                )

                booking_allowed = False

            # CHECK 2: PREVENT BOOKING WITHIN 3 HOURS OF DEPARTURE
            elif journey_date == today:

                departure_time = datetime.strptime(
                    str(selected_train.departure),
                    '%H:%M'
                ).time()

                departure_datetime = timezone.make_aware(
                    datetime.combine(
                        journey_date,
                        departure_time
                    ),
                    timezone.get_current_timezone()
                )

                booking_deadline = (
                    departure_datetime - timedelta(hours=3)
                )

                if current_time >= booking_deadline:

                    messages.error(
                        request,
                        (
                            'Booking is closed for this train. '
                            'Tickets must be booked at least '
                            '3 hours before departure.'
                        )
                    )

                    booking_allowed = False

            # SAVE BOOKING ONLY IF VALID
            if booking_allowed:
                try:
                    with transaction.atomic():

                        new_booking = booking_form.save(commit=False)


                        new_booking.user = request.user
                        new_booking.status = 'PENDING'
                        new_booking.save()

                        new_booking.refresh_from_db()


                        passenger_formset.instance = new_booking
                        passenger_formset.save()

                        passengers = list(
                            new_booking.passengers.all()
                        )

                        total_amount = (
                            new_booking.train.fare * len(passengers)
                        )

                        payment_method = booking_form.cleaned_data.get(
                            'payment_method'
                        )

                        if payment_method:

                            Payment.objects.create(
                                booking=new_booking,
                                amount=total_amount,
                                payment_method=payment_method,
                                payment_status='PENDING'
                            )

                        request.session['last_booking_id'] = (
                            new_booking.id
                        )

                        request.session['last_train_id'] = (
                            new_booking.train.id
                        )

                    messages.success(
                        request,
                        (
                            f'Booking {new_booking.booking_reference} '
                            'submitted successfully. '
                            'Your booking is currently pending.'
                        )
                    )

                    response = redirect('user_dashboard')

                    response.set_cookie(
                        'preferred_train',
                        str(new_booking.train.id),
                        max_age=30 * 24 * 60 * 60,
                        httponly=True,
                        samesite='Lax'
                    )

                    return response

                except IntegrityError:

                    messages.error(
                        request,
                        'Unable to save the booking. Please try again.'
                    )

        else:

            messages.error(
                request,
                'Please correct the errors in the booking form.'
            )

    preferred_train = None

    preferred_train_id = request.COOKIES.get(
        'preferred_train'
    )

    if preferred_train_id:

        preferred_train = Train.objects.filter(
            id=preferred_train_id
        ).first()

    return render(
        request,
        'app3/booking.html',
        {
            'booking_form': booking_form,
            'passenger_formset': passenger_formset,
            'train_list': train_list,
            'visits': visits,
            'preferred_train': preferred_train
        }
    )


# -----------------------------------
# CANCEL BOOKING
# -----------------------------------

@login_required
@require_POST
def cancel_booking(request, id):

    booking = get_object_or_404(
        Booking,
        id=id,
        user=request.user
    )

    if booking.status == 'CANCELLED':

        messages.warning(
            request,
            'This booking is already cancelled.'
        )

        return redirect('user_dashboard')

    with transaction.atomic():

        booking.status = 'CANCELLED'

        booking.save(
            update_fields=['status']
        )

        booking.tickets.update(
            status='CANCELLED'
        )

        booking.allocated_seats.all().delete()

    messages.success(
        request,
        'Booking cancelled successfully.'
    )

    return redirect('user_dashboard')


# -----------------------------------
# DOWNLOAD PASSENGER ID PROOF
# -----------------------------------

@login_required
def download_id_proof(request, id):

    passenger = get_object_or_404(
        Passenger,
        id=id
    )

    is_admin = (
        request.user.is_superuser
        or request.user.groups.filter(name='Admin').exists()
    )

    if (
        passenger.booking.user != request.user
        and not is_admin
    ):

        return render(
            request,
            'app3/access_denied.html',
            status=403
        )

    if not passenger.id_proof:
        raise Http404('ID proof not found.')

    return FileResponse(
        passenger.id_proof.open('rb'),
        as_attachment=True
    )


# -----------------------------------
# ADMIN BOOKINGS PAGE
# -----------------------------------

@role_required('Admin')
def admin_bookings(request):

    if request.method == 'POST':

        booking_id = request.POST.get('booking_id')
        new_status = request.POST.get('status')

        allowed_statuses = [
            'PENDING',
            'CONFIRMED',
            'CANCELLED'
        ]

        if new_status not in allowed_statuses:

            messages.error(
                request,
                'Invalid booking status selected.'
            )

            return redirect('admin_bookings')

        booking = get_object_or_404(
            Booking,
            id=booking_id
        )

        if booking.status == 'CANCELLED' and new_status != 'CANCELLED':

            messages.error(
                request,
                'A cancelled booking cannot be reactivated.'
            )

            return redirect('admin_bookings')

        if booking.status == new_status:

            messages.info(
                request,
                'The booking already has this status.'
            )

            return redirect('admin_bookings')

        with transaction.atomic():

            booking.status = new_status

            booking.save(
                update_fields=['status']
            )

            if new_status == 'CANCELLED':

                booking.tickets.update(
                    status='CANCELLED'
                )

                booking.allocated_seats.all().delete()

        messages.success(
            request,
            f'Booking {booking.booking_reference} status updated to {new_status}.'
        )

        return redirect('admin_bookings')

    bookings = Booking.objects.select_related(
        'user',
        'train',
        'payment'
    ).prefetch_related(
        'passengers__ticket__seat',
        'passengers__allocated_seat',
        'allocated_seats',
        'tickets'
    ).order_by('-booked_at')
    return render(
        request,
        'app3/admin_bookings.html',
        {'bookings': bookings}
    )


# -----------------------------------
# CLEAR PREFERRED TRAIN COOKIE
# -----------------------------------

@login_required
def clear_preferred_train(request):

    response = redirect('booking')
    response.delete_cookie('preferred_train')

    return response



# -----------------------------------
# DOWNLOAD TRAIN TICKET PDF
# -----------------------------------

@login_required
def download_ticket(request, id):

    # Fetch only the logged-in user's ticket
    ticket = get_object_or_404(
        Ticket.objects.select_related(
            'booking__user',
            'booking__train',
            'passenger',
            'seat'
        ),
        id=id,
        booking__user=request.user
    )

    # Check booking and ticket status
    if (
        ticket.booking.status != 'CONFIRMED'
        or ticket.status != 'VALID'
    ):

        messages.warning(
            request,
            'This ticket is not available for download.'
        )

        return redirect('user_dashboard')

    booking = ticket.booking
    train = booking.train
    passenger = ticket.passenger
    seat = ticket.seat

    # Create PDF in memory
    buffer = BytesIO()

    pdf = pdf_canvas.Canvas(
        buffer,
        pagesize=A4
    )

    width, height = A4

    # Starting position
    y = height - 60

    # Helper function to write text
    def write_line(label, value):

        nonlocal y

        text = f'{label}: {value}'

        lines = simpleSplit(
            text,
            'Helvetica',
            10,
            width - 100
        )

        for line in lines:

            if y < 60:
                pdf.showPage()
                y = height - 60

            pdf.setFont('Helvetica', 10)
            pdf.drawString(50, y, line)

            y -= 22

    # GoRail heading
    pdf.setFont('Helvetica-Bold', 24)
    pdf.drawCentredString(
        width / 2,
        y,
        'GoRail'
    )

    y -= 25

    pdf.setFont('Helvetica', 11)
    pdf.drawCentredString(
        width / 2,
        y,
        'ONLINE TRAIN TICKET'
    )

    y -= 35

    pdf.line(50, y, width - 50, y)

    y -= 35

    # Ticket details
    pdf.setFont('Helvetica-Bold', 14)
    pdf.drawString(
        50,
        y,
        'TICKET DETAILS'
    )

    y -= 30

    write_line(
        'Ticket Number',
        ticket.ticket_number
    )

    write_line(
        'Booking Reference',
        booking.booking_reference
    )

    write_line(
        'Ticket Status',
        ticket.get_status_display()
    )

    write_line(
        'Booking Status',
        booking.get_status_display()
    )

    write_line(
        'Ticket Issued On',
        ticket.issued_at.strftime('%d-%m-%Y %H:%M')
    )

    y -= 10

    # Train details
    pdf.setFont('Helvetica-Bold', 14)
    pdf.drawString(
        50,
        y,
        'TRAIN DETAILS'
    )

    y -= 30

    write_line(
        'Train Number',
        train.number
    )

    write_line(
        'Train Name',
        train.name
    )

    write_line(
        'Source',
        train.source
    )

    write_line(
        'Destination',
        train.destination
    )

    write_line(
        'Departure',
        train.departure
    )

    write_line(
        'Journey Date',
        booking.journey_date.strftime('%d-%m-%Y')
    )

    y -= 10

    # Passenger details
    pdf.setFont('Helvetica-Bold', 14)
    pdf.drawString(
        50,
        y,
        'PASSENGER DETAILS'
    )

    y -= 30

    write_line(
        'Passenger Reference',
        passenger.passenger_reference
    )

    write_line(
        'Passenger Name',
        passenger.passenger_name
    )

    write_line(
        'Age',
        passenger.age
    )

    write_line(
        'Gender',
        passenger.gender
    )

    y -= 10

    # Seat details
    pdf.setFont('Helvetica-Bold', 14)
    pdf.drawString(
        50,
        y,
        'SEAT DETAILS'
    )

    y -= 30

    if seat:

        write_line(
            'Coach',
            seat.coach
        )

        write_line(
            'Seat Number',
            seat.seat_number
        )

        write_line(
            'Seat Class',
            seat.seat_class
        )

    else:

        write_line(
            'Seat Allocation',
            'Not yet allocated'
        )

    y -= 20

    pdf.line(50, y, width - 50, y)

    y -= 30

    pdf.setFont('Helvetica-Bold', 10)
    pdf.drawCentredString(
        width / 2,
        y,
        'Please carry a valid original ID proof during your journey.'
    )

    y -= 20

    pdf.setFont('Helvetica', 9)
    pdf.drawCentredString(
        width / 2,
        y,
        'Thank you for choosing GoRail!'
    )

    # Finish PDF
    pdf.save()

    buffer.seek(0)

    # Return downloadable PDF
    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="GoRail_Ticket_{ticket.ticket_number}.pdf"'
    )

    buffer.close()

    return response




# -----------------------------------
# AUTOMATIC SEAT ALLOCATION
# -----------------------------------

@role_required('Admin')
@require_POST
def auto_allocate_seat(request, booking_id, passenger_id):

    booking = get_object_or_404(Booking, id=booking_id)

    passenger = get_object_or_404(
        Passenger,
        id=passenger_id,
        booking=booking
    )

    if booking.status != 'CONFIRMED':
        messages.error(
            request,
            'Please confirm the booking before allocating seats.'
        )
        return redirect('admin_bookings')

    # Use the class selected by the passenger
    seat_class = booking.preferred_seat_class

    valid_classes = dict(Seat.CLASS_CHOICES)

    if seat_class not in valid_classes:
        messages.error(
            request,
            'This booking has no valid preferred seat class. '
            'Please update the booking first.'
        )
        return redirect('admin_bookings')

    if Seat.objects.filter(passenger=passenger).exists():
        messages.warning(
            request,
            f'A seat is already allocated to {passenger.passenger_name}.'
        )
        return redirect('admin_bookings')

    if Ticket.objects.filter(passenger=passenger).exists():
        messages.warning(
            request,
            'A ticket already exists for this passenger.'
        )
        return redirect('admin_bookings')

    # Coach prefixes based on seat class
    coach_prefixes = {
        'SL': 'S',
        '3A': 'B',
        '2A': 'A',
        '1A': 'H'
    }

    prefix = coach_prefixes[seat_class]

    try:

        with transaction.atomic():

            allocated_seat = None

            for coach_number in range(1, 13):

                coach = f'{prefix}{coach_number}'

                for seat_number in range(1, 73):

                    seat_number_text = str(seat_number)

                    seat_exists = Seat.objects.filter(
                        train=booking.train,
                        journey_date=booking.journey_date,
                        coach=coach,
                        seat_number=seat_number_text
                    ).exists()

                    if not seat_exists:

                        allocated_seat = Seat.objects.create(
                            train=booking.train,
                            booking=booking,
                            passenger=passenger,
                            journey_date=booking.journey_date,
                            coach=coach,
                            seat_number=seat_number_text,
                            seat_class=seat_class
                        )

                        break

                if allocated_seat:
                    break

            if not allocated_seat:
                messages.error(
                    request,
                    'No available seat found for the preferred class.'
                )
                return redirect('admin_bookings')

        messages.success(
            request,
            (
                f'Seat {allocated_seat.coach}-'
                f'{allocated_seat.seat_number} allocated to '
                f'{passenger.passenger_name} successfully.'
            )
        )

    except IntegrityError:
        messages.error(
            request,
            'This seat was allocated by another request. Please try again.'
        )

    return redirect('admin_bookings')


# -----------------------------------
# MANUAL SEAT ALLOCATION
# -----------------------------------

@role_required('Admin')
@require_POST
def manual_allocate_seat(request, booking_id, passenger_id):

    booking = get_object_or_404(Booking, id=booking_id)

    passenger = get_object_or_404(
        Passenger,
        id=passenger_id,
        booking=booking
    )

    if booking.status != 'CONFIRMED':
        messages.error(
            request,
            'Please confirm the booking before allocating seats.'
        )
        return redirect('admin_bookings')

    # Use the class selected by the passenger
    seat_class = booking.preferred_seat_class

    valid_classes = dict(Seat.CLASS_CHOICES)

    if seat_class not in valid_classes:
        messages.error(
            request,
            'This booking has no valid preferred seat class. '
            'Please update the booking first.'
        )
        return redirect('admin_bookings')

    if Seat.objects.filter(passenger=passenger).exists():
        messages.warning(
            request,
            f'A seat is already allocated to {passenger.passenger_name}.'
        )
        return redirect('admin_bookings')

    if Ticket.objects.filter(passenger=passenger).exists():
        messages.warning(
            request,
            'A ticket already exists for this passenger.'
        )
        return redirect('admin_bookings')

    coach = request.POST.get('coach', '').strip().upper()

    seat_number = request.POST.get(
        'seat_number',
        ''
    ).strip()

    if not coach or not seat_number:
        messages.error(
            request,
            'Please enter both coach and seat number.'
        )
        return redirect('admin_bookings')

    if len(coach) > 10 or len(seat_number) > 10:
        messages.error(
            request,
            'Coach or seat number is too long.'
        )
        return redirect('admin_bookings')

    # Ensure coach matches the passenger's preferred class
    coach_prefixes = {
        'SL': 'S',
        '3A': 'B',
        '2A': 'A',
        '1A': 'H'
    }

    expected_prefix = coach_prefixes[seat_class]

    if not coach.startswith(expected_prefix):
        messages.error(
            request,
            (
                f'Invalid coach for {valid_classes[seat_class]}. '
                f'The coach must start with {expected_prefix}.'
            )
        )
        return redirect('admin_bookings')

    try:

        with transaction.atomic():

            Seat.objects.create(
                train=booking.train,
                booking=booking,
                passenger=passenger,
                journey_date=booking.journey_date,
                coach=coach,
                seat_number=seat_number,
                seat_class=seat_class
            )

        messages.success(
            request,
            (
                f'Seat {coach}-{seat_number} allocated to '
                f'{passenger.passenger_name} successfully.'
            )
        )

    except IntegrityError:
        messages.error(
            request,
            (
                'This seat is already allocated for this train '
                'and journey date. Please choose another seat.'
            )
        )

    return redirect('admin_bookings')


# -----------------------------------
# GENERATE PASSENGER TICKET
# -----------------------------------

@role_required('Admin')
@require_POST
def generate_ticket(request, booking_id, passenger_id):

    booking = get_object_or_404(Booking, id=booking_id)

    passenger = get_object_or_404(
        Passenger,
        id=passenger_id,
        booking=booking
    )

    if booking.status != 'CONFIRMED':
        messages.error(
            request,
            'Please confirm the booking before generating tickets.'
        )
        return redirect('admin_bookings')

    seat = Seat.objects.filter(
        booking=booking,
        passenger=passenger
    ).first()

    if not seat:
        messages.error(
            request,
            f'Please allocate a seat to {passenger.passenger_name} first.'
        )
        return redirect('admin_bookings')

    if seat.seat_class != booking.preferred_seat_class:
        messages.error(
            request,
            'The allocated seat does not match the preferred seat class.'
        )
        return redirect('admin_bookings')

    if Ticket.objects.filter(passenger=passenger).exists():
        messages.warning(
            request,
            f'A ticket already exists for {passenger.passenger_name}.'
        )
        return redirect('admin_bookings')

    try:

        with transaction.atomic():

            ticket = Ticket.objects.create(
                booking=booking,
                passenger=passenger,
                seat=seat,
                status='VALID'
            )

        messages.success(
            request,
            (
                f'Ticket {ticket.ticket_number} generated successfully '
                f'for {passenger.passenger_name}.'
            )
        )

    except IntegrityError:
        messages.error(
            request,
            'Unable to generate the ticket. Please check the allocation.'
        )

    return redirect('admin_bookings')
