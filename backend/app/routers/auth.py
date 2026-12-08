from datetime import datetime, timedelta, timezone

import jwt
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserRegister, UserResponse, UserLogin, TokenResponse
from app.services.password import hash_password, verify_password

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    # Проверяем, существует ли пользователь с таким логином.
    existing_user = db.scalar(
        select(User).where(User.login == user_data.login)
    )

    if existing_user:
        logger.info(
            "Registration rejected: login already exists"
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This login is already registered",
        )

    # Создаём пользователя с хэшем пароля.
    new_user = User(
        login=user_data.login,
        password_hash=hash_password(user_data.password),
    )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This login is already registered",
        )

    logger.info(
        "User registered successfully: user_id=%s",
        new_user.id,
    )

    return new_user
@router.post("/login", response_model=TokenResponse)
def login_user(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.scalar(
        select(User).where(User.login == user_data.login)
    )

    if not user or not verify_password(
        user_data.password,
        user.password_hash,
    ):
        logger.info("Login rejected: invalid credentials")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect login or password",
        )

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    token_data = {
        "sub": str(user.id),
        "exp": expire,
    }

    access_token = jwt.encode(
        token_data,
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )

    logger.info("User logged in successfully: user_id=%s", user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


from app.core.security import get_current_user


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
