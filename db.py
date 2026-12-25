from sqlalchemy import create_engine
from models import Base

engine = create_engine(
    "sqlite:////data/project.db",
    connect_args={"check_same_thread": False},
    echo=False
)


def create_db():
    Base.metadata.create_all(bind=engine)
    print("База данных и таблицы созданы.")
