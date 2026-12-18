from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas as s
from app.db import get_db
from app.services import pages

router = APIRouter(tags=["pages"])


@router.get("/spaces/{space_id}/pages", response_model=list[s.PageOut])
def list_pages(space_id: int, status: s.Status | None = None, db: Session = Depends(get_db)):
    return pages.list_by_space(db, space_id, status)


@router.post("/pages", response_model=s.PageOut, status_code=201)
def create_page(data: s.PageCreate, db: Session = Depends(get_db)):
    return pages.create(db, data)


@router.get("/pages/{page_id}", response_model=s.PageOut)
def get_page(page_id: int, db: Session = Depends(get_db)):
    return pages.get(db, page_id)


@router.patch("/pages/{page_id}/status", response_model=s.PageOut)
def change_status(page_id: int, data: s.StatusUpdate, db: Session = Depends(get_db)):
    return pages.change_status(db, page_id, data.status)
