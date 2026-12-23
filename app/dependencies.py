import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.database import get_db
from app.repositories.users import UserRepository
from app.schemas import UserOut
from app.security import decode_access_token
from app.enums import Role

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


def require_roles(*allowed):
    def checker(user: UserOut = Depends(get_current_user)):
        if user.role not in allowed:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action",
            )
        return user

    return checker


require_admin = require_roles(Role.ADMIN)
require_any_role = require_roles(Role.ADMIN, Role.USER)