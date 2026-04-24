from pymongo import MongoClient
from pymongo.server_api import ServerApi
import streamlit as st
import logging

logger = logging.getLogger(__name__)

# Try st.secrets first (Streamlit Cloud), then fall back to defaults (local dev)
_DEFAULT_URI = "mongodb+srv://vardhanbhushankirti_db_user:kirti2024@cluster1.feqjchi.mongodb.net/?appName=Cluster1"
_DEFAULT_DB  = "clinical_db"

def _get_uri():
    try:
        return st.secrets["MONGO_URI"]
    except (KeyError, FileNotFoundError):
        return _DEFAULT_URI

def _get_db_name():
    try:
        return st.secrets["DB_NAME"]
    except (KeyError, FileNotFoundError):
        return _DEFAULT_DB

@st.cache_resource
def get_db():
    """Connect to MongoDB Atlas. Uses Streamlit's cache so the connection
    is reused across reruns on the same page."""
    try:
        uri = _get_uri()
        db_name = _get_db_name()
        client = MongoClient(uri, server_api=ServerApi('1'),
                             serverSelectionTimeoutMS=10000)
        client.admin.command("ping")
        logger.info("[MongoDB] ✔ Connected to Atlas")
        return client[db_name]
    except Exception as e:
        logger.error(f"[MongoDB] ✘ {e}")
        return None
