from typing import Optional, Annotated
from pydantic import BaseModel

from fastapi import FastAPI, Path, Depends
from fastapi.responses import JSONResponse

from sqlmodel import Field, Session, SQLModel, create_engine, select

app = FastAPI(
    title="Simple CRUD API w/ SQL",
    description="A simple CRUD API w/ SQL database for managing tasks."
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
            Task(
                title="Eat breakfast", 
                done=False
            ),
            Task(
                title="Feed dawgs", 
                done=False
            ),
            Task(
                title="Game all day", 
                done=False
            )
        ]
        session.add_all(tasks)
        session.commit()

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]

app = FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")])

@app.get(
    "/",
    summary="Root endpoint",
    description="Returns the name of the API along with available endpoints."
)
async def root():
    return { "name": "Task API", "version": "2.0", "endpoints": ["/health", "/tasks"] }

@app.get("/health")
async def health_check():
    return { "status": "ok" }

class CreateTask(BaseModel):
    title: Optional[str] = None

'''
Stage 1: Read from the database and implement the GET endpoints for reading tasks and a separate endpoint for reading a single task.
'''

@app.get(
    "/tasks",
    summary="Retrieve the list of tasks",
    description="Retrieve the list of tasks. Returns an empty list if no tasks are found."
)
async def get_task(
    session: SessionDep,
) -> list[Task]:
    tasks = session.exec(select(Task)).all()

    return tasks

@app.get(
    "/tasks/{id}",
    summary="Retrieve a specific task",
    description="Retrieve a specific task by its ID."
)
async def get_task(
    id: int,
    session: SessionDep
) -> Task:
    task = session.exec(select(Task).where(Task.id == id)).first()

    if not task:
        return JSONResponse(
            status_code=404, 
            content={"error": f"Task {id} not found"}
        )

    return task

'''
Stage 3: Implement the POST endpoint for creating a new task.
'''

@app.post(
    "/tasks",
    status_code=201,
    summary="Create a new task",
    description="Create a new task with the provided details."
)
async def create_task(
    *, 
    newTask: CreateTask,
    session: SessionDep
) -> Task:
    title = newTask.title.strip() if newTask.title else None

    if not newTask.title:
        return JSONResponse(
            status_code=400, 
            content={"error": "Title is required and cannot be empty"}
        )

    new_Task = Task(
        title=title,
        done=False
    )
    session.add(new_Task)
    session.commit()
    session.refresh(new_Task)

    return new_Task