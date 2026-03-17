import os

from dotenv import load_dotenv
from pymongo import MongoClient


def get_mongo_collection(collection_name: str):
    """
    Returns a MongoDB collection using MongoDB Atlas URI.
    Expected env vars:
      - MONGO_URI (required)
      - MONGO_DB  (optional, default: 'module33')
    """
    load_dotenv()
    uri = os.getenv("MONGO_URI")
    if not uri:
        raise ValueError("MONGO_URI is not set. Add it to your .env (MongoDB Atlas connection string).")

    db_name = os.getenv("MONGO_DB", "module33")
    client = MongoClient(uri, serverSelectionTimeoutMS=4000)
    db = client[db_name]
    return db[collection_name]

