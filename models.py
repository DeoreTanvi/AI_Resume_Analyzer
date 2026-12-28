from sqlalchemy import Column, Integer, String, Text, ForeignKey
from db import Base, engine


# Table 1: Stores registered user accounts
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(100), nullable=False)


# Table 2: Stores each resume analysis linked to a User via user_id
class Reports(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    resume_text = Column(Text)
    result = Column(Text)  # JSON-encoded AI analysis response


# Running this file directly creates any missing tables in TiDB
if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
