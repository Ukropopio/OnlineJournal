from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "sqlite:///./journal.db"

# Create synchronous database engine
engine = create_engine(DATABASE_URL,
                       echo=True,
                       connect_args= False,
                       )

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency to get a new database session
def get_db():
    with SessionLocal() as db:
        yield db