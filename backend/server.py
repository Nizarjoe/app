from fastapi import FastAPI, APIRouter, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import hashlib
import jwt
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"

# Auth Models
class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    message: str

class UserModel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    password_hash: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Financial Models
class FinancialRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: str  # "income" or "expense"
    amount: float
    category: str
    description: str
    date: datetime = Field(default_factory=datetime.utcnow)

class FinancialRecordCreate(BaseModel):
    type: str
    amount: float
    category: str
    description: str

class FinancialSummary(BaseModel):
    total_income: float
    total_expense: float
    balance: float
    categories: dict

# Schedule Models
class Schedule(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: str
    date: datetime
    repeat_type: str  # "none", "daily", "weekly"
    is_completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ScheduleCreate(BaseModel):
    title: str
    description: str
    date: datetime
    repeat_type: str = "none"

# Helper Functions
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=30)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        return username
    except jwt.PyJWTError:
        return None

# Auth Endpoints
@api_router.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    # Check if user exists
    user = await db.users.find_one({"username": request.username})
    
    if not user:
        # Create default user if it doesn't exist (for simplicity)
        password_hash = hash_password(request.password)
        user_data = UserModel(username=request.username, password_hash=password_hash)
        await db.users.insert_one(user_data.dict())
        
        # Create token
        access_token = create_access_token(data={"sub": request.username})
        return LoginResponse(success=True, token=access_token, message="User created and logged in successfully")
    
    # Verify password
    password_hash = hash_password(request.password)
    if user["password_hash"] != password_hash:
        return LoginResponse(success=False, message="Invalid credentials")
    
    # Create token
    access_token = create_access_token(data={"sub": request.username})
    return LoginResponse(success=True, token=access_token, message="Login successful")

@api_router.get("/auth/verify")
async def verify_auth(credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {"valid": True, "username": username}

# Financial Endpoints
@api_router.post("/finance/record", response_model=FinancialRecord)
async def create_financial_record(record: FinancialRecordCreate, credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user
    user = await db.users.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    record_data = record.dict()
    record_data["user_id"] = user["id"]
    financial_record = FinancialRecord(**record_data)
    
    await db.financial_records.insert_one(financial_record.dict())
    return financial_record

@api_router.get("/finance/records", response_model=List[FinancialRecord])
async def get_financial_records(credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user
    user = await db.users.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    records = await db.financial_records.find({"user_id": user["id"]}).to_list(1000)
    return [FinancialRecord(**record) for record in records]

@api_router.get("/finance/summary", response_model=FinancialSummary)
async def get_financial_summary(credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user
    user = await db.users.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    records = await db.financial_records.find({"user_id": user["id"]}).to_list(1000)
    
    total_income = sum(record["amount"] for record in records if record["type"] == "income")
    total_expense = sum(record["amount"] for record in records if record["type"] == "expense")
    
    # Category breakdown
    categories = {}
    for record in records:
        category = record["category"]
        if category not in categories:
            categories[category] = {"income": 0, "expense": 0}
        categories[category][record["type"]] += record["amount"]
    
    return FinancialSummary(
        total_income=total_income,
        total_expense=total_expense,
        balance=total_income - total_expense,
        categories=categories
    )

# Schedule Endpoints
@api_router.post("/schedule", response_model=Schedule)
async def create_schedule(schedule: ScheduleCreate, credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user
    user = await db.users.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    schedule_data = schedule.dict()
    schedule_data["user_id"] = user["id"]
    schedule_obj = Schedule(**schedule_data)
    
    await db.schedules.insert_one(schedule_obj.dict())
    return schedule_obj

@api_router.get("/schedule", response_model=List[Schedule])
async def get_schedules(credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Get user
    user = await db.users.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    schedules = await db.schedules.find({"user_id": user["id"]}).to_list(1000)
    return [Schedule(**schedule) for schedule in schedules]

@api_router.put("/schedule/{schedule_id}/complete")
async def complete_schedule(schedule_id: str, credentials: HTTPAuthorizationCredentials = Depends(security)):
    username = verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    result = await db.schedules.update_one(
        {"id": schedule_id},
        {"$set": {"is_completed": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    return {"success": True}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()