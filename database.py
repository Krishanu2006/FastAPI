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
USER = metadata.tables.get("users")

if USER is None:
    raise Exception("Table 'users' not found in the database")
Base = declarative_base()

# print(USER.columns.keys())
=======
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
USER = metadata.tables.get("users")

if USER is None:
    raise Exception("Table 'users' not found in the database")
Base = declarative_base()

# print(USER.columns.keys())
>>>>>>> 114b374ab6ffd19a1736774eaa4a610b4625ceb2
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)