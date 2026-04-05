# Finance Tracking System Backend

A robust, simple, and clean backend for tracking personal and organizational financial records. It provides REST APIs for managing transactions, summarizing financial activity, and enforcing role-based access control.

This project was developed as part of the "Python Based Finance System Backend" assignment to demonstrate clean code architecture, business logic handling, and proper API design using FastAPI, SQLAlchemy, and SQLite.

## Features & Implementation Highlights

- **Financial Records Management (CRUD)**: Create, Read, Update, and Delete income and expense transactions.
- **Summary & Analytics**: Generates financial summaries including total income, total expenses, current balance, and category-wise breakdowns.
- **Role-Based Access Control (RBAC)**:
  - **Admin**: Full access to create, update, delete, export records, and manage users. Aditionally, views all records.
  - **Analyst**: Can view all organizational records, filter them, and extract valuable insights without write-privileges. Can also export CSV reports.
  - **Viewer**: Read-only access restricted strictly to their own personal financial transactions and analytic summaries. 
- **Security & Validation**: JWT-based authentication along with data validation powered by Pydantic models.
- **Robust Persistence**: SQLite database integrated via SQLAlchemy ORM for clean, reliable data management.
- **Testing**: A comprehensive suite of unit tests built with `pytest` covering auth, CRUD logic, and RBAC constraints.

## Tech Stack
- **Framework**: FastAPI
- **ORM**: SQLAlchemy
- **Database**: SQLite
- **Validation**: Pydantic
- **Testing**: Pytest

## Setup & Run Instructions

### 1. Prerequisites
Ensure you have Python 3.9+ installed on your system.

### 2. Environment Setup
Create a virtual environment and activate it:
```bash
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
```

### 3. Install Dependencies
Install the required packages from `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 4. Configuration
Create a `.env` file in the root directory. Feel free to adjust values. Example:
```env
SECRET_KEY=yoursupersecuresecretkeydistributedforassignment
DATABASE_URL=sqlite:///./finance.db
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 5. Start the Application
Run the FastAPI application via `uvicorn`:
```bash
uvicorn app.main:app --reload
```

The API will now be accessible at [http://127.0.0.1:8000](http://127.0.0.1:8000).
Check the automatically generated interactive API documentation at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## How to Test the System

The project is thoroughly tested to guarantee data reliability and RBAC enforcement.

To run the automated tests, simply execute:
```bash
pytest
```
This will run the `tests/test_main.py` suite against a temporary SQLite database, verifying endpoints, database relationships, error handling, and authorization rules.

## Assumptions & Design Choices
- **Multi-Tenant System Perspective**: While the system works as a personal finance tracker, it is implemented with a multi-tenant corporate/organizational structure in mind. Thus, the roles act as follows: Viewers are employees logging their own expenses. Analysts view *all* organizational spend data to make financial reports, but can't generate false data. Admins operate as IT/finance head users ensuring the system operates functionally.
- **Data Model**: Kept straightforward. Users and Transactions share a one-to-many relationship. The `date` defaults to the current UTC time if not supplied during creation. 

## Included Extra Refinements
- **Authentication**: JWT token generation and verification.
- **CSV Export**: An `/transactions/export/csv` endpoint returning a raw stream of comma-separated values for offline analysis.
- **Clear Modularity**: Separation of concerns (`main.py`, `models.py`, `schemas.py`, `crud.py`, `analytics.py`, etc.) for ease of maintenance.
