from datetime import datetime, timezone

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import (
    User,
    MLModel,
    Incident,
    IncidentPermission,
    AccessRequest,
)
from app.services.password import hash_password
from app.services.audit import record_audit


DEMO_PASSWORD = "DemoPass2026!"

DEMO_USERS = [
    "anastasiia",
    "sofia",
    "victoria",
    "andrey",
    "roman",
    "dmitry",
]

DEMO_INCIDENTS = [
    {
        "title": "Рост числа подозрительных транзакций",
        "description": "Зафиксировано увеличение доли подозрительных операций. Требуется проверка распределения входных данных.",
        "incident_type": "data_drift",
        "status": "open",
        "owner": "anastasiia",
        "model": "transaction-fraud-detection",
    },
    {
        "title": "Снижение точности Fraud Detection",
        "description": "Демонстрационный случай ухудшения метрик качества модели обнаружения мошенничества.",
        "incident_type": "performance_degradation",
        "status": "investigating",
        "owner": "anastasiia",
        "model": "transaction-fraud-detection",
    },
    {
        "title": "Изменение поведения клиентов",
        "description": "Изменилось распределение пользовательской активности относительно предыдущего периода.",
        "incident_type": "concept_drift",
        "status": "open",
        "owner": "sofia",
        "model": "customer-churn-predictor",
    },
    {
        "title": "Проблема с качеством входных данных",
        "description": "Обнаружены пропущенные и некорректные значения во входном наборе данных.",
        "incident_type": "data_quality",
        "status": "resolved",
        "owner": "sofia",
        "model": "credit-offer-ranker",
    },
    {
        "title": "Ошибка обработки запросов модели",
        "description": "Демонстрационный сбой обработки запросов в inference pipeline.",
        "incident_type": "inference_failure",
        "status": "investigating",
        "owner": "victoria",
        "model": "behavioral-anomaly-detection",
    },
    {
        "title": "Аномальный рост пропущенных значений",
        "description": "Увеличилась доля пропусков в признаках, используемых моделью.",
        "incident_type": "data_quality",
        "status": "open",
        "owner": "andrey",
        "model": "customer-churn-predictor",
    },
    {
        "title": "Ухудшение качества ранжирования",
        "description": "Демонстрационное снижение метрик ранжирования кредитных предложений.",
        "incident_type": "performance_degradation",
        "status": "resolved",
        "owner": "anastasiia",
        "model": "credit-offer-ranker",
    },
]


def get_or_create_user(db, login):
    user = db.scalar(select(User).where(User.login == login))

    if user is None:
        user = User(
            login=login,
            password_hash=hash_password(DEMO_PASSWORD),
        )
        db.add(user)
        db.flush()
        print(f"Создан пользователь: {login}")
    else:
        print(f"Пользователь уже существует: {login}")

    return user


def get_or_create_incident(db, data, users, models):
    incident = db.scalar(
        select(Incident).where(Incident.title == data["title"])
    )

    if incident is not None:
        print(f"Инцидент уже существует: {data['title']}")
        return incident

    incident = Incident(
        title=data["title"],
        description=data["description"],
        incident_type=data["incident_type"],
        status=data["status"],
        owner_id=users[data["owner"]].id,
        ml_model_id=models[data["model"]].id,
    )
    db.add(incident)
    db.flush()

    record_audit(
        db,
        actor_id=incident.owner_id,
        incident_id=incident.id,
        action="incident.created",
        details={"title": incident.title, "source": "demo_seed"},
    )

    print(f"Создан инцидент: {data['title']}")
    return incident


def set_permission(db, incident, user, can_read, can_update, can_delete):
    permission = db.scalar(
        select(IncidentPermission).where(
            IncidentPermission.incident_id == incident.id,
            IncidentPermission.user_id == user.id,
        )
    )

    if permission is None:
        permission = IncidentPermission(
            incident_id=incident.id,
            user_id=user.id,
        )
        db.add(permission)

    permission.can_read = can_read
    permission.can_update = can_update
    permission.can_delete = can_delete


def create_access_request(
    db,
    incident,
    requester,
    target,
    status_value,
    permissions,
    message,
):
    request = db.scalar(
        select(AccessRequest).where(
            AccessRequest.incident_id == incident.id,
            AccessRequest.requester_id == requester.id,
            AccessRequest.target_user_id == target.id,
            AccessRequest.status == status_value,
        )
    )

    if request is not None:
        print(f"Запрос уже существует: {status_value}, {target.login}")
        return

    now = datetime.now(timezone.utc)

    request = AccessRequest(
        incident_id=incident.id,
        requester_id=requester.id,
        target_user_id=target.id,
        can_read=permissions["can_read"],
        can_update=permissions["can_update"],
        can_delete=permissions["can_delete"],
        message=message,
        status=status_value,
    )

    if status_value in ("approved", "rejected"):
        request.resolved_at = now
        request.resolved_by = incident.owner_id

    db.add(request)
    db.flush()

    record_audit(
        db,
        actor_id=requester.id if status_value == "pending" else incident.owner_id,
        incident_id=incident.id,
        action=f"access_request.{status_value}",
        details={
            "request_id": request.id,
            "target_user_id": target.id,
            "source": "demo_seed",
        },
    )

    print(f"Создан запрос: {status_value}, получатель {target.login}")


def main():
    with SessionLocal() as db:
        try:
            users = {
                login: get_or_create_user(db, login)
                for login in DEMO_USERS
            }

            models = {
                slug: db.scalar(
                    select(MLModel).where(MLModel.slug == slug)
                )
                for slug in {
                    item["model"] for item in DEMO_INCIDENTS
                }
            }

            missing_models = [
                slug for slug, model in models.items()
                if model is None
            ]

            if missing_models:
                raise RuntimeError(
                    f"В каталоге отсутствуют ML-модели: {missing_models}"
                )

            incidents = {
                item["title"]: get_or_create_incident(
                    db, item, users, models
                )
                for item in DEMO_INCIDENTS
            }

            incident1 = incidents["Рост числа подозрительных транзакций"]
            incident2 = incidents["Снижение точности Fraud Detection"]
            incident3 = incidents["Изменение поведения клиентов"]

            # София получает чтение и изменение двух инцидентов Анастасии.
            set_permission(
                db, incident1, users["sofia"], True, True, False
            )
            set_permission(
                db, incident2, users["sofia"], True, True, False
            )

            # Виктория получает только чтение первого инцидента.
            set_permission(
                db, incident1, users["victoria"], True, False, False
            )

            # Андрей получает только чтение инцидента Софии.
            set_permission(
                db, incident3, users["andrey"], True, False, False
            )

            # София запрашивает доступ для других пользователей.
            create_access_request(
                db,
                incident1,
                users["sofia"],
                users["roman"],
                "pending",
                {
                    "can_read": True,
                    "can_update": False,
                    "can_delete": False,
                },
                "Прошу предоставить доступ для ознакомления с инцидентом.",
            )

            create_access_request(
                db,
                incident2,
                users["sofia"],
                users["dmitry"],
                "approved",
                {
                    "can_read": True,
                    "can_update": True,
                    "can_delete": False,
                },
                "Нужен доступ для совместной работы над инцидентом.",
            )

            create_access_request(
                db,
                incident2,
                users["sofia"],
                users["victoria"],
                "rejected",
                {
                    "can_read": True,
                    "can_update": False,
                    "can_delete": False,
                },
                "Запрос демонстрирует отклонённое предоставление доступа.",
            )

            # Одобренный запрос должен сопровождаться реальным разрешением.
            set_permission(
                db, incident2, users["dmitry"], True, True, False
            )

            db.commit()

            print("\nДемонстрационные данные успешно подготовлены.")
            print(f"Пароль новых аккаунтов: {DEMO_PASSWORD}")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    main()
