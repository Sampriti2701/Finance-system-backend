from sqlalchemy.orm import Session
from sqlalchemy import func
from .. import models, schemas
from typing import Optional

def generate_summary(db: Session, user_id: Optional[int] = None):
    # Base query
    query = db.query(models.Transaction)
    if user_id:
        query = query.filter(models.Transaction.user_id == user_id)
        
    transactions = query.all()
    
    total_income = sum(t.amount for t in transactions if t.type == models.TransactionType.INCOME)
    total_expenses = sum(t.amount for t in transactions if t.type == models.TransactionType.EXPENSE)
    current_balance = total_income - total_expenses
    
    # Category breakdown
    category_breakdown = {}
    for t in transactions:
        category_breakdown[t.category] = category_breakdown.get(t.category, 0) + (t.amount if t.type == models.TransactionType.INCOME else -t.amount)
        
    return schemas.FinancialSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        current_balance=current_balance,
        category_breakdown=category_breakdown,
        count=len(transactions)
    )
