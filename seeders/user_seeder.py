from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.app_user_model import AppUserModel, RoleUser, UserGender, UserStatus

DEFAULT_CLIENT_PASSWORD = "Client1234!"

DEMO_USERS: tuple[dict, ...] = (
    {
        "email": "carlos.mendez@volumelab.com",
        "name": "Carlos",
        "lastname": "Méndez",
        "birth_date": date(1994, 5, 14),
        "gender": UserGender.HOMBRE,
        "role": RoleUser.CLIENTE,
        "status": UserStatus.ACTIVO,
        "height_cm": 179,
    },
    {
        "email": "laura.sanchez@volumelab.com",
        "name": "Laura",
        "lastname": "Sánchez",
        "birth_date": date(1997, 9, 22),
        "gender": UserGender.MUJER,
        "role": RoleUser.CLIENTE,
        "status": UserStatus.ACTIVO,
        "height_cm": 166,
    },
    {
        "email": "diego.navarro@volumelab.com",
        "name": "Diego",
        "lastname": "Navarro",
        "birth_date": date(1991, 2, 3),
        "gender": UserGender.HOMBRE,
        "role": RoleUser.CLIENTE,
        "status": UserStatus.ACTIVO,
        "height_cm": 184,
    },
    {
        "email": "sofia.ruiz@volumelab.com",
        "name": "Sofía",
        "lastname": "Ruiz",
        "birth_date": date(1999, 11, 18),
        "gender": UserGender.MUJER,
        "role": RoleUser.CLIENTE,
        "status": UserStatus.ACTIVO,
        "height_cm": 162,
    },
    {
        "email": "alex.torres@volumelab.com",
        "name": "Álex",
        "lastname": "Torres",
        "birth_date": date(1996, 7, 29),
        "gender": UserGender.PREFIERO_NO_DECIR,
        "role": RoleUser.CLIENTE,
        "status": UserStatus.ACTIVO,
        "height_cm": 174,
    },
    {
        "email": "bloqueado@volumelab.com",
        "name": "Usuario",
        "lastname": "Bloqueado",
        "birth_date": date(1990, 1, 10),
        "gender": UserGender.HOMBRE,
        "role": RoleUser.CLIENTE,
        "status": UserStatus.BLOQUEADO,
        "height_cm": 175,
    },
)


def seed_users(db: Session, password: str = DEFAULT_CLIENT_PASSWORD) -> int:
    """
    Crea de forma idempotente usuarios CLIENTE de prueba (activos y uno bloqueado)
    comprobando unicidad por email insensible a mayúsculas/minúsculas.
    """
    existing_emails = {
        email.lower()
        for (email,) in db.query(func.lower(AppUserModel.email)).all()
    }

    inserted = 0
    for item in DEMO_USERS:
        email = item["email"].strip()
        if email.lower() in existing_emails:
            continue

        user = AppUserModel(
            email=email,
            password_hash=hash_password(password),
            name=item["name"],
            lastname=item["lastname"],
            birth_date=item["birth_date"],
            gender=item["gender"],
            role=item["role"],
            status=item["status"],
            height_cm=item["height_cm"],
        )
        db.add(user)
        existing_emails.add(email.lower())
        inserted += 1

    if inserted > 0:
        db.commit()
    return inserted
