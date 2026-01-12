from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import os
import uuid
from pathlib import Path

from database import get_db, Visual

router = APIRouter()

VISUALS_DIR = Path("uploads/visuals")
VISUALS_DIR.mkdir(parents=True, exist_ok=True)

class VisualCreate(BaseModel):
    title: str
    subtitle: Optional[str] = None
    description: Optional[str] = None

class VisualUpdate(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class VisualResponse(BaseModel):
    id: int
    title: str
    subtitle: Optional[str]
    description: Optional[str]
    status: str
    image_path: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

@router.post("/", response_model=VisualResponse)
async def create_visual(data: VisualCreate, db: Session = Depends(get_db)):
    """Créer un nouveau visuel (draft)"""
    visual = Visual(
        title=data.title,
        subtitle=data.subtitle,
        description=data.description,
        status="draft"
    )
    db.add(visual)
    db.commit()
    db.refresh(visual)
    return visual

@router.get("/", response_model=List[VisualResponse])
async def get_visuals(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Récupérer la liste des visuels"""
    query = db.query(Visual)
    
    if status:
        query = query.filter(Visual.status == status)
    
    visuals = query.order_by(Visual.created_at.desc()).offset(skip).limit(limit).all()
    return visuals

@router.get("/{visual_id}", response_model=VisualResponse)
async def get_visual(visual_id: int, db: Session = Depends(get_db)):
    """Récupérer un visuel spécifique"""
    visual = db.query(Visual).filter(Visual.id == visual_id).first()
    if not visual:
        raise HTTPException(status_code=404, detail="Visual not found")
    return visual

@router.patch("/{visual_id}", response_model=VisualResponse)
async def update_visual(visual_id: int, data: VisualUpdate, db: Session = Depends(get_db)):
    """Mettre à jour un visuel"""
    visual = db.query(Visual).filter(Visual.id == visual_id).first()
    if not visual:
        raise HTTPException(status_code=404, detail="Visual not found")
    
    if data.title is not None:
        visual.title = data.title
    if data.subtitle is not None:
        visual.subtitle = data.subtitle
    if data.description is not None:
        visual.description = data.description
    if data.status is not None:
        visual.status = data.status
    
    visual.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(visual)
    return visual

@router.post("/{visual_id}/approve")
async def approve_visual(visual_id: int, db: Session = Depends(get_db)):
    """Approuver un visuel (passe le statut à 'approved')"""
    visual = db.query(Visual).filter(Visual.id == visual_id).first()
    if not visual:
        raise HTTPException(status_code=404, detail="Visual not found")
    
    visual.status = "approved"
    visual.updated_at = datetime.utcnow()
    db.commit()
    return {"message": "Visual approved", "visual_id": visual_id}

@router.post("/{visual_id}/generate")
async def generate_visual(visual_id: int, db: Session = Depends(get_db)):
    """Générer le visuel final après approbation"""
    visual = db.query(Visual).filter(Visual.id == visual_id).first()
    if not visual:
        raise HTTPException(status_code=404, detail="Visual not found")
    
    if visual.status != "approved":
        raise HTTPException(status_code=400, detail="Visual must be approved before generation")
    
    # TODO: Intégrer avec une API de génération d'images (DALL-E, Midjourney, etc.)
    # Pour l'instant, on crée juste un placeholder
    image_filename = f"visual_{visual_id}_{uuid.uuid4().hex[:8]}.png"
    image_path = VISUALS_DIR / image_filename
    
    # Créer une image simple avec PIL
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        img = Image.new('RGB', (1200, 630), color='white')
        draw = ImageDraw.Draw(img)
        
        # Titre
        try:
            font_title = ImageFont.truetype("arial.ttf", 60)
        except:
            font_title = ImageFont.load_default()
        
        draw.text((50, 200), visual.title, fill='black', font=font_title)
        
        # Sous-titre
        if visual.subtitle:
            try:
                font_subtitle = ImageFont.truetype("arial.ttf", 40)
            except:
                font_subtitle = ImageFont.load_default()
            draw.text((50, 300), visual.subtitle, fill='gray', font=font_subtitle)
        
        img.save(image_path)
        
        visual.image_path = str(image_path)
        visual.status = "generated"
        visual.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            "message": "Visual generated successfully",
            "image_path": str(image_path),
            "visual_id": visual_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating visual: {str(e)}")

