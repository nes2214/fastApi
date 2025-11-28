from fastapi import HTTPException, Query, File, Path, Body, APIRouter, Depends, Request, status, UploadFile
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from pydantic import BaseModel, TypeAdapter
from typing import Annotated
import boto3
from starlette.config import environ
from botocore.exceptions import NoCredentialsError
from user import get_user_from_token, authenticate, create_jwt_token, add_user
from typing import List
import asyncpg
import db
from loguru import logger
from models import Doctor, DoctorCreate, DoctorUpdate




doctor_router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

s3 = boto3.client(
    "s3",
    endpoint_url="https://s3.filebase.com",
    aws_access_key_id= environ['ACCESS_KEY'],
    aws_secret_access_key= environ['SECRET_KEY'],
)
BUCKET = "tttttttttttt"

class Token(BaseModel):
    access_token: str
    token_type: str



@doctor_router.post("/token")
async def token(data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    if not authenticate(data.username, data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    jwt_token = create_jwt_token(data.username)
    return Token(access_token=jwt_token, token_type="bearer")


class Account(BaseModel):
    owner: str
    amount: float


@doctor_router.get("/account/{owner}")
async def item_get(owner: str, token: Annotated[str, Depends(oauth2_scheme)]):
    user = get_user_from_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = db.account.select("owner amount").where(lambda record: record.owner == owner)
    if len(result) == 0:
        raise HTTPException(status_code=404, detail="Account not found")

    # account = TypeAdapter(Account).validate_python(vars(result[0]))
    return Account(**vars(result[0]))








def get_postgres(request: Request) -> asyncpg.Pool:
    return request.app.state.pool





@doctor_router.post("/doctors", response_model=Doctor)
async def create_doctor(
    doctor: DoctorCreate = Body(...),
    db_pool: asyncpg.Pool = Depends(get_postgres)
):
    query = """
        INSERT INTO doctors (name, surname, speciality, license_number)
        VALUES ($1, $2, $3, $4)
        RETURNING id, name, surname, speciality, license_number
    """
    try:
        async with db_pool.acquire() as conn:
            result = await conn.fetchrow(
                query,
                doctor.name,
                doctor.surname,
                doctor.speciality,
                doctor.license_number
            )

        if result:
            return Doctor(**dict(result))
        else:
            raise HTTPException(500, "Failed to create doctor")
    except Exception as e:
        logger.error(f"Error creating doctor: {e}")
        raise HTTPException(500, "Internal server error creating doctor")





@doctor_router.get("/doctors", response_model=List[Doctor])
async def get_doctors(db_pool: asyncpg.Pool = Depends(get_postgres)):
    query = "SELECT id, name, surname, speciality, license_number FROM doctors"
    try:
        async with db_pool.acquire() as conn:
            results = await conn.fetch(query)
            return [Doctor(**dict(r)) for r in results]
    except Exception as e:
        logger.error(f"Error fetching doctors: {e}")
        raise HTTPException(500, "Failed to retrieve doctors")





@doctor_router.get("/doctors/{id}", response_model=Doctor)
async def get_doctor(
    id: int = Path(..., ge=1),
    db_pool: asyncpg.Pool = Depends(get_postgres)
):
    query = """
        SELECT id, name, surname, speciality, license_number
        FROM doctors
        WHERE id = $1
    """
    try:
        async with db_pool.acquire() as conn:
            doctor = await conn.fetchrow(query, id)

        if doctor:
            return Doctor(**dict(doctor))
        else:
            raise HTTPException(404, "Doctor not found")
    except Exception as e:
        logger.error(f"Error retrieving doctor: {e}")
        raise HTTPException(500, "Internal server error retrieving doctor")





@doctor_router.put("/doctors/{id}", response_model=Doctor)
async def update_doctor(
    id: int = Path(..., ge=1),
    update: DoctorUpdate = Body(...),
    db_pool: asyncpg.Pool = Depends(get_postgres)
):
    query = """
        UPDATE doctors
        SET name = COALESCE($1, name),
            surname = COALESCE($2, surname),
            specialty = COALESCE($3, specialty),
            license_number = COALESCE($4, license_number)
        WHERE id = $5
        RETURNING id, name, surname, specialty, license_number
    """
    try:
        async with db_pool.acquire() as conn:
            result = await conn.fetchrow(
                query,
                update.name,
                update.surname,
                update.specialty,
                update.license_number,
                id
            )

        if result:
            return Doctor(**dict(result))
        else:
            raise HTTPException(404, "Doctor not found")
    except Exception as e:
        logger.error(f"Error updating doctor: {e}")
        raise HTTPException(500, "Internal server error updating doctor")





@doctor_router.delete("/doctors/{id}")
async def delete_doctor(
    id: int = Path(..., ge=1),
    db_pool: asyncpg.Pool = Depends(get_postgres)
):
    query = "DELETE FROM doctors WHERE id = $1 RETURNING id"
    try:
        async with db_pool.acquire() as conn:
            result = await conn.fetchrow(query, id)

        if result:
            return {"message": "Doctor deleted successfully"}
        else:
            raise HTTPException(404, "Doctor not found")
    except Exception as e:
        logger.error(f"Error deleting doctor: {e}")
        raise HTTPException(500, "Internal server error deleting doctor")

@doctor_router.post("/uploadfile/")
async def create_upload_file(file : UploadFile = File(...)):
    try:
        content = await file.read()


        content_type = file.content_type or "application/octet-stream"


        s3.put_object(
            Bucket=BUCKET,
            Key=file.filename,
            Body=content,
            ContentType=content_type
        )

        # URL pública del archivo
        url = f"https://s3.filebase.com/{BUCKET}/{file.filename}"

        return {
            "filename": file.filename,
            "url": url
        }

    except NoCredentialsError:
        raise HTTPException(status_code=500, detail="Credenciales de Filebase incorrectas")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@doctor_router.post("/uploadfiles/")
async def create_upload_file(token: Annotated[str, Depends(oauth2_scheme)], files: List[UploadFile] = File(...)):
    user = get_user_from_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")

    uploaded_files = []
    for file in files:
        try:
            content = await file.read()

            content_type = file.content_type or "application/octet-stream"

            s3.put_object(
                Bucket=BUCKET,
                Key=file.filename,
                Body=content,
                ContentType=content_type
            )

            # URL pública del archivo
            url = f"https://s3.filebase.com/{BUCKET}/{file.filename}"

            uploaded_files.append({
                "filename": file.filename,
                "url": url
            })

        except NoCredentialsError:
            raise HTTPException(status_code=500, detail="Credenciales de Filebase incorrectas")

        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    return uploaded_files