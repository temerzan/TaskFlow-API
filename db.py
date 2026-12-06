from sqlalchemy import create_engine
from models import Base

engine = create_engine("sqlite:///project.db", echo=False)


def create_db():
    Base.metadata.create_all(bind=engine)
    print("База данных и таблицы созданы.")
