import os
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean, DateTime, JSON, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./metropoli_uniformes.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class DorsalAsignado(Base):
    __tablename__ = "dorsales_asignados"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(4), nullable=False, index=True)  # "00", "0", "1".."99"
    rama = Column(String(20), nullable=False)               # "Masculino" | "Femenino"
    categoria = Column(String(30), nullable=False)          # "Babybasket", "U8", ..., "U21"
    jugador_nombre = Column(String(120), nullable=False)
    jugador_codigo = Column(String(40), nullable=True)      # Ej. correo o teléfono para validar mismo jugador
    activo = Column(Boolean, default=True)
    creado_en = Column(DateTime, default=datetime.utcnow)


class Pedido(Base):
    __tablename__ = "pedidos"

    id = Column(Integer, primary_key=True, index=True)
    codigo_pedido = Column(String(20), unique=True, index=True)
    comprador_nombre = Column(String(120), nullable=False)
    comprador_telefono = Column(String(40), nullable=False)
    comprador_email = Column(String(120), nullable=True)
    items = Column(JSON, nullable=False)                    # Lista de prendas configuradas
    estado = Column(String(40), default="Recibido")         # Recibido -> Confirmado -> En producción -> Listo en academia -> Entregado
    notas = Column(Text, nullable=True)
    creado_en = Column(DateTime, default=datetime.utcnow)


class ConfigDisplay(Base):
    __tablename__ = "config_display"

    id = Column(Integer, primary_key=True)
    num_top_pct = Column(Integer, default=38)     # Posición vertical % del dorsal en espalda
    num_size_px = Column(Integer, default=56)     # Tamaño de fuente del dorsal
    nom_top_pct = Column(Integer, default=24)     # Posición vertical % del nombre en espalda
    nom_size_px = Column(Integer, default=20)     # Tamaño de fuente del nombre


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if not db.query(ConfigDisplay).first():
        db.add(ConfigDisplay())
        db.commit()
    db.close()
