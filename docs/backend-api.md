# Backend API

Все endpoints кроме `/`, `/health`, `/api/register` и `/api/login` требуют JWT: `Authorization: Bearer <token>`.

## Аутентификация

- `POST /api/register`
- `POST /api/login`
- `GET /api/me`

## Инциденты

- `POST /api/incidents`
- `GET /api/incidents`
- `GET /api/incidents/{incident_id}`
- `PATCH /api/incidents/{incident_id}`
- `DELETE /api/incidents/{incident_id}`

Пример создания:

```bash
curl -X POST http://localhost:8000/api/incidents \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Data drift","description":"Input distribution changed","incident_type":"data_drift"}'
```

## Разрешения

- `GET /api/incidents/{incident_id}/permissions`
- `PUT /api/incidents/{incident_id}/permissions/{target_user_id}`
- `DELETE /api/incidents/{incident_id}/permissions/{target_user_id}`

Пример выдачи разрешений:

```bash
curl -X PUT http://localhost:8000/api/incidents/1/permissions/2 \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"can_read":true,"can_update":false,"can_delete":false}'
```

## Запросы доступа

- `POST /api/incidents/{incident_id}/access-requests`
- `GET /api/incidents/{incident_id}/access-requests`
- `POST /api/incidents/{incident_id}/access-requests/{request_id}/decision`

Создание запроса:

```json
{
  "target_login": "analyst_2",
  "can_read": true,
  "can_update": false,
  "can_delete": false,
  "message": "Нужен доступ для анализа инцидента"
}
```

Решение владельца:

```json
{"decision": "approved"}
```

Допустимые решения: `approved`, `rejected`.

## Аудит

- `GET /api/audit`
- `GET /api/audit?incident_id=1&limit=100&offset=0`

## Основные коды ошибок

- `401` — отсутствует или недействителен JWT;
- `403` — недостаточно прав;
- `404` — инцидент, пользователь или запрос не найден;
- `409` — конфликт состояния, например повторное разрешение запроса;
- `422` — ошибка валидации входных данных.
