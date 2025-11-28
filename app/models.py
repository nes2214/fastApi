from pydantic import BaseModel
from typing import List
import datetime as dt

class Doctor(BaseModel):
    id: int
    name: str
    surname: str
    speciality: str
    license_number: str


class DoctorCreate(BaseModel):
    name: str
    surname: str
    speciality: str
    license_number: str


class DoctorUpdate(BaseModel):
    name: str | None = None
    surname: str | None = None
    speciality: str | None = None
    license_number: str | None = None