from pymongo import MongoClient
from dotenv import load_dotenv
import os

# Load environment variables from .env
load_dotenv()

# Get Mongo details from .env file
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "Nifty")

# Connect to MongoDB
client = MongoClient(MONGO_URL)
db = client[MONGO_DB]
collection = db["NIFTY"]  # your collection name remains same

print(f"✅ Connected to MongoDB database: {MONGO_DB}, collection: NIFTY")
