import asyncpg
import uvicorn
from fastapi import FastAPI
import db

from user import User, add_user
from api import doctor_router

app: FastAPI = FastAPI(lifespan=db.lifespan, title="Doctores")
app.include_router(doctor_router)


add_user(User("Nestor   ", "123"))

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8080,
        reload=True
    )
