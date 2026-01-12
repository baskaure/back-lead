import requests
import os
from dotenv import load_dotenv
import logging
from typing import Optional, Dict, Any

load_dotenv()

logger = logging.getLogger(__name__)

class MetaService:
    def __init__(self):
        self.app_id = os.getenv("META_APP_ID")
        self.app_secret = os.getenv("META_APP_SECRET")
        self.access_token = os.getenv("META_ACCESS_TOKEN")
        self.api_version = "v18.0"
        self.base_url = f"https://graph.facebook.com/{self.api_version}"
    
    def verify_webhook(self, mode: str, token: str, challenge: str) -> Optional[str]:
        """
        Vérifier le webhook Meta
        
        Args:
            mode: Mode de vérification
            token: Token de vérification
            challenge: Challenge à retourner
        
        Returns:
            Challenge si vérification réussie, None sinon
        """
        verify_token = os.getenv("META_WEBHOOK_VERIFY_TOKEN")
        
        if mode == "subscribe" and token == verify_token:
            logger.info("Webhook verified successfully")
            return challenge
        return None
    
    def get_form_data(self, form_id: str) -> Optional[Dict[str, Any]]:
        """
        Récupérer les données d'un formulaire Meta
        
        Args:
            form_id: ID du formulaire Meta
        
        Returns:
            Données du formulaire ou None
        """
        try:
            url = f"{self.base_url}/{form_id}"
            params = {
                "access_token": self.access_token,
                "fields": "id,name,questions,leads"
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching form data for {form_id}: {e}")
            return None
    
    def get_lead_data(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Récupérer les données d'un lead spécifique
        
        Args:
            lead_id: ID du lead Meta
        
        Returns:
            Données du lead ou None
        """
        try:
            url = f"{self.base_url}/{lead_id}"
            params = {
                "access_token": self.access_token,
                "fields": "id,created_time,field_data"
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching lead data for {lead_id}: {e}")
            return None
    
    def parse_lead_fields(self, field_data: list) -> Dict[str, Any]:
        """
        Parser les champs d'un lead Meta en dictionnaire
        
        Args:
            field_data: Liste des champs du lead
        
        Returns:
            Dictionnaire avec les valeurs parsées
        """
        parsed = {}
        for field in field_data:
            name = field.get("name", "").lower()
            values = field.get("values", [])
            if values:
                parsed[name] = values[0] if len(values) == 1 else values
        
        # Mapping des champs communs
        result = {
            "name": parsed.get("full_name") or parsed.get("name") or "",
            "email": parsed.get("email") or "",
            "phone": parsed.get("phone_number") or parsed.get("phone") or "",
            "message": parsed.get("message") or parsed.get("comments") or "",
            "raw_data": parsed
        }
        
        return result

