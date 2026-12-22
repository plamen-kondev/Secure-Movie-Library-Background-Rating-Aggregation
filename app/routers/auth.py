from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.enums import Role
from app.repositories.users import DuplicateUsernameError, UserRepository
from app.schemas import UserOut, UserRegister
from app.security import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])


def get_user_repo(conn=Depends(get_db)):
    return UserRepository(conn)


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: UserRegister, users=Depends(get_user_repo)):
    try:
        return users.create(payload.username, hash_password(payload.password), Role.USER.value)
    except DuplicateUsernameError:
        raise HTTPException(status_code=409, detail="Username is already taken")
