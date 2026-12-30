---
name: 📧 Email Integration
about: Forward invoices via email for automatic processing
title: "Add email integration - forward bills to bills@yourapp.com"
labels: enhancement, feature, priority-medium
assignees: ''
---

## 📋 Description

Allow shop owners to forward invoice photos directly from their phone via email (e.g., `bills@yourapp.com`), eliminating the need to open the web app every time.

## 🔍 Use Case

**Current workflow:**
1. Shop owner takes photo on phone
2. Opens web browser
3. Navigates to app
4. Uploads photo
5. Waits for processing

**Proposed workflow:**
1. Shop owner takes photo on phone
2. Shares → Email → `bills@yourapp.com`
3. Receives email with extracted data

## 💡 Proposed Solution

### Email Receiving Service

**Option 1: SendGrid Inbound Parse**
- Free tier: 100 emails/day
- Webhook-based: SendGrid posts to your API
- Simple setup, no server config

**Option 2: AWS SES + Lambda**
- Receives emails via SES
- Triggers Lambda function
- Stores in S3, processes via API

**Option 3: Mailgun Inbound**
- 10,000 emails/month on free tier
- Webhook to your endpoint

### Implementation Flow

```
User sends email
       ↓
Email provider (SendGrid/SES/Mailgun)
       ↓
Webhook POST to /api/email-webhook
       ↓
Extract attachments → Save to uploads/
       ↓
Trigger OCR + Extraction (Celery task)
       ↓
Send reply email with results
```

## ✅ Features

1. **Inbound email parsing**
   - Extract attachments (images, PDFs)
   - Parse sender email → link to user account
   - Support multiple attachments (batch processing)

2. **Email replies**
   - Send confirmation: "Processing your invoice..."
   - Send results: Extracted fields as formatted email
   - Send errors: "Could not process - please try again"

3. **Email templates**
   - Success: Shop name, total, GSTIN, link to web UI
   - Failure: Error message, support link
   - Weekly summary: "You uploaded 15 invoices this week"

4. **Security**
   - Whitelist sender emails (user must register first)
   - Validate webhook signatures (prevent spoofing)
   - Virus scan attachments (ClamAV)

## 🛠️ Implementation Steps

1. **Email service setup** (2 days)
   - Choose provider (recommend SendGrid)
   - Configure inbound parsing
   - Set up webhook endpoint

2. **Backend API** (1 week)
   - `POST /api/email-webhook` - Receive emails
   - Parse multipart/form-data attachments
   - Extract sender, subject, body
   - Create bills from attachments

3. **Email templates** (2 days)
   - Design HTML email templates
   - Success/failure/summary templates
   - Use Jinja2 for templating

4. **User linking** (3 days)
   - Add `email` field to users table
   - Verify email ownership (send confirmation link)
   - Link incoming emails to user accounts

5. **Testing** (2 days)
   - Test with Gmail, Outlook, Yahoo
   - Test multiple attachments
   - Test spam/malicious files

## 📚 Tech Stack Additions

- **SendGrid** (or AWS SES / Mailgun) - Email receiving
- **python-email** - Parse MIME messages
- **Jinja2** - Email templates
- **ClamAV** (optional) - Virus scanning

## 📊 Success Metrics

- 90% of emails processed successfully
- < 30 seconds from email sent to reply received
- Support 100+ emails/day
- 0 false positives (legitimate emails blocked)

## ⏱️ Effort Estimate

**Total: 2 weeks**

## 📧 Example Email Flow

**Incoming email:**
```
From: shopowner@gmail.com
To: bills@yourapp.com
Subject: Bill from ABC Store
Attachments: invoice.jpg
```

**Reply email (success):**
```
Subject: ✅ Invoice Processed - ABC Traders

Hi there!

Your invoice has been processed successfully:

🏪 Shop: ABC Traders
📄 Invoice: INV-2024-001
📅 Date: 29 Dec 2026
💰 Total: ₹1,234.56
🔢 GSTIN: 29ABCDE1234F1Z5

✅ CGST: ₹111.11
✅ SGST: ₹111.11

👉 View full details: https://yourapp.com/bills/123

Need to make corrections? Click the link above.

---
Multilingual Invoice Intelligence
```

## 🔗 Related Issues

- #2 (Batch upload - process multiple attachments)
- #6 (User authentication - link emails to accounts)
