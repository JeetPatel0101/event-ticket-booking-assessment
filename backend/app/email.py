"""Small notification adapter. SMTP is used when configured; otherwise local output is used."""
import os
import smtplib
from email.message import EmailMessage


class EmailNotifier:
    def __init__(self):
        self.host = os.environ.get("SMTP_HOST")
        self.port = int(os.environ.get("SMTP_PORT", "587"))
        self.user = os.environ.get("SMTP_USER")
        self.password = os.environ.get("SMTP_PASSWORD")
        self.from_address = os.environ.get("SMTP_FROM", "no-reply@bookmyseat.local")

    def send(self, to: str, subject: str, body: str) -> None:
        if not self.host:
            print(f"[EMAIL] To={to} Subject={subject}\n{body}")
            return
        message = EmailMessage()
        message["To"], message["From"], message["Subject"] = to, self.from_address, subject
        message.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=10) as smtp:
            smtp.starttls()
            if self.user:
                smtp.login(self.user, self.password or "")
            smtp.send_message(message)

    def booking_confirmation(self, email: str, booking: dict) -> None:
        self.send(
            email,
            f"Booking confirmed - {booking['event']['name']}",
            f"Your booking #{booking['id']} is confirmed for {booking['tickets']} ticket(s).\n"
            f"Ticket code: {booking['ticketCode']}\n"
            f"Total: {booking['totalPrice']:.2f}",
        )

    def cancellation_confirmation(self, email: str, booking: dict) -> None:
        self.send(
            email,
            f"Booking cancelled - {booking['event']['name']}",
            f"Booking #{booking['id']} was cancelled. Your seats have been released.",
        )

    def password_reset(self, email: str, reset_link: str) -> None:
        self.send(
            email,
            "Reset your BookMySeat password",
            f"Use this link to reset your password (expires in 30 minutes):\n{reset_link}",
        )
