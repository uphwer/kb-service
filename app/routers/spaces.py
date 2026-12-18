from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas as s
from app.db import get_db
from app.models import Space
from app.repositories import repo
from app.services import spaces
from app.services.common import get_or_404

router = APIRouter()


@router.get("/users", response_model=list[s.UserOut], tags=["users"])
def list_users(db: Session = Depends(get_db)):
    return repo.list_users(db)


@router.get("/spaces", response_model=list[s.SpaceOut], tags=["spaces"])
def list_spaces(db: Session = Depends(get_db)):
    return repo.list_spaces(db)


@router.post("/spaces", response_model=s.SpaceOut, status_code=201, tags=["spaces"])
def create_space(data: s.SpaceCreate, db: Session = Depends(get_db)):
    return spaces.create(db, data)


@router.get("/spaces/{space_id}", response_model=s.SpaceOut, tags=["spaces"])
def get_space(space_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, Space, space_id)
