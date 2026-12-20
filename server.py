import os
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Workout Tracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Берём секретную ссылку из настроек Render (Environment Variables)
DATABASE_URL = os.environ.get("DATABASE_URL")

def get_connection():
    return psycopg2.connect(DATABASE_URL)

# Создаём таблицу в PostgreSQL (если её ещё нет)
def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id SERIAL PRIMARY KEY,
            user_id BIGINT NOT NULL,
            exercise TEXT NOT NULL,
            value REAL NOT NULL,
            weight REAL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

init_db()

class WorkoutSet(BaseModel):
    user_id: int
    exercise: str
    value: float
    weight: float = 0

# 1. Получить все подходы конкретного пользователя
@app.get("/sets/{user_id}")
def get_sets(user_id: int):
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute(
        "SELECT id, exercise, value, weight, created_at FROM workouts WHERE user_id = %s ORDER BY id DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

# 2. Сохранить новый подход
@app.post("/sets")
def add_set(item: WorkoutSet):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO workouts (user_id, exercise, value, weight, created_at) VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (item.user_id, item.exercise, item.value, item.weight, now)
    )
    new_id = cursor.fetchone()[0]
    conn.commit()
    cursor.close()
    conn.close()
    return {"id": new_id, "status": "ok", "created_at": now}

# 3. Удалить подход
@app.delete("/sets/{set_id}")
def delete_set(set_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM workouts WHERE id = %s", (set_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return {"status": "deleted"}