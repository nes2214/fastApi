from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from pydantic import BaseModel
from typing import Annotated
import user
from app import models as md

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


user.add_user(user.User(id="joanfer", password="Mactron123", name="Joan Fernandez"))
user.add_user(user.User(id="rubenco", password="Rubenco123", name="Rubén Cordero", disabled=True))

dl = [
    md.Doctor(id=1, name="Joan", surname="Fernandez", speciality="Cirujano", license_number="AA0182"),
    md.Doctor(id=2, name="Rubén", surname="Cordero", speciality="Pediatria", license_number="AA0183"),
]




class Token(BaseModel):
    access_token: str
    token_type: str


class UserOut(BaseModel):
    id: str
    name: str | None = None
    disabled: bool | None = None


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        username = user.token_user(token)
        if username is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception

    current_user = user.get_user(username)
    if current_user is None:
        raise credentials_exception
    return current_user


async def get_current_active_user(
    current_user: Annotated[user.User, Depends(get_current_user)]
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# --- Endpoints ---
@app.post("/token", response_model=Token)
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    if not user.authenticate(form_data.username, form_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = user.token_create(form_data.username)
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/user/me", response_model=UserOut)
async def read_users_me(current_user: Annotated[user.User, Depends(get_current_active_user)]):
    return current_user


@app.get("/doctors")
async def list_doctors(current_user: Annotated[user.User, Depends(get_current_active_user)]):
    return dl
