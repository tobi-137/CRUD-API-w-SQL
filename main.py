from typing import Optional, Annotated
from pydantic import BaseModel

from fastapi import FastAPI, Path, Depends
from fastapi.responses import JSONResponse

from sqlmodel import Field, Session, SQLModel, create_engine, select

app = FastAPI(
    title="Simple CRUD API w/ SQL",
    description="A simple CRUD API for managing tasks."
)
'''
Stage 0: Define the Task model and the SQLite database connection.
'''

class Task(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    done: bool | None = Field(default=False)

sqlite_file_name = "tasks.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        existing_tasks = session.exec(select(Task)).first()

        if existing_tasks:
            return

        tasks = [
            Task(title="Eat breakfast", done=False),
            Task(title="Feed dawgs", done=False),
            Task(title="Game all day", done=False)
        ]
        session.add_all(tasks)
        session.commit()

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]

app = FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")])

