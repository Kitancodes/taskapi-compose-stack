from fastapi import FastAPI, HTTPException, status
from models import Task, TaskCreate, TaskUpdate
from datetime import datetime
from typing import List
import logging
import os
import redis.asyncio as redis
import json
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, Integer, String, Boolean, DateTime, text
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class TaskModel(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(String(1000), nullable=True)
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)

redis_client = None

app = FastAPI(title="Task Management API", description="A simple REST API for managing tasks - DevOps Portfolio Project", version="2.0.0")

@app.on_event("startup")
async def startup():
    global redis_client
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    logger.info("Database and Redis connected")

@app.on_event("shutdown")
async def shutdown():
    await redis_client.close()

@app.get("/", tags=["Health"])
async def root():
    return {"message": "Task Management API is running", "version": "2.0.0", "status": "healthy"}

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/tasks", response_model=List[Task], tags=["Tasks"])
async def get_tasks():
    try:
        cached = await redis_client.get("all_tasks")
        if cached:
            logger.info("Returning tasks from cache")
            return json.loads(cached)
    except Exception as e:
        logger.warning(f"Redis error: {e}")

    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT * FROM tasks"))
        rows = result.fetchall()
        tasks = [Task(id=r.id, title=r.title, description=r.description, completed=r.completed, created_at=r.created_at) for r in rows]

    try:
        await redis_client.setex("all_tasks", 60, json.dumps([t.model_dump(mode='json') for t in tasks]))
        logger.info("Tasks cached in Redis")
    except Exception as e:
        logger.warning(f"Redis cache set error: {e}")

    return tasks

@app.get("/tasks/{task_id}", response_model=Task, tags=["Tasks"])
async def get_task(task_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT * FROM tasks WHERE id = :id"), {"id": task_id})
        row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task with ID {task_id} not found")
    return Task(id=row.id, title=row.title, description=row.description, completed=row.completed, created_at=row.created_at)

@app.post("/tasks", response_model=Task, status_code=status.HTTP_201_CREATED, tags=["Tasks"])
async def create_task(task_data: TaskCreate):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text("INSERT INTO tasks (title, description, completed, created_at) VALUES (:title, :description, :completed, :created_at) RETURNING *"),
            {"title": task_data.title, "description": task_data.description, "completed": task_data.completed, "created_at": datetime.now()}
        )
        row = result.fetchone()
        await session.commit()
    await redis_client.delete("all_tasks")
    return Task(id=row.id, title=row.title, description=row.description, completed=row.completed, created_at=row.created_at)

@app.put("/tasks/{task_id}", response_model=Task, tags=["Tasks"])
async def update_task(task_id: int, task_data: TaskUpdate):
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT * FROM tasks WHERE id = :id"), {"id": task_id})
        row = result.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task with ID {task_id} not found")
        updates = {}
        if task_data.title is not None: updates["title"] = task_data.title
        if task_data.description is not None: updates["description"] = task_data.description
        if task_data.completed is not None: updates["completed"] = task_data.completed
        if updates:
            set_clause = ", ".join([f"{k} = :{k}" for k in updates.keys()])
            updates["id"] = task_id
            result = await session.execute(text(f"UPDATE tasks SET {set_clause} WHERE id = :id RETURNING *"), updates)
            row = result.fetchone()
            await session.commit()
    await redis_client.delete("all_tasks")
    return Task(id=row.id, title=row.title, description=row.description, completed=row.completed, created_at=row.created_at)

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Tasks"])
async def delete_task(task_id: int):
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT * FROM tasks WHERE id = :id"), {"id": task_id})
        if not result.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task with ID {task_id} not found")
        await session.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": task_id})
        await session.commit()
    await redis_client.delete("all_tasks")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
