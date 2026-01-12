from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta
import logging

from database import get_db, Report, Client, Lead

router = APIRouter()
logger = logging.getLogger(__name__)

class ReportResponse(BaseModel):
    id: int
    client_id: int
    period_start: datetime
    period_end: datetime
    total_leads: int
    total_budget: float
    average_quality: float
    registrations: int
    cost_per_lead: float
    alerts: List[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class AlertConfig(BaseModel):
    budget_threshold_percent: float = 10.0  # % de variation pour alerter
    quality_threshold: float = 0.1  # Baisse de qualité minimale pour alerter

def calculate_quality_score(lead: Lead) -> float:
    """Calculer un score de qualité pour un lead"""
    score = 0.0
    
    # Points pour présence de données
    if lead.name:
        score += 0.2
    if lead.email:
        score += 0.3
    if lead.phone:
        score += 0.3
    if lead.message and len(lead.message) > 10:
        score += 0.2
    
    return min(score, 1.0)

def generate_report(client_id: int, period_start: datetime, period_end: datetime, db: Session) -> Report:
    """Générer un rapport pour un client sur une période"""
    # Récupérer les leads de la période
    leads = db.query(Lead).filter(
        and_(
            Lead.client_id == client_id,
            Lead.created_at >= period_start,
            Lead.created_at <= period_end
        )
    ).all()
    
    # Calculer les métriques
    total_leads = len(leads)
    total_budget = sum(lead.form_data.get("cost", 0) if lead.form_data else 0 for lead in leads)
    
    # Calculer les scores de qualité
    quality_scores = []
    for lead in leads:
        if lead.quality_score == 0:
            lead.quality_score = calculate_quality_score(lead)
        quality_scores.append(lead.quality_score)
    
    average_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0.0
    
    # Compter les inscriptions (leads avec email valide)
    registrations = sum(1 for lead in leads if lead.email and "@" in lead.email)
    
    cost_per_lead = total_budget / total_leads if total_leads > 0 else 0.0
    
    # Générer les alertes
    alerts = []
    
    # Comparer avec la période précédente
    prev_period_start = period_start - (period_end - period_start)
    prev_period_end = period_start
    
    prev_leads = db.query(Lead).filter(
        and_(
            Lead.client_id == client_id,
            Lead.created_at >= prev_period_start,
            Lead.created_at < prev_period_end
        )
    ).all()
    
    if prev_leads:
        prev_budget = sum(lead.form_data.get("cost", 0) if lead.form_data else 0 for lead in prev_leads)
        prev_avg_quality = sum(calculate_quality_score(lead) for lead in prev_leads) / len(prev_leads) if prev_leads else 0.0
        
        # Alerte budget
        if prev_budget > 0:
            budget_change = ((total_budget - prev_budget) / prev_budget) * 100
            if abs(budget_change) >= 10.0:
                if budget_change > 0:
                    alerts.append(f"⚠️ Augmentation du budget de {abs(budget_change):.1f}%")
                else:
                    alerts.append(f"⚠️ Diminution du budget de {abs(budget_change):.1f}%")
        
        # Alerte qualité
        quality_change = average_quality - prev_avg_quality
        if quality_change < -0.1:
            alerts.append(f"⚠️ Baisse de la qualité des leads de {abs(quality_change):.2f}")
    
    # Créer le rapport
    report = Report(
        client_id=client_id,
        period_start=period_start,
        period_end=period_end,
        total_leads=total_leads,
        total_budget=total_budget,
        average_quality=average_quality,
        registrations=registrations,
        cost_per_lead=cost_per_lead,
        alerts=alerts
    )
    
    db.add(report)
    db.commit()
    db.refresh(report)
    
    return report

@router.post("/generate", response_model=ReportResponse)
async def create_report(
    client_id: int,
    period_start: Optional[datetime] = None,
    period_end: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """Générer un rapport pour un client"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Par défaut, dernière semaine
    if not period_end:
        period_end = datetime.utcnow()
    if not period_start:
        period_start = period_end - timedelta(days=7)
    
    report = generate_report(client_id, period_start, period_end, db)
    return report

@router.get("/", response_model=List[ReportResponse])
async def get_reports(
    client_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Récupérer la liste des rapports"""
    query = db.query(Report)
    
    if client_id:
        query = query.filter(Report.client_id == client_id)
    
    reports = query.order_by(desc(Report.created_at)).offset(skip).limit(limit).all()
    return reports

@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(report_id: int, db: Session = Depends(get_db)):
    """Récupérer un rapport spécifique"""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report

@router.post("/weekly/all")
async def generate_weekly_reports_all(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Générer les rapports hebdomadaires pour tous les clients"""
    clients = db.query(Client).all()
    
    period_end = datetime.utcnow()
    period_start = period_end - timedelta(days=7)
    
    for client in clients:
        background_tasks.add_task(generate_report, client.id, period_start, period_end, db)
    
    return {"message": f"Generating weekly reports for {len(clients)} clients", "status": "queued"}

