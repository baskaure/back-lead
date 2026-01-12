from fastapi import APIRouter, Request, HTTPException, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import logging

from database import get_db, Lead, Client
from services.meta_service import MetaService
from services.twilio_service import TwilioService

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize services (will handle missing credentials gracefully)
try:
    meta_service = MetaService()
except Exception as e:
    logger.warning(f"MetaService initialization failed: {e}")
    meta_service = None

try:
    twilio_service = TwilioService()
except Exception as e:
    logger.warning(f"TwilioService initialization failed: {e}")
    twilio_service = None

class WebhookVerification(BaseModel):
    hub_mode: str
    hub_verify_token: str
    hub_challenge: str

class WebhookEntry(BaseModel):
    id: str
    time: int
    changes: list

class WebhookData(BaseModel):
    object: str
    entry: list[WebhookEntry]

def get_default_message(name: str = "") -> str:
    """Message par défaut pour les nouveaux leads"""
    if name:
        return f"Bonjour {name} ! Merci pour votre intérêt. Nous vous contacterons très prochainement. À bientôt !"
    return "Bonjour ! Merci pour votre intérêt. Nous vous contacterons très prochainement. À bientôt !"

async def process_lead(lead_id: str, form_id: str, db: Session):
    """Traiter un nouveau lead : récupérer les données et envoyer SMS/WhatsApp"""
    try:
        if not meta_service:
            logger.error("MetaService not initialized")
            return
        
        # Récupérer les données du lead depuis Meta
        lead_data = meta_service.get_lead_data(lead_id)
        if not lead_data:
            logger.error(f"Could not fetch lead data for {lead_id}")
            return
        
        # Parser les champs
        field_data = lead_data.get("field_data", [])
        parsed_data = meta_service.parse_lead_fields(field_data)
        
        phone = parsed_data.get("phone", "")
        if not phone:
            logger.warning(f"No phone number found for lead {lead_id}")
            return
        
        # Nettoyer le numéro de téléphone
        phone = phone.replace(" ", "").replace("-", "").replace(".", "")
        
        # Vérifier si le lead existe déjà
        existing_lead = db.query(Lead).filter(Lead.meta_form_id == lead_id).first()
        if existing_lead:
            logger.info(f"Lead {lead_id} already exists, skipping")
            return
        
        # Créer ou récupérer le client (pour l'instant, on crée un client par défaut)
        # TODO: Associer le lead au bon client selon le formulaire
        client = db.query(Client).first()
        if not client:
            client = Client(name="Client par défaut", email="default@example.com")
            db.add(client)
            db.commit()
            db.refresh(client)
        
        # Créer le lead dans la base de données
        lead = Lead(
            client_id=client.id,
            meta_form_id=lead_id,
            name=parsed_data.get("name", ""),
            email=parsed_data.get("email", ""),
            phone=phone,
            message=parsed_data.get("message", ""),
            form_data=parsed_data.get("raw_data", {})
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)
        
        # Envoyer SMS et WhatsApp
        if not twilio_service:
            logger.warning("TwilioService not initialized, skipping SMS/WhatsApp")
            result = {"sms": {"success": False}, "whatsapp": {"success": False}}
        else:
            message = get_default_message(parsed_data.get("name", ""))
            result = twilio_service.send_both(phone, message)
        
        # Mettre à jour le lead avec les résultats
        if result.get("sms", {}).get("success"):
            lead.sms_sent = True
            lead.sms_sent_at = datetime.utcnow()
        
        if result.get("whatsapp", {}).get("success"):
            lead.whatsapp_sent = True
            lead.whatsapp_sent_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"Lead {lead_id} processed successfully. SMS: {result.get('sms', {}).get('success')}, WhatsApp: {result.get('whatsapp', {}).get('success')}")
        
    except Exception as e:
        logger.error(f"Error processing lead {lead_id}: {e}", exc_info=True)

@router.get("/meta")
async def verify_webhook(request: Request):
    """Vérification du webhook Meta"""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    
    if not all([mode, token, challenge]):
        raise HTTPException(status_code=400, detail="Missing parameters")
    
    verified_challenge = meta_service.verify_webhook(mode, token, challenge)
    if verified_challenge:
        return int(verified_challenge)
    else:
        raise HTTPException(status_code=403, detail="Verification failed")

@router.post("/meta")
async def handle_webhook(request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Gérer les webhooks Meta pour les nouveaux leads"""
    try:
        data = await request.json()
        
        if data.get("object") != "page":
            return {"status": "ignored"}
        
        entries = data.get("entry", [])
        
        for entry in entries:
            changes = entry.get("changes", [])
            for change in changes:
                if change.get("field") == "leadgen":
                    value = change.get("value", {})
                    lead_id = value.get("leadgen_id")
                    form_id = value.get("form_id")
                    
                    if lead_id:
                        # Traiter le lead en arrière-plan
                        background_tasks.add_task(process_lead, lead_id, form_id, db)
                        logger.info(f"Queued lead {lead_id} for processing")
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Error handling webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

