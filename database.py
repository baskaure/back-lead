from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./automatisation.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class Client(Base):
    __tablename__ = "clients"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String)
    phone = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    leads = relationship("Lead", back_populates="client")
    reports = relationship("Report", back_populates="client")

class Lead(Base):
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    meta_form_id = Column(String, unique=True, index=True)
    name = Column(String)
    email = Column(String)
    phone = Column(String, nullable=False, index=True)
    message = Column(Text)
    form_data = Column(JSON)
    quality_score = Column(Float, default=0.0)
    sms_sent = Column(Boolean, default=False)
    whatsapp_sent = Column(Boolean, default=False)
    sms_sent_at = Column(DateTime)
    whatsapp_sent_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    client = relationship("Client", back_populates="leads")

class Report(Base):
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    total_leads = Column(Integer, default=0)
    total_budget = Column(Float, default=0.0)
    average_quality = Column(Float, default=0.0)
    registrations = Column(Integer, default=0)
    cost_per_lead = Column(Float, default=0.0)
    alerts = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    client = relationship("Client", back_populates="reports")

class Visual(Base):
    __tablename__ = "visuals"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    subtitle = Column(String)
    description = Column(Text)
    status = Column(String, default="draft")  # draft, approved, generated
    image_path = Column(String)
    extra_data = Column(JSON)  # Renamed from metadata (reserved by SQLAlchemy)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class BoussoleItem(Base):
    __tablename__ = "boussole_items"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    category = Column(String)
    position_x = Column(Float, default=0.0)
    position_y = Column(Float, default=0.0)
    color = Column(String, default="#3B82F6")
    size = Column(Integer, default=100)
    extra_data = Column(JSON)  # Renamed from metadata (reserved by SQLAlchemy)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

