# GoRail – Online Train Ticket Booking System

A full-stack web application developed using Django that allows users to search for trains, book tickets, manage passengers and view booking details.

## Features

### User Features
- User registration, login and logout
- Search and filter available trains
- Book train tickets for multiple passengers
- Upload passenger ID proof
- Select preferred seat class
- View booking status and ticket details
- Download tickets as PDF
- Cancel bookings
- Manage user profile

### Admin Features
- Admin dashboard
- Add, update and delete train details
- Manage passenger bookings
- Confirm or cancel bookings
- Allocate seats
- Generate tickets

## Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Django
- **Database:** SQLite
- **Additional:** Fetch API, ReportLab, Git and GitHub

## Project Structure

```text
GoRail-Train-Booking-System/
│
├── app3/
│   ├── migrations/
│   ├── templates/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   └── urls.py
│
├── djangolab/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── media/
├── manage.py
├── requirements.txt
└── README.md
```

## Installation and Setup

1. Clone the repository:

```bash
git clone https://github.com/Liba2005/GoRail-Train-Booking-System.git
```

2. Navigate to the project folder:

```bash
cd GoRail-Train-Booking-System
```

3. Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

4. Install the required packages:

```bash
pip install -r requirements.txt
```

5. Create a `.env` file in the main project folder:

```env
DJANGO_SECRET_KEY=your-secret-key
DEBUG=True
```

Generate a new secret key for your own environment. Do not share it publicly.

6. Apply database migrations:

```bash
python manage.py migrate
```

7. Create an administrator account:

```bash
python manage.py createsuperuser
```

8. Run the development server:

```bash
python manage.py runserver
```

9. Open the application:

http://127.0.0.1:8000/

## Database

The application uses SQLite. The database is created locally when migrations are applied.

## Developer

Developed as an academic Full Stack Web Technology and DBMS project.

**GitHub Repository:**  
https://github.com/Liba2005/GoRail-Train-Booking-System
