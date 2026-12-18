from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

#slqalchemy- python library used to connect to the database without using raw SQL queries
#ceate_engine- function used to create a connection to the database
#sqlalchemy-orm- Object Relational Mapper- allows us to interact with the database using Python objects instead of SQL queries
#declarative_base- base class to inherit table properties 
#sessionmaker- function used to create a session to interact with the database

#why sqlalchemy is used- we can use sqlalchemy to connect to the database and perform CRUD operations without writing raw SQL queries. It provides an abstraction layer that allows us to work with Python objects instead of SQL queries.

DATABASE_URL = "sqlite:///resume_analyzer.db"  #database url for sqlite database