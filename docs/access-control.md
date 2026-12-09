# Дискреционная модель доступа (DAC)

Каждый инцидент имеет владельца (`incidents.owner_id`). Владелец обладает полным доступом независимо от наличия записи в ACL.

Таблица `incident_permissions` задаёт индивидуальные разрешения для пары «пользователь — инцидент»:

- `can_read` — получить инцидент и видеть его в списке;
- `can_update` — изменять поля инцидента;
- `can_delete` — удалять инцидент.

Разрешения независимы. Например, `can_update=true` не означает автоматически `can_read=true`. Все проверки выполняются backend-ом. Пользователь, не являющийся владельцем, может управлять ACL только при совпадении `owner_id` с его ID.

## Управление ACL

- `GET /api/incidents/{incident_id}/permissions` — список ACL владельцем;
- `PUT /api/incidents/{incident_id}/permissions/{target_user_id}` — создать или заменить набор разрешений;
- `DELETE /api/incidents/{incident_id}/permissions/{target_user_id}` — отозвать запись ACL.

## Запросы доступа

Пользователь, уже имеющий хотя бы одно разрешение на инцидент, может запросить выдачу прав третьему пользователю. Запрос не меняет ACL до решения владельца.

- `POST /api/incidents/{incident_id}/access-requests` — создать запрос;
- `GET /api/incidents/{incident_id}/access-requests` — список запросов владельцем;
- `POST /api/incidents/{incident_id}/access-requests/{request_id}/decision` — решение `approved` или `rejected`.

После `approved` backend создаёт или обновляет ACL целевого пользователя. Повторно разрешить уже обработанный запрос нельзя (`409`). Решение может принимать только владелец.

## Журнал аудита

`GET /api/audit` возвращает события текущего пользователя. `GET /api/audit?incident_id=...` возвращает историю конкретного инцидента владельцу или пользователю с `can_read=true`. Для удаления ресурса сохраняется числовой ID инцидента в записи аудита.

События фиксируются в той же транзакции, что и операция: `incident.created`, `incident.updated`, `incident.deleted`, `permission.granted_or_updated`, `permission.revoked`, `access_request.created`, `access_request.approved`, `access_request.rejected`.
