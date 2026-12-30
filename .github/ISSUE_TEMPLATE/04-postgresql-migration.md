---
name: 🗄️ PostgreSQL Migration
about: Migrate from SQLite to PostgreSQL for production
title: "Migrate database from SQLite to PostgreSQL"
labels: enhancement, database, priority-high
assignees: ''
---

## 📋 Description

Migrate from SQLite to PostgreSQL for better performance, concurrency, and production readiness.

## 🔍 Current Limitations (SQLite)

- **Single writer**: Only one write operation at a time
- **No replication**: Can't scale horizontally
- **Limited concurrency**: Performance degrades with multiple users
- **File-based**: Harder to backup, no PITR (Point-in-Time Recovery)
- **No advanced features**: No full-text search, no JSONB indexing

## 💡 Why PostgreSQL?

✅ **Concurrent writes**: Multiple users uploading invoices simultaneously  
✅ **JSONB support**: Index `ocr_bounding_boxes`, `validation_flags` for fast queries  
✅ **Full-text search**: Search OCR text with `tsvector` and `GIN` indexes  
✅ **Replication**: Master-slave setup for high availability  
✅ **Better performance**: Optimized for large datasets (10K+ invoices)  
✅ **Cloud-ready**: Managed services (AWS RDS, Google Cloud SQL, Supabase)  

## 🛠️ Implementation Steps

### 1. Schema Migration (2 days)

```bash
# Install PostgreSQL locally
sudo apt install postgresql postgresql-contrib

# Create database
createdb invoice_intelligence

# Update connection string in config.py
DATABASE_URL = "postgresql://user:pass@localhost/invoice_intelligence"
```

**Changes needed:**
- Replace SQLite types with PostgreSQL types
- Change `JSON` to `JSONB` for better indexing
- Add proper indexes (see below)
- Update `database.py` connection string

### 2. Data Types Mapping

| SQLite | PostgreSQL |
|--------|------------|
| `INTEGER` | `INTEGER` or `BIGINT` |
| `VARCHAR(255)` | `VARCHAR(255)` or `TEXT` |
| `TEXT` | `TEXT` |
| `JSON` | `JSONB` (indexed) |
| `DATETIME` | `TIMESTAMP` |

### 3. Add Indexes (1 day)

```sql
-- Full-text search on OCR text
CREATE INDEX idx_bills_ocr_text_fts 
ON bills USING GIN(to_tsvector('english', raw_ocr_text));

-- JSONB indexes for fast queries
CREATE INDEX idx_bills_processing_applied 
ON bills USING GIN(processing_applied);

CREATE INDEX idx_invoices_validation_flags 
ON invoices USING GIN(validation_flags);

-- Common query patterns
CREATE INDEX idx_bills_status ON bills(status);
CREATE INDEX idx_bills_ocr_language ON bills(ocr_language);
CREATE INDEX idx_invoices_invoice_date ON invoices(invoice_date);
CREATE INDEX idx_invoices_gstin ON invoices(gstin);
CREATE INDEX idx_invoices_shop_name ON invoices(shop_name);
```

### 4. Migration Script (2 days)

Create `backend/migrate_to_postgres.py`:

```python
# Read all data from SQLite
# INSERT into PostgreSQL
# Verify row counts match
# Generate migration report
```

### 5. Update Config (1 day)

**Environment-based database URLs:**
```python
# .env.development
DATABASE_URL=sqlite:///./database/invoice.db

# .env.production
DATABASE_URL=postgresql://user:pass@db.example.com:5432/invoicedb
```

**Update `config.py`:**
```python
DATABASE_URL: str = Field(
    default=os.getenv("DATABASE_URL", "sqlite:///./database/invoice.db")
)
```

### 6. Update Tests (1 day)

- Use `pytest-postgresql` for test database
- Create/drop test database per test run
- Update fixtures in `conftest.py`

### 7. Deployment (1 day)

**Option 1: Self-hosted**
- Install PostgreSQL on server
- Set up automated backups
- Configure pg_hba.conf for security

**Option 2: Managed service** (Recommended)
- **Supabase**: Free tier, 500MB database
- **AWS RDS**: $15/month for db.t3.micro
- **Google Cloud SQL**: Similar pricing
- **Neon**: Serverless Postgres, free tier

## 📚 Tech Stack Changes

**Add:**
- `psycopg2-binary` - PostgreSQL adapter
- `pytest-postgresql` - Test fixtures

**Remove:**
- Nothing (SQLite stays for local dev)

## 📊 Success Metrics

- Zero data loss during migration
- Query performance improved (benchmark: bills list < 100ms)
- Support 100+ concurrent users
- Database size < 10GB on free tier

## ⏱️ Effort Estimate

**Total: 1.5 weeks**
- Schema migration: 2 days
- Indexing strategy: 1 day
- Migration script: 2 days
- Testing: 2 days
- Deployment: 1 day

## 🔄 Rollback Plan

Keep SQLite database as backup:
1. Export PostgreSQL to SQL dump
2. Convert back to SQLite if needed
3. Test rollback procedure before production

## 🔗 Related Issues

- #2 (Batch upload - needs concurrent writes)
- #7 (Analytics - benefits from JSONB indexes)
- #9 (Cloud deployment - managed Postgres)

## 📋 Migration Checklist

- [ ] Install PostgreSQL locally
- [ ] Update SQLAlchemy models
- [ ] Add indexes for performance
- [ ] Write migration script
- [ ] Test with 1000+ records
- [ ] Update config for env-based URLs
- [ ] Update tests to use pytest-postgresql
- [ ] Choose managed database provider
- [ ] Deploy to production
- [ ] Verify all features work
- [ ] Set up automated backups
