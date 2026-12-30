---
name: 📦 Batch Upload Feature
about: Process multiple invoices simultaneously
title: "Add batch upload and processing for multiple invoices"
labels: enhancement, feature, priority-medium
assignees: ''
---

## 📋 Description

Allow users to upload and process multiple invoices at once, improving productivity for shops with high transaction volumes.

## 🔍 Current Limitation

- Users can only upload one invoice at a time
- Each invoice requires a separate upload → OCR → extract cycle
- Processing 50 invoices takes ~25 minutes (30 seconds × 50)

## 💡 Proposed Solution

### Frontend Changes

1. **Multi-file drag & drop**
   - Accept multiple files in upload zone
   - Show grid of thumbnails with individual progress bars
   - Queue management UI (pause, resume, remove)

2. **Batch progress dashboard**
   - Overall progress: "Processing 15/50 invoices"
   - Status breakdown: 10 completed, 3 processing, 2 failed, 35 queued
   - Estimated time remaining

### Backend Changes

1. **Async processing with Celery**
   - Add Redis for task queue
   - Create Celery worker for OCR + extraction
   - Support parallel processing (4-8 workers)

2. **Batch API endpoints**
   - `POST /bills/batch-upload` - Upload multiple files
   - `GET /bills/batch/{batch_id}/status` - Check progress
   - `POST /bills/batch/{batch_id}/cancel` - Cancel batch

3. **Database changes**
   - Add `batches` table: `id`, `created_at`, `total_count`, `completed_count`, `status`
   - Add `batch_id` foreign key to `bills` table

## ✅ Benefits

- **10x faster**: Process 50 invoices in ~5 minutes (parallelized)
- **Better UX**: Upload all invoices at once, review later
- **Resource efficiency**: Background processing doesn't block UI

## 🛠️ Implementation Steps

1. **Backend infrastructure** (1 week)
   - Install Redis, Celery, celery-beat
   - Create Celery tasks for OCR and extraction
   - Add batch API endpoints

2. **Frontend UI** (1 week)
   - Multi-file upload component
   - Batch progress dashboard
   - WebSocket for real-time updates

3. **Testing** (3 days)
   - Test with 100+ invoices
   - Handle edge cases (failures, timeouts)
   - Load testing

## 📚 Tech Stack Additions

- **Celery** - Distributed task queue
- **Redis** - Message broker
- **WebSocket** - Real-time progress updates
- **react-dropzone** - Multi-file upload

## 📊 Success Metrics

- Support up to 100 invoices per batch
- Process 10 invoices/minute with 4 workers
- < 1% failure rate on valid invoices
- Real-time progress updates (< 500ms latency)

## ⏱️ Effort Estimate

**Total: 2.5 weeks**

## 🎨 UI Mockup Concept

```
┌─────────────────────────────────────────────┐
│  Upload Invoices                             │
│  ┌─────────────────────────────────────────┐│
│  │  Drag & drop multiple files or click    ││
│  │  Supported: JPEG, PNG, PDF              ││
│  └─────────────────────────────────────────┘│
│                                              │
│  Batch Progress: 15/50 (30%) ████████░░░░   │
│  ⏱ Estimated: 2 minutes remaining           │
│                                              │
│  ✅ Completed (10)  ⏳ Processing (3)        │
│  ⚠️ Failed (2)      📋 Queued (35)          │
│                                              │
│  [View Completed]  [Download CSV]  [Cancel] │
└─────────────────────────────────────────────┘
```

## 🔗 Related Issues

- #1 (ML extraction - needed for speed)
- #4 (PostgreSQL - better for concurrent writes)
