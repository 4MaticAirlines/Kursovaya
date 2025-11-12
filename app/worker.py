from celery import Celery
import time
import os

# Настройки Celery. Брокер (очередь) и Бэкенд (результаты) - Redis
celery_app = Celery(
    'app',
    broker='redis://keydb:6379/0',
    backend='redis://keydb:6379/0'
)


@celery_app.task(bind=True)
def create_task(self, order_id: int, item: str, quantity: int):
    """Фоновая задача для обработки заказа."""
    # Имитируем долгую обработку (например, списание денег, проверка склада)
    total_sleep_time = 10
    for i in range(total_sleep_time):
        time.sleep(1)
        # Обновляем прогресс (опционально)
        self.update_state(
            state='PROGRESS',
            meta={'current': i + 1, 'total': total_sleep_time, 'status': f'Processing {item}...'}
        )

    # "Результат" обработки заказа
    result = f"Order #{order_id} for {quantity} x {item} has been processed successfully."
    return result