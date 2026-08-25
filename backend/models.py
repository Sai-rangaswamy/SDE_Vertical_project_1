from sqlalchemy import Column, Integer, String, Enum, Float, ForeignKey, Date, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from .database import Base

class RoleEnum(str, enum.Enum):
    CORPORATE = "CORPORATE"
    SUBCONTRACTOR = "SUBCONTRACTOR"
    WORKER = "WORKER"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    phone_number = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(RoleEnum), nullable=False)

    sites = relationship("Site", back_populates="corporate", foreign_keys="[Site.corporate_id]")
    contracts = relationship("Contract", back_populates="subcontractor", foreign_keys="[Contract.subcontractor_id]")

class Site(Base):
    __tablename__ = "sites"
    id = Column(Integer, primary_key=True, index=True)
    corporate_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String, index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    geofence_radius = Column(Integer, nullable=False)

    corporate = relationship("User", back_populates="sites", foreign_keys=[corporate_id])
    contracts = relationship("Contract", back_populates="site")

class Contract(Base):
    __tablename__ = "contracts"
    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("sites.id"))
    subcontractor_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String, nullable=False)

    site = relationship("Site", back_populates="contracts")
    subcontractor = relationship("User", back_populates="contracts", foreign_keys=[subcontractor_id])
    gigs = relationship("Gig", back_populates="contract")

class Gig(Base):
    __tablename__ = "gigs"
    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"))
    title = Column(String, nullable=False)
    daily_wage = Column(Float, nullable=False)
    date = Column(Date, nullable=False)

    contract = relationship("Contract", back_populates="gigs")

class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True, index=True)
    worker_id = Column(Integer, ForeignKey("users.id"))
    gig_id = Column(Integer, ForeignKey("gigs.id"))
    clock_in_time = Column(DateTime, default=func.now())
    recorded_lat = Column(Float, nullable=False)
    recorded_lng = Column(Float, nullable=False)
    status = Column(String, nullable=False) # 'SUCCESS' or 'OUT_OF_BOUNDS'
