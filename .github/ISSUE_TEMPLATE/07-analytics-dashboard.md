---
name: 📊 Advanced Analytics Dashboard
about: Add charts, trends, and insights for shop owners
title: "Build analytics dashboard with vendor spending trends and insights"
labels: enhancement, feature, analytics, priority-low
assignees: ''
---

## 📋 Description

Build an advanced analytics dashboard that provides actionable insights: spending trends, top vendors, expense categories, GST reports, and predictive analytics.

## 🔍 Use Case

Shop owners want to answer:
- **Where is my money going?** (vendor breakdown)
- **Are my expenses increasing?** (monthly trends)
- **Who are my top 5 vendors?** (spending by shop)
- **How much GST did I pay?** (quarterly GST reports)
- **Which months are most expensive?** (seasonal patterns)
- **Am I spending more than similar shops?** (benchmarking)

## 💡 Proposed Features

### 1. Overview Dashboard

**KPI Cards:**
- Total spending (this month vs last month, % change)
- Number of invoices (this month)
- Average invoice value
- Total GST paid (CGST + SGST)
- Top vendor (most spending)

### 2. Spending Trends

**Line chart: Monthly spending (last 12 months)**
- X-axis: Months (Jan, Feb, Mar...)
- Y-axis: Amount in ₹
- Compare: This year vs last year (overlaid lines)

**Bar chart: Weekly spending (last 8 weeks)**
- Identify weekly patterns

### 3. Vendor Analysis

**Pie chart: Top 10 vendors by spending**
- Show % of total spending
- Click to drill down to invoices

**Table: All vendors sorted by spending**
| Vendor | Invoices | Total Spent | Avg Invoice | Last Purchase |
|--------|----------|-------------|-------------|---------------|
| ABC Traders | 45 | ₹1,23,456 | ₹2,743 | 2 days ago |

**Vendor timeline:**
- When did you start buying from this vendor?
- Frequency of purchases (weekly, monthly)
- Price changes over time

### 4. Category Classification (ML)

**Auto-categorize vendors:**
- Groceries (keywords: rice, wheat, sugar)
- Electronics (keywords: laptop, phone, cable)
- Office supplies (keywords: paper, pen, stapler)
- Utilities (keywords: electricity, water, internet)

**Pie chart: Spending by category**

### 5. GST Reports

**Quarterly GST summary:**
| Quarter | Taxable Amount | CGST | SGST | IGST | Total Tax |
|---------|----------------|------|------|------|-----------|
| Q4 2026 | ₹1,00,000 | ₹9,000 | ₹9,000 | ₹0 | ₹18,000 |

**Export to Excel:** Ready for GST filing

**GSTIN-wise breakdown:**
- Which vendors charged GST?
- Which vendors didn't provide GSTIN? (flag for follow-up)

### 6. Predictive Insights (Future)

**Using ML on historical data:**
- "You usually spend ₹50K in December. You're on track for ₹60K this month."
- "Electricity bills increase 20% in summer. Budget accordingly."
- "Your spending is 15% higher than similar shops."

## 🛠️ Implementation Steps

### Backend API (1 week)

1. **Analytics endpoints**
   ```python
   GET /analytics/overview?start_date=2026-01-01&end_date=2026-12-31
   # Returns: total_spent, invoice_count, avg_invoice, top_vendor
   
   GET /analytics/trends?period=monthly&months=12
   # Returns: [{month: "2026-01", amount: 50000}, ...]
   
   GET /analytics/vendors?sort=spending&limit=10
   # Returns: [{vendor: "ABC", total: 123456, count: 45}, ...]
   
   GET /analytics/categories
   # Returns: [{category: "Groceries", amount: 80000, count: 120}, ...]
   
   GET /analytics/gst-report?quarter=Q4&year=2026
   # Returns: GST breakdown by quarter
   ```

2. **Database optimizations**
   - Add indexes for date range queries
   - Materialized view for vendor totals (refresh hourly)
   - Cache expensive aggregations (Redis)

3. **Category classification**
   - Rule-based initially (keyword matching)
   - ML model later (train on user corrections)

### Frontend UI (2 weeks)

1. **Install charting libraries**
   ```bash
   npm install recharts date-fns
   ```

2. **Build components**
   - `<KPICard>` - Metric cards with % change
   - `<LineChart>` - Spending trends
   - `<PieChart>` - Vendor breakdown
   - `<BarChart>` - Weekly comparison
   - `<VendorTable>` - Sortable vendor list
   - `<DateRangePicker>` - Filter by date

3. **New page: `/analytics`**
   - Tab 1: Overview (KPIs + trends)
   - Tab 2: Vendors (pie chart + table)
   - Tab 3: Categories (if implemented)
   - Tab 4: GST Reports (quarterly tables)

4. **Export features**
   - Download charts as PNG
   - Export tables to CSV/Excel
   - Print-friendly GST report

## 📊 UI Mockup

```
┌────────────────────────────────────────────────────────┐
│  Analytics Dashboard                     [Last 30 days ▼]│
├────────────────────────────────────────────────────────┤
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐        │
│  │Total │ │Bills │ │  Avg │ │ GST  │ │ Top  │        │
│  │₹2.5L │ │  47  │ │₹5,319│ │₹45K  │ │ ABC  │        │
│  │+12%↗ │ │  +5  │ │  -3% │ │ +8%  │ │      │        │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘        │
├────────────────────────────────────────────────────────┤
│  Monthly Spending Trends                               │
│  ₹                                                     │
│  80K  ╱╲    ╱╲                                        │
│  60K ╱  ╲  ╱  ╲╱╲                                     │
│  40K      ╲╱      ╲                                   │
│  20K                ╲                                  │
│      J F M A M J J A S O N D                          │
│      ━━━ 2026  ┄┄┄ 2025                               │
├────────────────────────────────────────────────────────┤
│  Top Vendors by Spending              [View All →]    │
│  ◉ ABC Traders (35%)     ₹87,500                      │
│  ◉ XYZ Supplies (22%)    ₹55,000                      │
│  ◉ PQR Wholesale (18%)   ₹45,000                      │
│  ◉ Others (25%)          ₹62,500                      │
└────────────────────────────────────────────────────────┘
```

## 📚 Tech Stack Additions

**Frontend:**
- `recharts` - React charting library (MIT license)
- `date-fns` - Date manipulation
- `react-to-print` - Print GST reports
- `xlsx` - Export to Excel

**Backend:**
- `pandas` (optional) - Data aggregation for complex queries
- `redis` (optional) - Cache analytics results

## 📊 Success Metrics

- Dashboard loads in < 2 seconds
- Charts render smoothly (60fps)
- Support 10K+ invoices without performance issues
- Export works for all formats (CSV, Excel, PDF)

## ⏱️ Effort Estimate

**Total: 3 weeks**
- Backend analytics API: 1 week
- Frontend charts & UI: 2 weeks

## 🔗 Related Issues

- #4 (PostgreSQL - better for complex aggregations)
- #1 (ML extraction - category classification uses same ML)
- #6 (Authentication - per-user analytics)

## 📋 Checklist

- [ ] Design analytics schema & indexes
- [ ] Build backend API endpoints
- [ ] Add caching for expensive queries
- [ ] Install charting libraries
- [ ] Build KPI cards component
- [ ] Build line chart (spending trends)
- [ ] Build pie chart (vendor breakdown)
- [ ] Build vendor table (sortable)
- [ ] Implement category classification (rule-based)
- [ ] Build GST report page
- [ ] Add export to CSV/Excel
- [ ] Add date range picker
- [ ] Test with 10K+ invoices
- [ ] Optimize query performance
