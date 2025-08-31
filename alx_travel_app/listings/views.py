import hmac
import hashlib
import logging
import requests
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Listing, Booking, Review, Payment
from .serializers import (
    ListingSerializer,
    BookingSerializer,
    ReviewSerializer,
    PaymentSerializer,
    PaymentWebhookSerializer,
)
from .tasks import send_booking_confirmation_email, send_payment_confirmation, send_admin_payment_notification

# Create your views here.
logger = logging.getLogger(__name__)


class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer

    @action(detail=True, methods=["post"])
    def initiate_payment(self, request, pk=None):
        """
        Initiates a payment request for a booking using Chapa API.
        """
        booking = get_object_or_404(Booking, pk=pk)

        # If a payment already exists, return it instead of duplicating
        if hasattr(booking, "payment"):
            payment = booking.payment
            if payment.status == "completed":
                return Response(
                    {"error": "This booking is already paid"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.total_price,
                currency="USD",
                status="pending",
            )

        payload = {
            "amount": str(payment.amount),
            "currency": payment.currency,
            "email": booking.user.email,
            "tx_ref": str(payment.payment_id),
            "callback_url": settings.CHAPA_CALLBACK_URL,
        }

        headers = {
            "Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(
                f"{settings.CHAPA_BASE_URL}/transaction/initialize",
                json=payload,
                headers=headers,
                timeout=10,
            )
            response_data = response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Chapa init error: {e}")
            return Response(
                {"error": "Payment gateway unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if response.status_code == 200 and response_data.get("status") == "success":
            payment.chapa_transaction_id = response_data["data"]["tx_ref"]
            payment.save()
            return Response(response_data, status=status.HTTP_200_OK)

        logger.warning(f"Chapa init failed: {response_data}")
        return Response(
            {"error": "Payment initiation failed"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    @action(detail=True, methods=["post"])
    def payment_webhook(self, request, pk=None):
        """
        Handles webhook notifications from Chapa.
        Validates signature, updates booking & payment,
        triggers async tasks.
        """
        booking = get_object_or_404(Booking, pk=pk)

        serializer = PaymentWebhookSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Validate webhook signature
        signature = request.headers.get("Chapa-Signature")
        if not signature:
            return Response(
                {"error": "Missing signature"}, status=status.HTTP_400_BAD_REQUEST
            )

        body = request.body.decode("utf-8")
        computed_signature = hmac.new(
            settings.CHAPA_WEBHOOK_SECRET.encode(), body.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(computed_signature, signature):
            logger.warning("Invalid webhook signature")
            return Response(
                {"error": "Invalid signature"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            payment = booking.payment
        except Payment.DoesNotExist:
            return Response(
                {"error": "No payment found for this booking"},
                status=status.HTTP_404_NOT_FOUND,
            )

        logger.info(f"Webhook received for booking {booking.id}: {data}")

        if data["status"] == "success":
            payment.status = "completed"
            booking.status = "confirmed"
            booking.save()

            # Store webhook metadata
            payment.chapa_transaction_id = data.get(
                "transaction_id", payment.chapa_transaction_id
            )
            payment.amount = data.get("amount", payment.amount)
            payment.currency = data.get("currency", payment.currency)
            payment.save()

            # Async notifications
            send_payment_confirmation.delay(str(payment.payment_id))
            send_admin_payment_notification.delay(str(payment.payment_id))

        else:
            payment.status = "failed"
            booking.status = "cancelled"
            booking.save()
            payment.save()

        return Response({"message": "Webhook processed"}, status=status.HTTP_200_OK)

    def perform_create(self, serializer):
        booking = serializer.save()
        user_email = booking.user.email
        listing_title = booking.listing.title
        booking_date = booking.booking_date

        # Call Celery task asynchronously
        send_booking_confirmation_email.delay(user_email, listing_title, booking_date)

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

