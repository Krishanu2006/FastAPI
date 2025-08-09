from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
db = client["Nifty"]

collection = db["NIFTY"]
# Test deploy 2025-08-10

