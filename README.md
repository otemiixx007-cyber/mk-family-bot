# Бот MK Family
Запуск: `pip install -r requirements.txt && uvicorn app:app --port 8000`, веб-чат: http://localhost:8000

WhatsApp Cloud API: переменные окружения `WA_TOKEN`, `PHONE_ID`, `VERIFY_TOKEN`; webhook `https://<домен>/webhook`, подписка на `messages`.

Render: build `pip install -r requirements.txt`, start `uvicorn app:app --host 0.0.0.0 --port $PORT`. Бесплатный тариф засыпает: первый ответ может идти около минуты.

Заказы для оператора пишутся в `orders.jsonl` (только тестовые данные).

Ограничения: понимание текста на правилах, ответы на русском и казахском (казахские тексты стоит проверить носителю); сессии в памяти; одна корзина на один ресторан; подпись webhook не проверяется.
