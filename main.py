from typing import Optional, Annotated
from pydantic import BaseModel

from fastapi import FastAPI, Path, Depends
from fastapi.responses import JSONResponse

from sqlmodel import Field, Session, SQLModel, create_engine, select, col, text, delete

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

seed_tasks = [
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

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        existing_tasks = session.exec(select(Task)).first()

        if existing_tasks:
            return
        
        session.add_all(seed_tasks)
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
    return { "name": "Task API", "version": "2.0", "endpoints": ["/health", "/tasks", "/stats", "/reset"] }

@app.get("/health")
async def health_check():
    return { "status": "ok" }

class CreateTask(BaseModel):
    title: Optional[str] = None

class UpdateTask(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None

'''
Stage 1: Read from the database and implement the GET endpoints for reading tasks and a separate endpoint for reading a single task.
'''

'''
EXTRA: Filtering with query parameters for retrieving tasks based on their completion status and title.
'''


@app.get(
    "/tasks",
    summary="Retrieve the list of tasks",
    description="Retrieve the list of tasks. Returns an empty list if no tasks are found."
)
async def get_task(
    session: SessionDep,
    done: Optional[bool] = None,
    search: Optional[str] = None,
) -> list[Task]:
    statement = select(Task)

    if done is not None:
        statement = statement.where(Task.done == done)

    if search is not None:
        statement =statement.where(col(Task.title).ilike(f"%{search}%"))

    tasks = session.exec(statement).all()
    
    return tasks

@app.get(
    "/tasks/{id}",
    summary="Retrieve a specific task",
    description="Retrieve a specific task by its ID."
)
async def get_task(
    session: SessionDep,
    id: int
) -> Task:
    task = session.exec(select(Task).where(Task.id == id)).first()

    if not task:
        return JSONResponse(
            status_code=404, 
            content={"error": f"Task {id} not found"}
        )

    return task

'''
Stage 2: Implement the POST endpoint for creating a new task.
'''

@app.post(
    "/tasks",
    status_code=201,
    summary="Create a new task",
    description="Create a new task with the provided details."
)
async def create_task(
    *, 
    session: SessionDep,
    new_task: CreateTask,
) -> Task:
    title = new_task.title.strip() if new_task.title else None

    if not new_task.title:
        return JSONResponse(
            status_code=400, 
            content={"error": "Title is required and cannot be empty"}
        )

    newTask = Task(
        title=title,
        done=False
    )
    session.add(newTask)
    session.commit()
    session.refresh(newTask)

    return newTask

'''
Stage 3: Implement the PUT endpoint for updating an existing id's details or status and the DELETE endpoint for deleting a task by ID.
'''

@app.put(
    "/tasks/{id}",
    status_code=200,
    summary="Update an existing task",
    description="Update an existing task with the provided details."
)
async def update_task(
    session: SessionDep,
    id: int, 
    updated_task: UpdateTask,
) -> Task:
    task = session.get(Task, id)

    if not task:
        return JSONResponse(
            status_code=404, 
            content={"error": f"Task {id} not found"}
        )

    task_data = updated_task.model_dump(exclude_unset=True)

    if isinstance(task_data.get("title"), str):
        task_data["title"] = task_data["title"].strip()

    has_valid_title = bool(task_data.get("title"))
    has_valid_done = task_data.get("done") is not None

    if not has_valid_title and not has_valid_done:
        return JSONResponse(
            status_code=400, 
            content={"error": "Request body must include title and/or done"}
        )
    
    task.sqlmodel_update(task_data)
    session.add(task)
    session.commit()
    session.refresh(task)

    return task

@app.delete(
    "/tasks/{id}",
    status_code=204,
    summary="Delete a task",
    description="Delete a task by its ID."
)
async def delete_task(
    session: SessionDep,
    id: int
):
    task = session.get(Task, id)

    if not task:
        return JSONResponse(
            status_code=404, 
            content={"error": f"Task {id} not found"}
        )

    session.delete(task)
    session.commit()

'''
EXTRA: Implement an endpoint to retrieve statistics about tasks, including counts of completed and pending tasks.
'''

@app.get(
        "/stats",
        summary="Retrieve task statistics based on completion status",
        description="Retrieve statistics about tasks, including counts of completed and pending tasks."
)
async def get_task_stats(session: SessionDep):
    total_tasks = session.exec(text("SELECT COUNT(*) FROM task")).scalar()
    completed_tasks = session.exec(text("SELECT COUNT(*) FROM task WHERE done = TRUE")).scalar()
    pending_tasks = session.exec(text("SELECT COUNT(*) FROM task WHERE done = FALSE")).scalar()

    return {
        "total": total_tasks,
        "done": completed_tasks,
        "open": pending_tasks
    }

'''
EXTRA: Implement an endpoint to reset the task list.
'''

@app.post(
        "/reset",
        summary="Reset the task list to its initial state",
        description="Reset the task list to its initial state with predefined tasks."
)
async def reset_tasks(session: SessionDep):
    session.exec(delete(Task))
    session.commit()
    session.add_all(seed_tasks)
    session.commit()
    for task in seed_tasks:
        session.refresh(task)
    return seed_tasks