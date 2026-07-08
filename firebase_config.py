import os
from pathlib import Path

import firebase_admin
from firebase_admin import credentials, firestore

BASE_DIR = Path(__file__).resolve().parent
SERVICE_ACCOUNT_PATH = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")
SERVICE_ACCOUNT_FILE = Path(SERVICE_ACCOUNT_PATH).expanduser() if SERVICE_ACCOUNT_PATH else BASE_DIR / "fittrack-7c1f6-firebase-adminsdk-fbsvc-f67e75567c.json"

if not SERVICE_ACCOUNT_FILE.exists():
    raise FileNotFoundError(f"Firebase service account file not found: {SERVICE_ACCOUNT_FILE}")

if not firebase_admin._apps:
    cred = credentials.Certificate(str(SERVICE_ACCOUNT_FILE))
    firebase_admin.initialize_app(cred)

db = firestore.client()