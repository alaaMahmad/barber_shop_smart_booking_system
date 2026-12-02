# Classic Cuts Barber Shop | نظام حجز وإدارة صالون الحلاقة الذكي

**A full-stack, AI-powered appointment booking and barber shop management platform.**

Classic Cuts is a Django web application designed for **Classic Cuts Barber Shop** (located in Palestine, Qalqilya, Saniriya, Downtown). Customers can browse grooming services, check real-time barber availability, and book appointments for today or tomorrow, while barbers manage their daily schedules and custom breaks. Administrators manage services, barbers, and monitor estimated revenue analytics.

The booking workflow uses **cash payment at the shop**. An integrated floating **AI Chatbot Assistant** powered by Google Gemini answers customer inquiries using live database records and open slots.

## 🌐 Live Demo

[**Visit Classic Cuts Barber Shop**](http://18.195.241.176)

## 📸 Project Visuals & Screenshots

### 1. Customer Dashboard & Smart Slot Booking

![Customer Dashboard](barber_app/static/images/customer_booking.png)
_Real-time 30-minute slot selection restricted to Today and Tomorrow, automatically filtering out booked slots and barber breaks._

### 2. AI Chatbot Assistant (Google Gemini)

![AI Chatbot Assistant](barber_app/static/images/ai_chatbot.png)
_Floating AI assistant answering customer inquiries using live service prices, working hours, and real-time barber availability._

### 3. Barber Portal & Break Management

![Barber Portal](barber_app/static/images/barber_dashboard.png)
_Dedicated barber view to approve or cancel appointments and schedule custom time-offs (`BarberException`)._

### 4. Admin Dashboard & Revenue Analytics

![Admin Dashboard](barber_app/static/images/admin_dashboard.png)
_Management dashboard displaying total bookings, active barbers, estimated revenue, and full CRUD controls for services and staff._

## Features

### Authentication and user roles

- Register a customer account, sign in with email and password, and sign out using session-based authentication.
- Hash and verify passwords using `bcrypt` (`bcrypt.hashpw` / `bcrypt.checkpw`).
- Validate registration inputs via `UserManager.register_validator` with regex email format checks, duplicate email prevention, and minimum password length (8 characters).
- Route users automatically upon login to their role-specific dashboard (`customer`, `barber`, or `admin`).

### Smart slot blocking and reservations

- Generate available 30-minute booking slots dynamically during working hours (**12:00 PM to 12:00 AM / Midnight**).
- Restrict customer bookings strictly to **Today and Tomorrow** (`min_date` to `max_date`).
- Automatically exclude past hours when booking for the current day.
- Prevent double-booking and automatically block overlapping slots for multi-slot services based on `duration_minutes` (checking both `Pending` and `Confirmed` appointments as well as barber breaks).
- Track personal appointment statuses (`Pending`, `Confirmed`, `Cancelled`) on the My Appointments page.

Appointment progression:

```text
Pending -> Confirmed
   |
   +-----> Cancelled
```

### Barber portal and exception management

- View assigned customer appointments ordered chronologically by date and start time.
- Confirm (`Confirmed`) or cancel (`Cancelled`) incoming appointment requests.
- Schedule custom time-offs and breaks (`BarberException`) with date, start time, end time, and reason.
- Dynamically fetch valid start and end break slots via AJAX (`/ajax/barber/exception-slots/`) excluding past hours on the current day.
- Cancel/delete scheduled breaks to immediately reopen those time slots for customer booking.

### Administration dashboard

- View real-time business metrics: total bookings count, active barbers count, and estimated revenue calculated from confirmed appointments.
- Perform full CRUD operations on grooming **Services** (name, price, duration in minutes, description).
- Perform full CRUD operations on **Barbers** (creating linked `User` and `Barber` profiles with specialty and bio).

### AI Chatbot Assistant

- **Google Gemini (`google-genai`):** Integrated floating chatbot widget (`/ajax/chatbot/query/`) configured with shop location, working hours, live database services, and real-time open slots for today and tomorrow (excluding existing appointments and breaks).
- **Smart Database Fallback:** Automatically falls back to rule-based responses querying live database services and open slots if `GEMINI_API_KEY` is unset or unreachable.
- **Frontend CDNs:** Bootstrap 5, Bootstrap Icons, and custom CSS/JS.

## User roles

| Role              | Main workflow                                                                                                    |
| :---------------- | :--------------------------------------------------------------------------------------------------------------- |
| **Visitor**       | Access the login and registration pages; interact with the AI chatbot widget if exposed on public views.         |
| **Customer**      | Browse services and barbers, check available time slots for today/tomorrow, book appointments, and track status. |
| **Barber**        | View assigned schedule, confirm or cancel appointments, and add or remove custom time-off exceptions/breaks.     |
| **Administrator** | View shop KPIs and estimated revenue, and manage (add, edit, delete) barbers and grooming services.              |

Custom role-based access control relies on `request.session['role']` (`customer`, `barber`, `admin`) rather than Django's built-in `auth.User` permission flags.

## Technology stack

| Layer          | Implementation                                                              |
| :------------- | :-------------------------------------------------------------------------- |
| **Backend**    | Python 3, Django (4.2+ / 5.2), Django ORM, Sessions, Messages, JsonResponse |
| **Database**   | MySQL (`mysqlclient`), configured in `settings.py` (`barber_db`)            |
| **Security**   | `bcrypt` password hashing, custom `UserManager` regex & field validators    |
| **Frontend**   | Django templates, HTML5, CSS3, Bootstrap 5, JavaScript (ES6), AJAX / Fetch  |
| **AI**         | Google Gemini API through `google-genai` (`gemini-3.8-flash`)               |
| **Deployment** | Gunicorn WSGI server (`gunicorn`)                                           |

Install dependencies from `requirements.txt`, which specifies `django`, `mysqlclient`, `bcrypt`, `google-generativeai`, `python-dotenv`, and `gunicorn`. Note that `views.py` imports `from google import genai` (`google-genai` SDK), so ensure `google-genai` is installed in your active environment.

## Project structure

```text
barber_project/
|-- manage.py
|-- requirements.txt
|-- deploy_link.txt               # Production deployment URL reference
|-- .gitignore
|-- docs/
|   `-- images/                   # Screenshots and visual assets for README
|-- barber_project/               # Project settings, root URLs, WSGI and ASGI
|   |-- settings.py
|   |-- urls.py
|   |-- wsgi.py
|   `-- asgi.py
`-- barber_app/                   # Core application: models, views, URLs, templates, static
    |-- models.py                 # User, Barber, Service, Appointment, BarberException & slot helpers
    |-- views.py                  # Auth, dashboards, CRUD, AJAX slots & Gemini chatbot
    |-- urls.py                   # Application routes and AJAX endpoints
    |-- admin.py
    |-- migrations/
    |-- static/
    |   |-- css/style.css
    |   `-- js/script.js
    `-- templates/
        |-- login.html
        |-- register.html
        |-- dashboard_customer.html
        |-- customer_appointments.html
        |-- dashboard_barber.html
        |-- dashboard_admin.html
        `-- includes/
            |-- navbar.html
            |-- footer.html
            `-- ai_chatbot_widget.html
```

## Local setup

Run commands from the directory containing `manage.py`. Create a dedicated virtual environment rather than reusing any existing environment folder.

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install google-genai
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install google-genai
```

### 2. Configure MySQL database and environment variables

Ensure a MySQL server is running locally on `localhost:3306` and create the database:

```sql
CREATE DATABASE barber_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Update the `DATABASES`, `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` settings in `barber_project/settings.py` (or load them via environment variables) to match your local MySQL credentials before running migrations. Never commit production database passwords or secret keys to version control.

### 3. Apply database migrations

```bash
python manage.py migrate
```

This creates the `barber_app` tables (`User`, `Barber`, `Service`, `Appointment`, `BarberException`) along with Django's session and admin tables.

### 4. Create initial admin and barber accounts

Because the application uses a custom `barber_app.models.User` model with `bcrypt` hashing (separate from `django.contrib.auth`), create your initial admin user via the registration page (`/register/`) by passing `role='admin'`, or insert an admin record via Django shell:

```bash
python manage.py shell
```

```python
import bcrypt
from barber_app.models import User

pw = bcrypt.hashpw("Admin1234!".encode(), bcrypt.gensalt()).decode()
User.objects.create(first_name="Admin", last_name="User", email="admin@classiccuts.com", password=pw, role="admin")
```

Once logged in as an admin, you can add barbers and grooming services directly from `/dashboard/admin/`.

### 5. Start the application

```bash
python manage.py runserver
```

Open the application at [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Optional configuration

### Gemini AI Chatbot

Set the `GEMINI_API_KEY` environment variable before starting the server to enable AI-generated responses in the chatbot widget:

Windows PowerShell:

```powershell
$env:GEMINI_API_KEY="your-gemini-api-key"
```

macOS / Linux:

```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

If `GEMINI_API_KEY` is not provided or an API error occurs, `/ajax/chatbot/query/` seamlessly falls back to keyword-based answers powered by live database queries.

## Main pages and endpoints

| URL                                          | Purpose                                             |
| :------------------------------------------- | :-------------------------------------------------- |
| `/`                                          | Landing page (redirects to role dashboard or login) |
| `/register/`                                 | Customer account registration                       |
| `/login/`                                    | User authentication                                 |
| `/logout/`                                   | Clear session and sign out                          |
| `/dashboard/customer/`                       | Customer dashboard & slot search                    |
| `/book/appointment/`                         | Check open slots (`GET`) & submit booking (`POST`)  |
| `/customer/appointments/`                    | Customer personal appointment history & status      |
| `/barber/dashboard/`                         | Barber portal (appointments & time-off breaks)      |
| `/dashboard/barber/appointment/<id>/update/` | Confirm or cancel an appointment (`POST`)           |
| `/dashboard/barber/exception/add/`           | Add barber break / time off (`POST`)                |
| `/barber/exception/delete/<id>/`             | Delete scheduled break / time off                   |
| `/dashboard/admin/`                          | Admin dashboard, KPIs & management tables           |
| `/dashboard/admin/service/add/`              | Add a new grooming service                          |
| `/dashboard/admin/service/<id>/edit/`        | Edit an existing service                            |
| `/dashboard/admin/service/<id>/delete/`      | Delete a service                                    |
| `/dashboard/admin/barber/add/`               | Add a new barber account and profile                |
| `/dashboard/admin/barber/<id>/edit/`         | Edit barber details                                 |
| `/dashboard/admin/barber/<id>/delete/`       | Delete barber account and profile                   |
| `/ajax/barber/exception-slots/`              | AJAX endpoint returning valid break time slots      |
| `/ajax/chatbot/query/`                       | AJAX endpoint for the Gemini / fallback chatbot     |

## Suggested demonstration flow

1. Create an `admin` account via Django shell and sign in at `/`.
2. In `/dashboard/admin/`, add two grooming services (e.g., _Haircut_ - 30 mins, _Haircut & Beard_ - 60 mins) and create a barber account.
3. Register a customer account at `/register/` and log in to `/dashboard/customer/`.
4. Select a barber, service, and date (Today or Tomorrow) to view available 30-minute slots and book an appointment.
5. Sign in as the barber at `/barber/dashboard/` to confirm the appointment and add a break (`BarberException`).
6. Return to the customer account to verify that the confirmed appointment and the barber's break time are blocked from available slots, and test the AI chatbot widget for live availability.

## Verification and troubleshooting

Run Django's system check and inspect migrations:

```bash
python manage.py check
python manage.py showmigrations
```

| Symptom                                        | What to check                                                                                                                                   |
| :--------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------- |
| `No module named 'google'`                     | Install `google-genai` (`pip install google-genai`) in your active virtual environment, as `views.py` imports `from google import genai`.       |
| `OperationalError: (1045, "Access denied...")` | Verify MySQL service is running and update `DATABASES` credentials in `barber_project/settings.py`.                                             |
| `No time slots available` on Today's date      | Slots are generated between `12:00 PM` and `11:30 PM`, and past hours for the current day are automatically excluded. Check tomorrow's date.    |
| Chatbot returns static fallback responses      | Ensure `GEMINI_API_KEY` is exported in the terminal environment running `manage.py runserver` and that the configured Gemini model ID is valid. |
| `DisallowedHost` in production                 | Add your server IP or domain name to `ALLOWED_HOSTS` in `barber_project/settings.py`.                                                           |

## Scope and remaining work

- Credentials (`SECRET_KEY` and MySQL `PASSWORD`) are currently hardcoded in `barber_project/settings.py` and `DEBUG` is set to `True`; move secrets to `.env` via `python-dotenv` before public deployment.
- Public `/register/` accepts a `role` field from `POST` data if submitted manually; restrict role assignment to `customer` on public registration endpoints.
- `barber_app/admin.py` and `barber_app/tests.py` are currently placeholders; registering models in Django Admin and adding automated unit tests for slot-blocking edge cases are recommended next steps.
- Payment processing is cash-only at the shop; online payment gateways and SMS/email reminders are outside the current scope.
