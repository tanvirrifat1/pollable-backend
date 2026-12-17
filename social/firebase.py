import os
import json
import firebase_admin
from firebase_admin import messaging, credentials
from django.conf import settings
from .models import DeviceToken
import logging

logger = logging.getLogger(__name__)



import firebase_admin
from firebase_admin import credentials, messaging
from django.conf import settings
from .models import DeviceToken
import os
import logging

logger = logging.getLogger(__name__)

def initialize_firebase():
    """
    Initialize Firebase Admin SDK using .env path or environment variables.
    """
    if firebase_admin._apps:
        return True
    try:
        # Try .env path first
        firebase_credentials_path = os.getenv('FIREBASE_CREDENTIALS_PATH')
        if firebase_credentials_path and os.path.exists(firebase_credentials_path):
            cred = credentials.Certificate(firebase_credentials_path)
            firebase_admin.initialize_app(cred)
            return True

        # Try environment variables (for advanced setups)
        private_key = os.getenv('FIREBASE_PRIVATE_KEY', '').replace('\\n', '\n')
        project_id = os.getenv('FIREBASE_PROJECT_ID')
        client_email = os.getenv('FIREBASE_CLIENT_EMAIL')
        if all([private_key, project_id, client_email]):
            firebase_creds = {
                "type": "service_account",
                "project_id": project_id,
                "private_key": private_key,
                "client_email": client_email,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token"
            }
            cred = credentials.Certificate(firebase_creds)
            firebase_admin.initialize_app(cred)
            return True
        print("Firebase credentials not found. Set FIREBASE_CREDENTIALS_PATH or env variables.")
        logger.error("Firebase credentials not found. Set FIREBASE_CREDENTIALS_PATH or env variables.")
        return False
    except Exception as e:
        logger.error(f"Firebase initialization error: {str(e)}")
        return False


def send_push_notification(user, title, body, data=None, sound="default"):
    """
    Send push notification to all active device tokens for a user.
    """
    try:
        if not initialize_firebase():
            return {"success": False, "message": "Firebase not initialized", "sent_count": 0}

        device_tokens = DeviceToken.objects.filter(user=user, is_active=True).values_list('token', 'device_type')
        try:
            notification_setting = user.settings.notification_on
        except AttributeError:
            notification_setting = True
        if not device_tokens and not notification_setting:
            return {"success": False, "message": f"Notification disabled or no active device tokens found", "sent_count": 0}

        notification_payload = {"title": title, "body": body}
        data_payload = data or {}
        data_payload['notification_type'] = 'notification'

        sent_count = 0
        failed_tokens = []
        for token, device_type in device_tokens:
            try:
                message_obj = messaging.Message(
                    notification=messaging.Notification(
                        title=notification_payload['title'],
                        body=notification_payload['body']
                    ),
                    data=data_payload,
                    token=token
                )
                response = messaging.send(message_obj)
                sent_count += 1
                logger.info(f"Push notification sent to {device_type}: {response}")
                print(f"Push notification sent to {device_type}: {response}")
            except messaging.UnregisteredError:
                failed_tokens.append(token)
                DeviceToken.objects.filter(token=token).update(is_active=False)
                logger.warning(f"Invalid device token deactivated: {token}")
            except Exception as e:
                logger.error(f"Failed to send push to token {token}: {str(e)}")
        print(f"Push notification sent to {sent_count} device(s), {len(failed_tokens)} failed.")
        return {
            "success": sent_count > 0,
            "message": f"Sent to {sent_count} device(s)",
            "sent_count": sent_count,
            "failed_tokens": len(failed_tokens)
        }
    except Exception as e:
        logger.error(f"Error sending push notification: {str(e)}")
        return {"success": False, "message": str(e), "sent_count": 0}


def send_bulk_push_notification(users, title, body, data=None):
    """
    Send push notification to multiple users.
    """
    results = {"total_sent": 0, "total_failed": 0, "user_results": []}
    for user in users:
        result = send_push_notification(user, title, body, data)
        results["total_sent"] += result.get("sent_count", 0)
        results["total_failed"] += result.get("failed_tokens", 0)
        results["user_results"].append({"user_id": user.id, "result": result})
    return results
