import json
import httpx

# URL локального FastAPI-приложения (в облаке недоступен, но для единообразия)
# В облачной функции мы не можем достучаться до localhost,
# поэтому используем прямой вызов логики через httpx к самому FastAPI,
# запущенному в том же контейнере (или переиспользуем код).
# В Yandex Cloud Functions контейнер изолирован, поэтому
# правильный подход — импортировать FastAPI-приложение и вызывать его через ASGI.

from main import app  


async def _call_fastapi(path: str, query_params: dict) -> dict:
    
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.get(path, params=query_params)
        return {
            "statusCode": resp.status_code,
            "headers": {"Content-Type": "application/json"},
            "body": resp.text,
        }


def handler(event, context):
    """
    Точка входа для Yandex Cloud Functions.
    event содержит:
      - httpMethod
      - path
      - queryStringParameters
      - body
      - headers
    """
    # Определяем путь запроса
    path = event.get("path", "/api/crypto")

    # Параметры строки запроса
    query_params = event.get("queryStringParameters") or {}

    # Если запрос к /api/crypto — вызываем FastAPI
    if path == "/api/crypto" or path == "/":
        import asyncio
        result = asyncio.run(_call_fastapi("/api/crypto", query_params))
        return result

    # Для остальных путей возвращаем 404
    return {
        "statusCode": 404,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"detail": "Not found"}),
    }