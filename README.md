# FastAPI Микросервисы: ToDo и Short URL

Два микросервиса на FastAPI с использованием Docker и SQLite.

## Сервисы

### 1. ToDo-сервис (порт 8000)
- CRUD операции для задач
- Хранение в SQLite
- Документация: `http://localhost:8000/docs`

### 2. Сервис сокращения URL (порт 8001)
- Создание коротких ссылок
- Перенаправление по короткому ID
- Статистика переходов
- Документация: `http://localhost:8001/docs`

## Запуск через Docker

### 1. Сборка образов
```bash
# ToDo-сервис
docker build -t todo-service ./todo_app

# URL-сервис
docker build -t shorturl-service ./shorturl_app