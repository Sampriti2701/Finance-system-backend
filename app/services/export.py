import csv
import io
from sqlalchemy.orm import Session
from .. import models
from typing import List, Optional

def transactions_to_csv(transactions: List[models.Transaction]):
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow(["ID", "Amount", "Type", "Category", "Date", "Description"])
    
    for tx in transactions:
        writer.writerow([
            tx.id,
            tx.amount,
            tx.type.value,
            tx.category,
            tx.date.strftime("%Y-%m-%d %H:%M:%S"),
            tx.description or ""
        ])
    
    output.seek(0)
    return output.getvalue()
