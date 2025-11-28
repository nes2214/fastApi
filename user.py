import jwt
from argon2 import PasswordHasher
from dataclasses import dataclass
from datetime import timedelta, datetime, timezone

SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


@dataclass
class User:
    id: str
    password: str
    name: str | None = None
    disabled: bool | None = None

    def __post_init__(self):
        self.password = PasswordHasher().hash(self.password)

    def verify_password(self, plain_password):
        try:
            return PasswordHasher().verify(self.password, plain_password)
        except Exception:
            return False


db: dict[str, User] = {}


def add_user(user: User):
    if user.id in db:
        return False
    db[user.id] = user
    return True


def get_user(id: str):
    return db.get(id)


def authenticate(username: str, password: str) -> bool:
    user = db.get(username)
    if not user:
        return False
    return user.verify_password(password)


def token_create(username: str, expires_delta: timedelta | None = None):
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    data = {"sub": username, "exp": expire}
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def token_user(token: str) -> str | None:
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    return payload.get("sub")
