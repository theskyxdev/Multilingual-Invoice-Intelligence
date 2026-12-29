# Invoice Intelligence API (Backend)

FastAPI backend for multilingual GST invoice extraction.

## Requirements

- Python 3.11
- Windows PowerShell or Linux terminal

## Setup

1. Create and activate virtual environment:
```powershell
py -3.11 -m venv venv
venv\Scripts\activate
```

2. Install dependencies:
```powershell
pip install -r requirements.txt
```

3. Copy environment file:
```powershell
copy .env.example .env
```

## Running the Server

From the workspace root (`c:\Users\asus\OneDrive\Desktop\inovice`):

```powershell
uvicorn backend.app.main:app --reload
```

The API will be available at:
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Testing

Run tests with:
```powershell
pytest backend/tests/ -v
```

## Database

- SQLite database stored at `database/invoice.db`
- All monetary values stored as INTEGER paise (₹1 = 100 paise)
- Use Alembic for migrations when schema changes

## API Endpoints

- `GET /health` - Health check
- `GET /bills` - List all bills
- `GET /bills/{id}` - Get bill details
- `PATCH /bills/{id}` - Update bill
- `DELETE /bills/{id}` - Delete bill
- `POST /bills/{id}/corrections` - Add correction

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| DATABASE_URL | sqlite:///database/invoice.db | Database connection |
| UPLOAD_DIR | uploads | Upload directory |
| MAX_FILE_SIZE_MB | 10 | Max upload size |
| OCR_CONFIDENCE_THRESHOLD | 0.75 | OCR confidence cutoff |
| OCR_LANGUAGES | en,hi,mr | Supported languages |