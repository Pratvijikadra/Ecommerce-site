from ecomm import settings
from django.core.mail import send_mail

def send_account_activation_email(email, email_token):
    subject = 'Your account needs to be verified'
    email_from = settings.EMAIL_HOST_USER
    message = f"Please click the link to verify your account: http://localhost:8000/accounts/activate/{email_token}/"

    send_mail(subject, message, email_from, [email])