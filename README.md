# 🚀 E-Commerce Funnel Analytics Platform

A modern full-stack analytics platform built to monitor, analyze, and optimize customer journeys across an e-commerce funnel.

The platform transforms raw event-level customer interaction data into actionable business insights through interactive dashboards, conversion analytics, product performance tracking, user behavior analysis, and revenue monitoring.

---

## 📌 Project Overview

E-commerce businesses often struggle to understand where customers drop off during the buying journey.

This platform provides a complete analytical view of the customer funnel:

View Product → Add to Cart → Checkout → Purchase

By analyzing each stage of the funnel, businesses can identify bottlenecks, improve conversions, optimize marketing channels, and increase revenue.

---

## 🎯 Business Problem

Organizations collect massive amounts of customer interaction data but often lack visibility into:

- Funnel drop-offs
- Conversion bottlenecks
- Product performance
- User engagement trends
- Marketing channel effectiveness
- Device-based purchasing behavior

This project solves these challenges through a centralized analytics platform.

---

# 🏗️ Architecture

```text
Raw Event Data (CSV)
          │
          ▼
     Python ETL
          │
          ▼
        DuckDB
          │
          ▼
         dbt
(Data Modeling Layer)
          │
          ▼
      FastAPI APIs
          │
          ▼
      React Dashboard
```

---

# ⚙️ Tech Stack

## Frontend

- React.js
- Vite
- Recharts
- CSS3
- Responsive Dashboard Design

## Backend

- FastAPI
- Python

## Database

- DuckDB

## Data Transformation

- dbt (Data Build Tool)

## Data Processing

- Pandas
- NumPy

---

# 📊 Dashboard Modules

## 1️⃣ Executive Overview

Provides a high-level snapshot of platform performance.

<img width="1913" height="872" alt="Screenshot 2026-06-03 223730" src="https://github.com/user-attachments/assets/4a6b22bd-8f5b-4de0-938d-af54d4448db5" />


### KPIs

- Total Sessions
- Product Views
- Add To Cart Events
- Checkout Starts
- Purchases
- Conversion Rate
- Revenue
- Average Order Value (AOV)

---

## 2️⃣ Funnel Analysis

Visualizes the complete customer journey.

<img width="1907" height="874" alt="Screenshot 2026-06-03 223805" src="https://github.com/user-attachments/assets/25b204cc-5e50-404d-980b-dd00d3aee725" />


### Funnel Stages

- Product View
- Add To Cart
- Checkout
- Purchase

### Insights

- Funnel Conversion Rate
- Stage Drop-Off %
- Revenue Leakage
- Bottleneck Detection

---

## 3️⃣ Trends Dashboard

Tracks performance over time.

<img width="1918" height="879" alt="Screenshot 2026-06-03 223849" src="https://github.com/user-attachments/assets/3b6ff5e6-fc50-4d2b-bd6c-b4de68ec82a2" />


### Metrics

- Daily Sessions
- Revenue Trends
- Conversion Trends
- Cart Abandonment Trends
- Growth Indicators

---

## 4️⃣ User Analytics

Analyzes customer behavior and engagement.

<img width="1894" height="856" alt="Screenshot 2026-06-03 223925" src="https://github.com/user-attachments/assets/f2ab9402-085f-44dc-907d-fad365de614b" />


### Features

- Active Users
- New Users
- Returning Users
- Retention Analysis
- User Growth Trends

---

## 5️⃣ Session Analytics

Measures customer engagement quality.

<img width="1899" height="861" alt="Screenshot 2026-06-03 223943" src="https://github.com/user-attachments/assets/47618af2-a0aa-4b0e-936b-916aec1fbcc9" />


### Metrics

- Session Duration
- Bounce Rate
- Session Distribution
- Activity Timeline
- Engagement Rate

---

## 6️⃣ Product Analytics

Identifies best and worst performing products.

<img width="1874" height="842" alt="Screenshot 2026-06-03 223959" src="https://github.com/user-attachments/assets/14c22875-42ea-4327-b003-3bbe99f441cd" />


### Metrics

- Product Views
- Add To Cart Count
- Purchases
- Revenue
- Product Conversion Rate

---

## 7️⃣ Channel Analytics

Evaluates acquisition performance.

<img width="1879" height="868" alt="Screenshot 2026-06-03 224017" src="https://github.com/user-attachments/assets/094659f7-eaee-49d2-873f-826194b61645" />


### Channels

- Organic Search
- Direct
- Email
- Social Media
- Paid Campaigns

### Metrics

- Sessions
- Revenue
- Conversion Rate
- Traffic Share

---

## 8️⃣ Device Analytics

Analyzes customer activity by device.

<img width="1893" height="859" alt="Screenshot 2026-06-03 224033" src="https://github.com/user-attachments/assets/f06ff7e5-f341-4795-b60c-64d5963a753f" />


### Segments

- Desktop
- Mobile
- Tablet

### Metrics

- Sessions
- Revenue
- Conversions
- Device Share

---

## 9️⃣ AI Insights

Automatically highlights important business findings.

<img width="1910" height="869" alt="Screenshot 2026-06-03 223909" src="https://github.com/user-attachments/assets/5ef83877-e649-410e-bc08-b273ff696da7" />


### Example Insights

- High cart abandonment detected
- Revenue decline alert
- Best performing products
- Top converting channels
- Conversion opportunities

---

## 🔥 Key Features

- Interactive Analytics Dashboard
- End-to-End Funnel Tracking
- Conversion Rate Analysis
- Revenue Monitoring
- Product Performance Analytics
- User Behavior Analytics
- Marketing Channel Analysis
- Device Performance Tracking
- Real-Time API Architecture
- Responsive SaaS UI
- Modern Data Stack

---

# 📂 Project Structure

```text
ecommerce_funnel_analysis/
│
├── backend/
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── data/
│   ├── ecommerce.db
│   └── raw_events.csv
│
├── transform/
│   ├── models/
│   ├── marts/
│   └── staging/
│
├── scripts/
│   ├── generate_data.py
│   └── load_raw.py
│
└── README.md
```

---

# 🚀 Installation

## Clone Repository

```bash
git clone https://github.com/yourusername/ecommerce-funnel-analytics.git
cd ecommerce-funnel-analytics
```

---

## Backend Setup

```bash
cd backend

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt

uvicorn main:app --reload
```

Backend runs on:

```text
http://localhost:8000
```

---

## Frontend Setup

```bash
cd frontend

npm install

npm run dev
```

Frontend runs on:

```text
http://localhost:5173
```

---

# 📈 Sample Business Questions Answered

- Where are customers dropping off in the funnel?
- Which products generate the highest revenue?
- What channels bring the most conversions?
- Which devices perform best?
- How is revenue trending over time?
- What is the current conversion rate?
- Which customer segments are most engaged?

---

# 🎓 Learning Outcomes

Through this project:

- Built a full-stack analytics application
- Designed ETL pipelines
- Worked with DuckDB and dbt
- Developed REST APIs using FastAPI
- Created interactive dashboards using React
- Performed funnel and conversion analytics
- Applied business intelligence concepts
- Implemented modern SaaS dashboard architecture

---

# 🌟 Future Enhancements

- Real-Time Streaming Analytics
- Predictive Conversion Modeling
- Customer Segmentation using Machine Learning
- Anomaly Detection
- Automated Reporting
- Role-Based Access Control
- Multi-Tenant SaaS Support
- Cloud Deployment

---

# 👩‍💻 Author

**Rithika L**

Computer Science Engineering Student  
Aspiring Data Analyst | Python Developer | Business Intelligence Enthusiast

---
⭐ If you found this project useful, consider giving it a star.
