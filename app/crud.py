from sqlalchemy.orm import Session
from . import models, schemas
from .auth import get_password_hash
from typing import Optional
from datetime import datetime

# User CRUD
def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# Transaction CRUD
def create_transaction(db: Session, transaction: schemas.TransactionCreate, user_id: int):
    db_tx = models.Transaction(
        **transaction.model_dump(),
        user_id=user_id
    )
    db.add(db_tx)
    db.commit()
    db.refresh(db_tx)
    return db_tx

def get_transactions(
    db: Session, 
    user_id: Optional[int] = None, 
    skip: int = 0, 
    limit: int = 100,
    category: Optional[str] = None,
    tx_type: Optional[models.TransactionType] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    query = db.query(models.Transaction)
    
    if user_id:
        query = query.filter(models.Transaction.user_id == user_id)
    if category:
        query = query.filter(models.Transaction.category == category)
    if tx_type:
        query = query.filter(models.Transaction.type == tx_type)
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)
        
    return query.offset(skip).limit(limit).all()

def get_transaction(db: Session, transaction_id: int):
    return db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()

def update_transaction(db: Session, transaction_id: int, transaction: schemas.TransactionUpdate):
    db_tx = get_transaction(db, transaction_id)
    if not db_tx:
        return None
    
    update_data = transaction.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_tx, key, value)
    
    db.commit()
    db.refresh(db_tx)
    return db_tx

def delete_transaction(db: Session, transaction_id: int):
    db_tx = get_transaction(db, transaction_id)
    if db_tx:
        db.delete(db_tx)
        db.commit()
        return True
    return False
