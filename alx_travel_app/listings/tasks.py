from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

@shared_task
def send_booking_confirmation_email(user_email, listing_title, booking_date, nights, total_price):
    subject = "Booking Confirmation - ALX Travel App"
    message = (
        f"Dear User,\n\n"
        f"Your booking for {listing_title} has been confirmed.\n"
        f"Check-in Date: {booking_date}\n"
        f"Nights: {nights}\n"
        f"Total Price: ${total_price}\n\n"
        f"Thank you for booking with us!\n\n"
        f"- ALX Travel App Team"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user_email])
    return f"Booking confirmation email sent to {user_email}"

@shared_task(bind=True, max_retries=3)
def send_payment_confirmation(self, payment_id):
    """
    Send payment confirmation email asynchronously
    """
    try:
        from .models import Payment
        
        payment = Payment.objects.get(payment_id=payment_id)
        booking = payment.booking
        user = payment.user

        subject = f"Payment Confirmation for Booking #{booking.booking_id}"
        
        context = {
            'booking': booking,
            'payment': payment,
            'user': user,
            'listing': booking.listing,
            'support_email': settings.SUPPORT_EMAIL
        }

        # Render HTML email template
        html_message = render_to_string(
            'listings/payment_confirmation.html',
            context
        )
        
        # Plain text version
        text_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False
        )

        logger.info(f"Payment confirmation sent for payment {payment_id}")

    except Payment.DoesNotExist as e:
        logger.error(f"Payment {payment_id} not found: {str(e)}")
        raise self.retry(exc=e, countdown=60 * 5)  # Retry after 5 minutes

    except Exception as e:
        logger.error(f"Failed to send payment confirmation for {payment_id}: {str(e)}")
        raise self.retry(exc=e, countdown=60 * 5)  # Retry after 5 minutes


@shared_task
def update_payment_status(payment_ref, status):
    """
    Update payment status asynchronously (useful for polling payments)
    """
    try:
        from .models import Payment
        
        payment = Payment.objects.get(payment_reference=payment_ref)
        payment.status = status
        payment.save()
        
        if status == 'completed':
            send_payment_confirmation.delay(str(payment.payment_id))
            
        logger.info(f"Updated payment {payment_ref} to status {status}")

    except Exception as e:
        logger.error(f"Failed to update payment {payment_ref}: {str(e)}")
        raise


@shared_task
def send_admin_payment_notification(payment_id):
    """
    Send internal notification about successful payments
    """
    try:
        from .models import Payment
        
        payment = Payment.objects.get(payment_id=payment_id)
        
        subject = f"New Payment Received: {payment.payment_reference}"
        message = (
            f"New payment of {payment.amount} {payment.currency} received.\n"
            f"Booking: {payment.booking.listing.name}\n"
            f"User: {payment.user.email}\n"
            f"Reference: {payment.payment_reference}"
        )
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.ADMIN_EMAIL],
            fail_silently=False
        )

    except Exception as e:
        logger.error(f"Failed to send admin notification for payment {payment_id}: {str(e)}")
        raise

