from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
from contextlib import asynccontextmanager
import os

# Создаем директорию для данных, если её нет
os.makedirs("/app/data", exist_ok=True)
DB_PATH = "/app/data/todo.db"

# Создаем таблицу при запуске
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS todo_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            completed BOOLEAN NOT NULL DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # При запуске
    init_db()
    yield
    # При остановке (ничего не делаем)

app = FastAPI(lifespan=lifespan)

# Модели Pydantic
class TodoItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False

class TodoItem(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    completed: bool

# CRUD операции
@app.post("/items", response_model=TodoItem)
def create_item(item: TodoItemCreate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO todo_items (title, description, completed) VALUES (?, ?, ?)",
        (item.title, item.description, item.completed)
    )
    item_id = cursor.lastrowid
    conn.commit()
    
    cursor.execute("SELECT * FROM todo_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    conn.close()
    
    return TodoItem(id=row[0], title=row[1], description=row[2], completed=bool(row[3]))

@app.get("/items", response_model=List[TodoItem])
def read_items():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM todo_items")
    rows = cursor.fetchall()
    conn.close()
    
    return [
        TodoItem(id=row[0], title=row[1], description=row[2], completed=bool(row[3]))
        for row in rows
    ]

@app.get("/items/{item_id}", response_model=TodoItem)
def read_item(item_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM todo_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return TodoItem(id=row[0], title=row[1], description=row[2], completed=bool(row[3]))

@app.put("/items/{item_id}", response_model=TodoItem)
def update_item(item_id: int, item: TodoItemCreate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Проверяем существование
    cursor.execute("SELECT * FROM todo_items WHERE id = ?", (item_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")
    
    # Обновляем
    cursor.execute(
        "UPDATE todo_items SET title = ?, description = ?, completed = ? WHERE id = ?",
        (item.title, item.description, item.completed, item_id)
    )
    conn.commit()
    
    # Возвращаем обновленный
    cursor.execute("SELECT * FROM todo_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    conn.close()
    
    return TodoItem(id=row[0], title=row[1], description=row[2], completed=bool(row[3]))

@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM todo_items WHERE id = ?", (item_id,))
    conn.commit()
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")
    
    conn.close()
    return {"message": "Item deleted successfully"}