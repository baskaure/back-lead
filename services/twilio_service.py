from twilio.rest import Client as TwilioClient
from twilio.base.exceptions import TwilioRestException
import os
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

class TwilioService:
    def __init__(self):
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        
        if not account_sid or not auth_token:
            logger.warning("TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN not set. Twilio features will be disabled.")
            self.client = None
            self.phone_number = None
            self.whatsapp_number = None
            return
        
        self.client = TwilioClient(account_sid, auth_token)
        self.phone_number = os.getenv("TWILIO_PHONE_NUMBER")
        self.whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER", f"whatsapp:{self.phone_number}")
    
    def send_sms(self, to: str, message: str) -> dict:
        """
        Envoyer un SMS via Twilio
        
        Args:
            to: Numéro de téléphone du destinataire (format: +33123456789)
            message: Message à envoyer
        
        Returns:
            dict: Résultat de l'envoi
        """
        if not self.client:
            return {
                "success": False,
                "error": "Twilio not configured",
                "to": to
            }
        try:
            # Formatage du numéro
            if not to.startswith("+"):
                to = f"+{to}"
            
            message_instance = self.client.messages.create(
                body=message,
                from_=self.phone_number,
                to=to
            )
            
            logger.info(f"SMS sent successfully to {to}: {message_instance.sid}")
            
            return {
                "success": True,
                "message_sid": message_instance.sid,
                "status": message_instance.status,
                "to": to
            }
        except TwilioRestException as e:
            logger.error(f"Error sending SMS to {to}: {e}")
            return {
                "success": False,
                "error": str(e),
                "to": to
            }
    
    def send_whatsapp(self, to: str, message: str) -> dict:
        """
        Envoyer un message WhatsApp via Twilio
        
        Args:
            to: Numéro de téléphone du destinataire (format: +33123456789)
            message: Message à envoyer
        
        Returns:
            dict: Résultat de l'envoi
        """
        if not self.client:
            return {
                "success": False,
                "error": "Twilio not configured",
                "to": to
            }
        try:
            # Formatage du numéro
            if not to.startswith("+"):
                to = f"+{to}"
            
            whatsapp_to = f"whatsapp:{to}"
            
            message_instance = self.client.messages.create(
                body=message,
                from_=self.whatsapp_number,
                to=whatsapp_to
            )
            
            logger.info(f"WhatsApp sent successfully to {to}: {message_instance.sid}")
            
            return {
                "success": True,
                "message_sid": message_instance.sid,
                "status": message_instance.status,
                "to": to
            }
        except TwilioRestException as e:
            logger.error(f"Error sending WhatsApp to {to}: {e}")
            return {
                "success": False,
                "error": str(e),
                "to": to
            }
    
    def send_both(self, to: str, message: str) -> dict:
        """
        Envoyer à la fois SMS et WhatsApp
        
        Args:
            to: Numéro de téléphone du destinataire
            message: Message à envoyer
        
        Returns:
            dict: Résultats des deux envois
        """
        sms_result = self.send_sms(to, message)
        whatsapp_result = self.send_whatsapp(to, message)
        
        return {
            "sms": sms_result,
            "whatsapp": whatsapp_result,
            "both_success": sms_result.get("success") and whatsapp_result.get("success")
        }

