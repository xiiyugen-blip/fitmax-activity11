import firebase_admin
from firebase_admin import credentials, firestore

cred = credentials.Certificate("fittrack-7c1f6-firebase-adminsdk-fbsvc-f67e75567c.json")

if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)

db = firestore.client()