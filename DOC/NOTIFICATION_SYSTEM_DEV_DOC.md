# Notification System Developer Documentation

## Overview
This document explains how to set up and use the push notification system in the Votely Django backend. The system uses Firebase Cloud Messaging (FCM) via the Firebase Admin SDK to send notifications to client devices.

---

## 1. Architecture
- **Backend:** Django (Python)
- **Notification Service:** Firebase Cloud Messaging (FCM)
- **Integration:** Firebase Admin SDK for Python
- **Configuration:** Environment variables (.env) and a Firebase service account JSON file

---

## 2. Setup Instructions

### a. Firebase Project & Credentials
1. Go to the [Firebase Console](https://console.firebase.google.com/).
2. Create a new project or use an existing one.
3. Navigate to Project Settings > Service Accounts.
4. Click "Generate new private key" to download the service account JSON file.
5. Place the JSON file in your backend directory (e.g., `votely_backend/votely-e6b7c-firebase-adminsdk-xxxx.json`).

### b. .env Configuration
Edit your `.env` file to include only these lines for Firebase:

```
FIREBASE_ENABLED=True
FIREBASE_CREDENTIALS_PATH=/absolute/path/to/your/firebase-service-account.json
```

Replace `/absolute/path/to/your/firebase-service-account.json` with the actual path to your credentials file.

---

## 3. Code Components

### a. Initialization
The Firebase Admin SDK is initialized in `social/firebase.py` using the credentials file path from the `.env` file.

**Example:**
```python
import firebase_admin
from firebase_admin import credentials
import os

cred_path = os.getenv('FIREBASE_CREDENTIALS_PATH')
if cred_path and not firebase_admin._apps:
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred)
```

### b. Sending Notifications
To send a push notification, use the Firebase Admin SDK’s messaging API. Example function:

```python
from firebase_admin import messaging

def send_push_notification(token, title, body, data=None):
    message = messaging.Message(
        notification=messaging.Notification(
            title=title,
            body=body,
        ),
        token=token,
        data=data or {},
    )
    response = messaging.send(message)
    return response
```

---

## 4. Usage Example

```python
# Example usage in a Django view or task
from social.firebase import send_push_notification

def notify_user(user_fcm_token):
    send_push_notification(
        token=user_fcm_token,
        title="New Poll!",
        body="A new poll has been posted.",
        data={"poll_id": "123"}
    )
```

---

## 5. Troubleshooting
- **PEM/Initialization Error:** Ensure the credentials file is a valid, unedited JSON from Firebase Console.
- **No Notification Sent:** Check that `FIREBASE_ENABLED` is `True` and the credentials path is correct.
- **Token Invalid:** Make sure the device token is current and registered with FCM.

---

## 6. References
- [Firebase Admin SDK (Python)](https://firebase.google.com/docs/admin/setup)
- [FCM Messaging Docs](https://firebase.google.com/docs/cloud-messaging/send-message)

---

## 7. Reuse in Other Projects
- Copy the `social/firebase.py` logic and adjust the `.env` and credentials path as needed.
- Ensure the Firebase Admin SDK is installed: `pip install firebase-admin`
- Follow the setup steps above for any new project.

---

**Maintainer:** Update this doc if the notification logic or setup changes.
