import csv
import io
from sqlalchemy.orm import Session
from .. import models, schemas, crud
from datetime import datetime

def import_transactions_from_csv(db: Session, csv_string: str, user_id: int):
    f = io.StringIO(csv_string)
    reader = csv.DictReader(f)
    
    imported_count = 0
    errors = []
    
    for row_number, row in enumerate(reader, start=2): # Start 2 to account for header
        try:
            amount = float(row.get("Amount", row.get("amount", 0)))
            tx_type = row.get("Type", row.get("type", "")).strip().lower()
            category = row.get("Category", row.get("category", "")).strip()
            description = row.get("Description", row.get("description", "")).strip()
            
            date_str = row.get("Date", row.get("date", "")).strip()
            if date_str:
                tx_date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
            else:
                tx_date = datetime.utcnow()
                
            tx_create = schemas.TransactionCreate(
                amount=amount,
                type=schemas.TransactionType(tx_type),
                category=category,
                description=description,
                date=tx_date
            )
            crud.create_transaction(db=db, transaction=tx_create, user_id=user_id)
            imported_count += 1
        except Exception as e:
            errors.append(f"Row {row_number}: {str(e)}")
            
    return {"imported_count": imported_count, "errors": errors}
