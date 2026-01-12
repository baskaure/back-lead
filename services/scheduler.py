import schedule
import time
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database import SessionLocal, Client
from routers.reports import generate_report

logger = logging.getLogger(__name__)

def run_weekly_reports():
    """Générer les rapports hebdomadaires pour tous les clients"""
    db = SessionLocal()
    try:
        clients = db.query(Client).all()
        period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=7)
        
        for client in clients:
            try:
                generate_report(client.id, period_start, period_end, db)
                logger.info(f"Weekly report generated for client {client.id}")
            except Exception as e:
                logger.error(f"Error generating report for client {client.id}: {e}")
    finally:
        db.close()

def start_scheduler():
    """Démarrer le planificateur de tâches"""
    # Planifier les rapports hebdomadaires (chaque lundi à 9h)
    schedule.every().monday.at("09:00").do(run_weekly_reports)
    
    logger.info("Scheduler started - Weekly reports scheduled for Mondays at 9:00 AM")
    
    # Boucle d'exécution
    while True:
        schedule.run_pending()
        time.sleep(60)  # Vérifier toutes les minutes

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    start_scheduler()

