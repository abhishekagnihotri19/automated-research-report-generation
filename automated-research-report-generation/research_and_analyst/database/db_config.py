from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.orm import declarative_base, sessionmaker
from passlib.context import CryptContext

#password hashing context (bcrypt)
# Password hashing configuration

pwd_context= CryptContext(schemes= ["bcrypt"], deprecated= "auto")

# SQLite database URL

DATABASE_URL = "sqlite:///./users.db"

# Database engine
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Database session factory

SessionLocal= sessionmaker(bind= engine, autoflush=False, autocommit= False)

# Base class for models\
Base = declarative_base()

class User(Base):
    __tablename__= "users"

    id = Column(Integer, primary_key= True, index= True)
    username= Column(String, unique=True, index=True, nullable= False)
    hashed_password= Column(String, nullable= False)

# Create DB tables

Base.metadata.create_all(bind=engine)

def hash_password(plain_password: str) -> str:
    safe_pwd = plain_password[:72]
    hashed_pwd = pwd_context.hash(safe_pwd)
    return hashed_pwd


def verify_password(
    plain_password: str,
    hashed_pwd: str) -> bool:
    safe_pwd = plain_password[:72]
    return pwd_context.verify(
        safe_pwd, hashed_pwd )