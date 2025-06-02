from sqlalchemy import  MetaData, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Replace with your actual database name
DATABASE_URL = "mysql+pymysql://root:@localhost/finance"

# SQLAlchemy setup
engine = create_engine(DATABASE_URL)
metadata = MetaData()
metadata.reflect(bind=engine)   # Automatically read existing tables

# Access existing table (e.g., 'users')
users_table = metadata.tables.get("users")

if users_table is None:
    raise Exception("Table 'users' not found in the database")
