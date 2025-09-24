import os
import socket
from dotenv import load_dotenv
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import sessionmaker

# ------------------ AUTO LOAD ENV ------------------
local_ip = socket.gethostbyname(socket.gethostname())
# print(local_ip)
# if local_ip.startswith("127.") or local_ip.startswith("192.168."):
load_dotenv(".env")
# else:
#     load_dotenv(".env")


# ------------------ DATABASE SETUP ------------------
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("❌ DATABASE_URL not set! Check your .env file.")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

# ------------------ REFLECT TABLES ------------------
metadata = MetaData()
metadata.reflect(bind=engine)
USER = metadata.tables.get("users")

if USER is None:
    raise Exception("Table 'users' not found in the database")
