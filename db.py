import certifi
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

#slqalchemy- python library used to connect to the database without using raw SQL queries
#ceate_engine- function used to create a connection to the database
#sqlalchemy-orm- Object Relational Mapper- allows us to interact with the database using Python objects instead of SQL queries
#declarative_base- base class to inherit table properties 
#sessionmaker- function used to create a session to interact with the database

#why sqlalchemy is used- we can use sqlalchemy to connect to the database and perform CRUD operations without writing raw SQL queries. It provides an abstraction layer that allows us to work with Python objects instead of SQL queries.

DATABASE_URL = "mysql+pymysql://2GNeG6kXs5sJ8Ud.root:1MtbJuqySp2A7Vbh@gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/test"
engine = create_engine(   #connection setup with databse
    DATABASE_URL, #shows which database we are connecting to
    pool_pre_ping=True,  #check if the connection is alive before using it
    connect_args={   #extra arguments to pass to the database connection
        "ssl": {  #secure socket layer- encrypts the data sent between the client and the server
            "ca": certifi.where()
        }
    }
)   #simple summary- creating safe connection and making sure it is alive before using it.

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()  #creating a base class for the models


def init_db():
    """Import ORM models and create any missing tables in the database."""
    import models  # noqa: F401
    Base.metadata.create_all(bind=engine)