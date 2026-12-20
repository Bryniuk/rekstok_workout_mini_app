import sqlite3
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Workout Tracker API")

# Разрешаем приложению на GitHub Pages отправлять запросы на этот сервер
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = "workouts.db"

# Создаём таблицу для подходов (если её ещё нет)
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            exercise TEXT NOT NULL,
            value REAL NOT NULL,
            weight REAL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# Формат данных, которые присылает приложение
class WorkoutSet(BaseModel):
    user_id: int
    exercise: str
    value: float
    weight: float = 0

# 1. Получить все подходы конкретного пользователя
@app.get("/sets/{user_id}")
def get_sets(user_id: int):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, exercise, value, weight, created_at FROM workouts WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# 2. Сохранить новый подход
@app.post("/sets")
def add_set(item: WorkoutSet):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO workouts (user_id, exercise, value, weight, created_at) VALUES (?, ?, ?, ?, ?)",
        (item.user_id, item.exercise, item.value, item.weight, now)
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": new_id, "status": "ok", "created_at": now}

# 3. Удалить подход (если записали с ошибкой)
@app.delete("/sets/{set_id}")
def delete_set(set_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM workouts WHERE id = ?", (set_id,))
    conn.commit()
    conn.close()
    return {"status": "deleted"}