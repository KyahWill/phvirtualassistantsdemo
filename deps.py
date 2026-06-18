from functools import lru_cache
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status

from db import get_database
from db.base import Database, User


@lru_cache(maxsize=1)
def _db() -> Database:
    return get_database()


def get_db() -> Database:
    return _db()


DbDep = Annotated[Database, Depends(get_db)]


def get_current_user(
    db: DbDep,
    session_token: Annotated[str | None, Cookie()] = None,
) -> User:
    if not session_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user_id = db.get_session_user_id(session_token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def get_current_va(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "va":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="VA account required")
    return user


def get_current_bo(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "bo":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Business owner account required")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentVA   = Annotated[User, Depends(get_current_va)]
CurrentBO   = Annotated[User, Depends(get_current_bo)]
