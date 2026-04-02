# Einkaufs-Navi

Personal Grocery Decision System - not a receipt scanner, but a system that makes shopping decisions for you.

## What it does

- Learns your shopping behavior from receipts
- Models your realistic weekly basket
- Ingests supermarket offers
- Simulates shopping scenarios by DAY and STORE
- Outputs clear decisions like: "Go on Thursday to Lidl. You save 5.30 EUR."

## Architecture

```
backend/
  app/
    core/        - Config, database setup
    models/      - SQLAlchemy ORM + Pydantic schemas
    services/    - Business logic engines
      ocr_service.py         - OCR extraction
      parser_service.py      - Receipt text parsing
      matching_service.py    - Product → cluster matching
      offer_service.py       - Offer management
      analytics_service.py   - User behavior analytics
      basket_service.py      - Weekly basket generation
      simulation_service.py  - Day × store cost simulation
      decision_service.py    - Recommendation engine
    api/         - FastAPI routes
  data/          - Clusters, sample data
  tests/         - pytest test suite

frontend/
  src/
    pages/       - Dashboard, Upload, Items, Recommendation
    components/  - NavBar, SavingCard, ConfidenceBadge
    services/    - API client
    styles/      - CSS design system
```

## Quick Start

### Backend

```bash
cd backend
pip install -r requirements.txt
python run.py
```

API runs at http://localhost:8000. Swagger docs at http://localhost:8000/docs.

### Frontend

```bash
cd frontend
npm install
npm start
```

Dev server at http://localhost:5173 (proxies /api to backend).

## API Endpoints

- `POST /api/receipts/upload` - Upload receipt image
- `GET  /api/users/{id}/stats` - User statistics
- `GET  /api/offers` - Active offers
- `GET  /api/recommendations/{id}` - Shopping recommendations
- `GET  /api/dashboard/{id}` - Combined dashboard data
- `GET  /api/stores` - List stores

## Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy, SQLite, Tesseract OCR
- **Frontend**: React, Vite, Axios, React Router
- **Design**: Mobile-first PWA, minimal trust-based UI
