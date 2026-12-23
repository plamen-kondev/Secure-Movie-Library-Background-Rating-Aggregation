from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user, get_user_repo
from app.enums import Role
from app.repositories.users import DuplicateUsernameError, UserRepository
from app.schemas import Token, UserOut, UserRegister
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def get_user_repo(conn=Depends(get_db)):
    return UserRepository(conn)


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: UserRegister, users=Depends(get_user_repo)):
    try:
        return users.create(payload.username, hash_password(payload.password), Role.USER.value)
    except DuplicateUsernameError:
        raise HTTPException(status_code=409, detail="Username is already taken")


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), users=Depends(get_user_repo)):
    user = users.get_by_username(form.username)
    if user is None or not verify_password(form.password, user["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(user["id"], user["role"])
    minutes = get_settings().access_token_expire_minutes
    return Token(access_token=token, expires_in=minutes * 60)


@router.get("/me", response_model=UserOut)
def me(user: UserOut = Depends(get_current_user)):
    return user
