from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from database import get_db, BoussoleItem

router = APIRouter()

class BoussoleItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    position_x: float = 0.0
    position_y: float = 0.0
    color: str = "#3B82F6"
    size: int = 100

class BoussoleItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    color: Optional[str] = None
    size: Optional[int] = None

class BoussoleItemResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    category: Optional[str]
    position_x: float
    position_y: float
    color: str
    size: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

@router.post("/", response_model=BoussoleItemResponse)
async def create_item(data: BoussoleItemCreate, db: Session = Depends(get_db)):
    """Créer un nouvel élément dans la boussole"""
    item = BoussoleItem(
        title=data.title,
        description=data.description,
        category=data.category,
        position_x=data.position_x,
        position_y=data.position_y,
        color=data.color,
        size=data.size
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@router.get("/", response_model=List[BoussoleItemResponse])
async def get_items(
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Récupérer tous les éléments de la boussole"""
    query = db.query(BoussoleItem)
    
    if category:
        query = query.filter(BoussoleItem.category == category)
    
    items = query.order_by(BoussoleItem.created_at.desc()).all()
    return items

@router.get("/{item_id}", response_model=BoussoleItemResponse)
async def get_item(item_id: int, db: Session = Depends(get_db)):
    """Récupérer un élément spécifique"""
    item = db.query(BoussoleItem).filter(BoussoleItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@router.patch("/{item_id}", response_model=BoussoleItemResponse)
async def update_item(item_id: int, data: BoussoleItemUpdate, db: Session = Depends(get_db)):
    """Mettre à jour un élément"""
    item = db.query(BoussoleItem).filter(BoussoleItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    if data.title is not None:
        item.title = data.title
    if data.description is not None:
        item.description = data.description
    if data.category is not None:
        item.category = data.category
    if data.position_x is not None:
        item.position_x = data.position_x
    if data.position_y is not None:
        item.position_y = data.position_y
    if data.color is not None:
        item.color = data.color
    if data.size is not None:
        item.size = data.size
    
    item.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    return item

@router.delete("/{item_id}")
async def delete_item(item_id: int, db: Session = Depends(get_db)):
    """Supprimer un élément"""
    item = db.query(BoussoleItem).filter(BoussoleItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db.delete(item)
    db.commit()
    return {"message": "Item deleted successfully"}

