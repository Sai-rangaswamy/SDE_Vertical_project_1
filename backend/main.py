from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from datetime import timedelta

from . import models, schemas, auth, utils
from .database import engine, get_db, Base

app = FastAPI(title="SDE Project Backend API")

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        # Create tables
        await conn.run_sync(Base.metadata.create_all)

@app.post("/users/", response_model=schemas.UserResponse)
async def create_user(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    # Check if user exists
    result = await db.execute(select(models.User).where(models.User.phone_number == user.phone_number))
    db_user = result.scalars().first()
    if db_user:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    new_user = models.User(
        name=user.name,
        phone_number=user.phone_number,
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@app.post("/token", response_model=schemas.Token)
async def login_for_access_token(
    user_credentials: schemas.UserCreate, # In a real app, use OAuth2PasswordRequestForm
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(models.User).where(models.User.phone_number == user_credentials.phone_number))
    user = result.scalars().first()
    if not user or not auth.verify_password(user_credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect phone number or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.phone_number, "role": user.role.value}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/sites/", response_model=schemas.SiteResponse)
async def create_site(
    site: schemas.SiteCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.role != models.RoleEnum.CORPORATE:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    new_site = models.Site(
        corporate_id=current_user.id,
        name=site.name,
        latitude=site.latitude,
        longitude=site.longitude,
        geofence_radius=site.geofence_radius
    )
    db.add(new_site)
    await db.commit()
    await db.refresh(new_site)
    return new_site

@app.post("/attendance/clock-in")
async def clock_in(
    request: schemas.ClockInRequest,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.role != models.RoleEnum.WORKER:
        raise HTTPException(status_code=403, detail="Only workers can clock in")

    result = await db.execute(
        select(models.Gig)
        .options(joinedload(models.Gig.contract).joinedload(models.Contract.site))
        .where(models.Gig.id == request.gig_id)
    )
    gig = result.scalars().first()

    if not gig:
        raise HTTPException(status_code=404, detail="Gig not found")

    site = gig.contract.site

    distance = utils.calculate_haversine_distance(
        request.current_lat, request.current_lng,
        site.latitude, site.longitude
    )

    if distance <= site.geofence_radius:
        status = "SUCCESS"
        message = "Successfully clocked in"
    else:
        status = "OUT_OF_BOUNDS"
        message = "You are not within the site geofence"

    attendance = models.Attendance(
        worker_id=current_user.id,
        gig_id=gig.id,
        recorded_lat=request.current_lat,
        recorded_lng=request.current_lng,
        status=status
    )
    db.add(attendance)
    await db.commit()
    await db.refresh(attendance)

    if status == "OUT_OF_BOUNDS":
        raise HTTPException(status_code=400, detail=message)

    return {"message": message, "attendance_id": attendance.id}
