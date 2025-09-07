#   ALX Travel App with Payment Integration

A Django-based backend for an Airbnb-style rental platform with Chapa payment integration. This project demonstrates:

- Modular architecture
- RESTful APIs with DRF
- Payment gateway integration
- Async task processing
- Comprehensive testing

## Project Structure

alx_travel_app/

├── alx_travel_app/

│ ├── init.py

│ ├── celery.py # Celery configuration

│ ├── settings.py # Updated with payment config

│ ├── urls.py # Updated routes

│ └── wsgi.py

├── listings/

│ ├── migrations/

│ ├── templates/ # Email templates

│ │ └── listings/

│ │ └── payment_confirmation.html

│ ├── init.py

│ ├── admin.py

│ ├── apps.py

│ ├── models.py # Updated with Payment model

│ ├── serializers.py # Payment serializers

│ ├── tasks.py # Celery tasks

│ ├── tests.py

│ ├── urls.py # Payment endpoints

│ └── views.py # Payment views

├── requirements.txt

├── .env # Payment credentials

└── manage.py

---

## Key Features

### Core Functionality
- **Custom User Model** with roles (guest/host/admin)
- **Property Listings** management
- **Booking System** with date validation
- **Review System** with rating constraints

### Payment Integration
- 💳 **Chapa Payment Gateway** integration
- 🔐 Secure webhook handling with HMAC verification
- 📧 Automated payment confirmation emails
- 🔄 Async payment status updates via Celery
- 📊 Payment tracking and audit logs

### Development Features
- 🧪 Comprehensive unit tests
- 📊 Admin dashboard for payment monitoring
- 🌐 CORS configured for frontend access
- 📝 API documentation with Swagger

---

## Requirements

- Python 3.10+
- Django 4.2+
- Redis (for Celery)
- PostgreSQL (production) / SQLite (development)

---

## 🛠️  Installation

1. **Clone the project:**

```bash
git clone https://github.com/ peterayad-eng/alx_travel_app_0x02.git
cd alx_travel_app
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r alx_travel_app/requirement.txt
```

3. Apply migrations:

```bash
python manage.py migrate
```

4. Create a superuser (for admin access):

```bash
python manage.py createsuperuser
```

5. Run the development server:

```bash
python manage.py runserver
```    

---

## API Endpoints

### Listings
- `GET /api/listings/` - List all available properties
- `POST /api/listings/` - Create new property listing
- `GET /api/listings/{id}/` - Get specific listing
- `PUT /api/listings/{id}/` - Update listing
- `DELETE /api/listings/{id}/` - Remove listing

### Bookings
- `GET /api/bookings/` - List your bookings
- `POST /api/bookings/` - Create new booking
- `POST /api/bookings/{id}/initiate-payment/` - Start payment

### Payments
- `GET /api/payments/` - List payments (admin)
- `POST /api/bookings/{id}/payment-webhook/` - Chapa webhook

---

## Setting Up Background Jobs for Email Notifications
- Configured Celery for async tasks
- Implemented booking confirmation emails
- Emails are sent via background workers using `send_booking_confirmation_email`
- Run with:
  - `rabbitmq-server` (or Docker RabbitMQ)
  - `celery -A alx_travel_app worker -l info`
  - `python manage.py runserver`

---

