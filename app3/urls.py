
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [
    path('', views.index, name='index'),
    path('trains/', views.trains, name='trains'),
    path('booking/', views.booking, name='booking'),

    # Train management
    path('trains/add/', views.add_train, name='add_train'),
    path('trains/update/<int:id>/', views.update_train, name='update_train'),
    path('trains/delete/<int:id>/', views.delete_train, name='delete_train'),

    # Authentication
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Dashboards
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('user-dashboard/', views.user_dashboard, name='user_dashboard'),

    # Profile image management
    path('profile/', views.manage_profile, name='manage_profile'),

    # Booking management
    path('admin-bookings/', views.admin_bookings, name='admin_bookings'),
    path('booking/cancel/<int:id>/', views.cancel_booking, name='cancel_booking'),

    # Ticket download
    path(
        'ticket/download/<int:id>/',
        views.download_ticket,
        name='download_ticket'
    ),

    # Document viewing and downloading
    path(
        'documents/view/<int:id>/',
        views.view_document,
        name='view_document'
    ),
    path(
        'documents/download/<int:id>/',
        views.download_document,
        name='download_document'
    ),

    # Password reset
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='app3/password_reset.html'
        ),
        name='password_reset'
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='app3/password_reset_done.html'
        ),
        name='password_reset_done'
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='app3/password_reset_confirm.html'
        ),
        name='password_reset_confirm'
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='app3/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),

    # ID proof download
    path(
        'download-id-proof/<int:id>/',
        views.download_id_proof,
        name='download_id_proof'
    ),

    # Preferred train
    path(
        'clear-preferred-train/',
        views.clear_preferred_train,
        name='clear_preferred_train'
    ),


    # Seat allocation
    path(
        'manage-bookings/<int:booking_id>/passenger/<int:passenger_id>/auto-allocate/',
        views.auto_allocate_seat,
        name='auto_allocate_seat'
    ),

    path(
        'manage-bookings/<int:booking_id>/passenger/<int:passenger_id>/manual-allocate/',
        views.manual_allocate_seat,
        name='manual_allocate_seat'
    ),

    # Ticket generation
    path(
        'manage-bookings/<int:booking_id>/passenger/<int:passenger_id>/generate-ticket/',
        views.generate_ticket,
        name='generate_ticket'
    ),


]
