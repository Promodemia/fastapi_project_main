from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, HttpUrl
from typing import Optional
import sqlite3
import secrets
import datetime
import os

# Создаем директорию для данных, если её нет
os.makedirs("/app/data", exist_ok=True)
DB_PATH = "/app/data/shorturl.db"

# Создаем таблицу при запуске
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_id TEXT UNIQUE NOT NULL,
            original_url TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            access_count INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

# Инициализируем БД сразу
init_db()

app = FastAPI()

# Модели Pydantic
class URLRequest(BaseModel):
    url: HttpUrl  # Валидация URL

class URLStats(BaseModel):
    short_id: str
    original_url: str
    created_at: str
    access_count: int

# Генерация короткого ID
def generate_short_id(length: int = 8) -> str:
    return secrets.token_urlsafe(length)[:length]

@app.post("/shorten")
def shorten_url(request: URLRequest):
    short_id = generate_short_id()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Проверяем на уникальность (маловероятно, но на всякий случай)
    attempts = 0
    while attempts < 5:
        cursor.execute("SELECT short_id FROM urls WHERE short_id = ?", (short_id,))
        if not cursor.fetchone():
            break
        short_id = generate_short_id()
        attempts += 1
    
    # Вставляем в БД
    cursor.execute(
        "INSERT INTO urls (short_id, original_url) VALUES (?, ?)",
        (short_id, str(request.url))
    )
    conn.commit()
    conn.close()
    
    return {"short_url": f"http://localhost:8001/{short_id}", "short_id": short_id}

@app.get("/{short_id}")
def redirect_to_url(short_id: str, response: Response):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Получаем URL и увеличиваем счетчик
    cursor.execute("SELECT original_url FROM urls WHERE short_id = ?", (short_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Short URL not found")
    
    # Увеличиваем счетчик обращений
    cursor.execute("UPDATE urls SET access_count = access_count + 1 WHERE short_id = ?", (short_id,))
    conn.commit()
    conn.close()
    
    # Перенаправляем
    response.status_code = 302
    response.headers["Location"] = row[0]
    return {"message": "Redirecting..."}

@app.get("/stats/{short_id}", response_model=URLStats)
def get_url_stats(short_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT short_id, original_url, created_at, access_count FROM urls WHERE short_id = ?",
        (short_id,)
    )
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Short URL not found")
    
    return URLStats(
        short_id=row[0],
        original_url=row[1],
        created_at=row[2],
        access_count=row[3]
    )