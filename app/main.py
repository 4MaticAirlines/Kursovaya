from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.worker import create_task, celery_app
import redis

# Подключаемся к Redis для кеширования
redis_client = redis.Redis(host='keydb', port=6379, decode_responses=True)

app = FastAPI(title="Order Processing API (Grade 3)")


class Order(BaseModel):
    id: int
    item: str
    quantity: int


@app.post("/orders/")
async def create_order(order: Order):
    """Создает новый заказ и ставит задачу на обработку в очередь."""
    # Отправляем задачу в Celery
    task = create_task.delay(order.id, order.item, order.quantity)

    # Сохраняем связь task_id и order_id в Redis (кеш)
    redis_client.set(f"task:{task.id}", order.id)

    return {"message": "Order received", "task_id": task.id, "order_id": order.id}


@app.get("/orders/status/{task_id}")
async def get_status(task_id: str):
    """Проверяет статус задачи по её task_id."""
    # Пытаемся получить результат ИЗ КЕША (Redis)
    cached_result = redis_client.get(f"result:{task_id}")
    if cached_result:
        return {"task_id": task_id, "status": "COMPLETED (from cache)", "result": cached_result}

    # Если в кеше нет, запрашиваем статус у Celery
    task_result = celery_app.AsyncResult(task_id)

    if task_result.ready():
        # Если задача завершена, сохраняем результат в кеш
        result = task_result.result
        redis_client.set(f"result:{task_id}", result, ex=300)  # TTL 5 минут
        return {"task_id": task_id, "status": task_result.status, "result": result}
    else:
        return {"task_id": task_id, "status": task_result.status, "result": None}


@app.get("/")
async def root():
    return {"message": "Order Processing Service is running!"}