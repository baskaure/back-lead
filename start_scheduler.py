"""
Script pour démarrer le scheduler des rapports hebdomadaires
À exécuter en arrière-plan ou via un service système
"""
import logging
from services.scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

if __name__ == "__main__":
    print("🚀 Démarrage du scheduler des rapports hebdomadaires...")
    start_scheduler()

