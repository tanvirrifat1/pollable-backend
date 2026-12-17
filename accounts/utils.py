import os
import random
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from dotenv import load_dotenv

from accounts.models import OTP
load_dotenv()

account_sid = os.getenv('TWILIO_ACCOUNT_SID', '')
auth_token = os.getenv('TWILIO_AUTH_TOKEN', '')
TWILIO_VERIFY_SERVICE_SID = os.getenv('TWILIO_VERIFY_SERVICE_SID', '')

client = Client(account_sid, auth_token)


class OTPSendError(Exception):
    """Raised when the OTP SMS could not be sent (e.g. invalid number)."""


def send_otp_phone(phone_number):
    """Send OTP to a phone number. Raises OTPSendError on failure."""
    try:
        verification = client.verify.services(
            TWILIO_VERIFY_SERVICE_SID
        ).verifications.create(
            to=phone_number,
            channel="sms"
        )
    except TwilioRestException as e:
        print("OTP send failed:", e)
        raise OTPSendError(
            'Could not send OTP to this phone number. Please check the number and try again.'
        ) from e
    print("OTP sent, Verification SID:", verification.sid)
    return verification.sid


def verify_otp(phone_number, otp_string):
    """Validate OTP and consume it if still valid."""
    try:
        verification_check = client.verify.services(
            TWILIO_VERIFY_SERVICE_SID
        ).verification_checks.create(
            to=phone_number,
            code=otp_string
        )
    except TwilioRestException as e:
        # e.g. 404 when there is no pending verification (expired / already used)
        print("OTP verify failed:", e)
        return False
    print("Verification status:", verification_check.status)
    return verification_check.status == "approved"


def create_reset_secret(user):
    secret = random.randint(100000, 999999)
    OTP.objects.create(user=user, otp_code=secret)
    return secret

def verify_reset_secret(user, secret):
    otp_record = OTP.objects.filter(user=user, otp_code=secret).first()
    if otp_record and otp_record.is_valid():
        otp_record.delete()  # Consume the OTP
        return True
    return False


def number_clen(number):
    """Clean and standardize phone number to E.164 format."""
    if " " in number:
        number = number.replace(" ", "")