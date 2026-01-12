from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from database import get_db, Lead, Client

router = APIRouter()

class LeadResponse(BaseModel):
    id: int
    client_id: int
    name: Optional[str]
    email: Optional[str]
    phone: str
    message: Optional[str]
    quality_score: float
    sms_sent: bool
    whatsapp_sent: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[LeadResponse])
async def get_leads(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    client_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Récupérer la liste des leads"""
    query = db.query(Lead)
    
    if client_id:
        query = query.filter(Lead.client_id == client_id)
    
    leads = query.order_by(desc(Lead.created_at)).offset(skip).limit(limit).all()
    return leads

@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(lead_id: int, db: Session = Depends(get_db)):
    """Récupérer un lead spécifique"""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead

@router.get("/stats/summary")
async def get_leads_summary(
    client_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Récupérer un résumé des leads"""
    query = db.query(Lead)
    
    if client_id:
        query = query.filter(Lead.client_id == client_id)
    
    total = query.count()
    sms_sent = query.filter(Lead.sms_sent == True).count()
    whatsapp_sent = query.filter(Lead.whatsapp_sent == True).count()
    avg_quality = db.query(func.avg(Lead.quality_score)).scalar() or 0.0
    
    return {
        "total": total,
        "sms_sent": sms_sent,
        "whatsapp_sent": whatsapp_sent,
        "average_quality": round(avg_quality, 2)
    }

