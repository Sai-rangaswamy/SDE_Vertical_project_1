from pydantic import BaseModel
from datetime import date
from .models import RoleEnum

class UserCreate(BaseModel):
    name: str
    phone_number: str
    password: str
    role: RoleEnum

class UserResponse(BaseModel):
    id: int
    name: str
    phone_number: str
    role: RoleEnum

    class Config:
        from_attributes = True

class SiteCreate(BaseModel):
    name: str
    latitude: float
    longitude: float
    geofence_radius: int

class SiteResponse(SiteCreate):
    id: int
    corporate_id: int

    class Config:
        from_attributes = True

class ContractCreate(BaseModel):
    site_id: int
    subcontractor_id: int
    status: str

class ContractResponse(ContractCreate):
    id: int

    class Config:
        from_attributes = True

class GigCreate(BaseModel):
    contract_id: int
    title: str
    daily_wage: float
    date: date

class GigResponse(GigCreate):
    id: int

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    phone_number: str | None = None
    role: RoleEnum | None = None

class ClockInRequest(BaseModel):
    gig_id: int
    current_lat: float
    current_lng: float
