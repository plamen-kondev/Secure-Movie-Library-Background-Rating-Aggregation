import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.database import get_db
from app.repositories.users import UserRepository
from app.schemas import UserOut
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_user_repo(conn=Depends(get_db)):
    return UserRepository(conn)


def get_current_user(token: str = Depends(oauth2_scheme), users=Depends(get_user_repo)):
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        claims = decode_access_token(token)
        user_id = int(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized

    row = users.get_by_id(user_id)
    if row is None:
        raise unauthorized
    return UserOut.model_validate(row)