import sys
import os
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine
from app import models, auth, crud, schemas

def seed_data():
    db = SessionLocal()
    
    # Create Admin
    admin = crud.get_user_by_username(db, "admin")
    if not admin:
        admin = crud.create_user(db, schemas.UserCreate(
            username="admin", 
            password="adminpassword", 
            role=schemas.UserRole.ADMIN
        ))
        print(f"Created Admin: {admin.username}")

    # Create Analyst
    analyst = crud.get_user_by_username(db, "analyst")
    if not analyst:
        analyst = crud.create_user(db, schemas.UserCreate(
            username="analyst", 
            password="analystpassword", 
            role=schemas.UserRole.ANALYST
        ))
        print(f"Created Analyst: {analyst.username}")

    # Create Viewer
    viewer = crud.get_user_by_username(db, "viewer")
    if not viewer:
        viewer = crud.create_user(db, schemas.UserCreate(
            username="viewer", 
            password="viewerpassword", 
            role=schemas.UserRole.VIEWER
        ))
        print(f"Created Viewer: {viewer.username}")

    # Create some transactions
    if db.query(models.Transaction).count() == 0:
        transactions = [
            schemas.TransactionCreate(amount=5000, type="income", category="Salary", description="Monthly salary"),
            schemas.TransactionCreate(amount=1200, type="expense", category="Rent", description="March rent"),
            schemas.TransactionCreate(amount=150, type="expense", category="Food", description="Groceries"),
            schemas.TransactionCreate(amount=50, type="expense", category="Transport", description="Bus pass"),
            schemas.TransactionCreate(amount=200, type="income", category="Freelance", description="Small gig"),
        ]
        for tx in transactions:
            crud.create_transaction(db, tx, user_id=admin.id)
        print("Seed transactions added.")

    db.close()

if __name__ == "__main__":
    # Ensure tables are created
    models.Base.metadata.create_all(bind=engine)
    seed_data()
    print("Database seeded successfully!")
