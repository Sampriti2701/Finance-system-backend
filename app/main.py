import logging
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import List, Optional

from . import models, schemas, crud, auth, database
from .database import engine, get_db
from .services import analytics, export, csv_import
from .core.config import settings

# Create all database tables on startup
models.Base.metadata.create_all(bind=engine)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Finance Tracker API",
    description=(
        "A robust backend for tracking personal finances.\n\n"
        "**Roles:**\n"
        "- `admin` — Full access: Create, Read, Update, Delete, Export\n"
        "- `analyst` — Read + Filter + Analytics + Export\n"
        "- `viewer` — Read only\n\n"
        "Use `/auth/register` to create a user, then `/auth/login` to get your token."
    ),
    version="1.1.0"
)


@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"→ {request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"← {response.status_code}")
    return response


# ─────────────────────────────────────────────
#  AUTH ENDPOINTS
# ─────────────────────────────────────────────

@app.post("/auth/register", response_model=schemas.User, tags=["Authentication"], summary="Register a new user")
async def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new user. Roles: viewer, analyst, admin."""
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already taken")
    return crud.create_user(db=db, user=user)


@app.post("/auth/login", response_model=schemas.Token, tags=["Authentication"], summary="Login and get JWT token")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login with username/password to receive a Bearer token."""
    user = crud.get_user_by_username(db, username=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = auth.create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}


# ─────────────────────────────────────────────
#  TRANSACTION ENDPOINTS
# ─────────────────────────────────────────────

@app.post("/transactions/", response_model=schemas.Transaction, tags=["Transactions"], summary="Create a transaction (Admin only)")
async def create_transaction(
    transaction: schemas.TransactionCreate,
    current_user: models.User = Depends(auth.check_role([models.UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Create a new income or expense record. **Admin only.**"""
    return crud.create_transaction(db=db, transaction=transaction, user_id=current_user.id)


@app.get("/transactions/", response_model=List[schemas.Transaction], tags=["Transactions"], summary="List transactions with optional filters")
async def read_transactions(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    tx_type: Optional[schemas.TransactionType] = None,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """
    List transactions. Admins & Analysts see all records; Viewers see only their own.
    
    **Filters:** `category`, `tx_type` (income/expense), `skip`, `limit`
    """
    user_id = current_user.id if current_user.role == models.UserRole.VIEWER else None
    return crud.get_transactions(db, user_id=user_id, skip=skip, limit=limit,
                                  category=category, tx_type=tx_type)


@app.get("/transactions/export/csv", tags=["Transactions"], summary="Export transactions as CSV")
async def export_transactions_csv(
    current_user: models.User = Depends(auth.check_role([models.UserRole.ADMIN, models.UserRole.ANALYST])),
    db: Session = Depends(get_db)
):
    """Download all accessible transactions as a CSV file. **Admin/Analyst only.**"""
    user_id = None
    transactions = crud.get_transactions(db, user_id=user_id)
    csv_data = export.transactions_to_csv(transactions)
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=financial_report.csv"}
    )


@app.post("/transactions/import/csv", tags=["Transactions"], summary="Import transactions from CSV (Admin only)")
async def import_transactions_csv(
    file: UploadFile = File(...),
    current_user: models.User = Depends(auth.check_role([models.UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    """Upload a CSV file to mass-import transactions. **Admin only.**"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    
    content = await file.read()
    try:
        decoded_str = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Invalid file encoding. Please upload a UTF-8 CSV.")
        
    result = csv_import.import_transactions_from_csv(db, decoded_str, user_id=current_user.id)
    return result


@app.get("/transactions/{transaction_id}", response_model=schemas.Transaction, tags=["Transactions"], summary="Get a single transaction")
async def read_transaction(
    transaction_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    db_tx = crud.get_transaction(db, transaction_id=transaction_id)
    if db_tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if current_user.role == models.UserRole.VIEWER and db_tx.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this transaction")
    return db_tx


@app.put("/transactions/{transaction_id}", response_model=schemas.Transaction, tags=["Transactions"], summary="Update a transaction (Admin only)")
async def update_transaction(
    transaction_id: int,
    transaction: schemas.TransactionUpdate,
    current_user: models.User = Depends(auth.check_role([models.UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    updated_tx = crud.update_transaction(db, transaction_id=transaction_id, transaction=transaction)
    if updated_tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return updated_tx


@app.delete("/transactions/{transaction_id}", tags=["Transactions"], summary="Delete a transaction (Admin only)")
async def delete_transaction(
    transaction_id: int,
    current_user: models.User = Depends(auth.check_role([models.UserRole.ADMIN])),
    db: Session = Depends(get_db)
):
    if not crud.delete_transaction(db, transaction_id=transaction_id):
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"detail": "Transaction deleted successfully"}


# ─────────────────────────────────────────────
#  ANALYTICS ENDPOINTS
# ─────────────────────────────────────────────

@app.get("/analytics/summary", response_model=schemas.FinancialSummary, tags=["Analytics"], summary="Get financial summary")
async def get_financial_summary(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns a full financial summary:
    - Total income & expenses
    - Current balance
    - Category-wise breakdown
    
    Admins & Analysts see summary of all records; Viewers see summary of their own.
    """
    user_id = current_user.id if current_user.role == models.UserRole.VIEWER else None
    return analytics.generate_summary(db, user_id=user_id)


# ─────────────────────────────────────────────
#  HEALTH CHECK
# ─────────────────────────────────────────────

@app.get("/", tags=["Health"], summary="API health check")
def root():
    return {"message": "Finance Tracker API v1.1.0 is running. Visit /docs for full documentation."}
