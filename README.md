# 🚀 FP&A Multi-Agent Planning Platform

An AI-powered Financial Planning & Analysis (FP&A) platform that uses a **multi-agent architecture** to analyze financial data, forecast revenue, monitor KPIs, perform scenario modeling, and generate strategic insights.

The system integrates a **FastAPI backend, Neon PostgreSQL database, LLM agents, and an interactive React dashboard** to support intelligent financial decision-making.

---

## 🔴 Live Demo

🌐 **Frontend Application (Vercel)**
[https://fpna-agent-platform.vercel.app/](https://financial-planning-and-analysis-pla.vercel.app/)

⚙️ **Backend API (Render)**
[https://fpna-agent-platform.onrender.com/](https://financial-planning-and-analysis-platform.onrender.com)

🎥 **Project Walkthrough Video**
https://drive.google.com/file/d/1W4qwimv0IX779-0z6GWIhj6KpMBaJnlY/view?usp=sharing

---

## ⭐ Project Overview

This project demonstrates how **AI-driven multi-agent systems** can automate critical FP&A workflows such as:

* Revenue forecasting
* Expense analysis
* KPI monitoring
* Budget validation
* Scenario modeling
* Strategic initiative evaluation
* Market benchmark comparison

Financial datasets are processed, stored in a cloud database, analyzed by specialized agents coordinated through an **Orchestrator Agent**, and exposed via REST APIs to an interactive financial dashboard.

---

## ✨ Key Features

* Multi-Agent Financial Analysis System
* Revenue & Expense Forecasting
* KPI Monitoring with Alerts
* Scenario-Based Financial Projections
* Budget Validation Engine
* Strategic Initiative Analysis
* Market Benchmark Comparisons
* AI-Generated Executive Insights
* Interactive Financial Dashboard
* Scalable REST API Architecture

---

## 🏗️ System Architecture

```
Financial Dataset (CSV)
        ↓
Neon PostgreSQL Database
        ↓
Multi-Agent Analysis System
        ↓
Orchestrator Agent
        ↓
FastAPI Backend (REST API)
        ↓
React Dashboard (Frontend)
```

---

## 🤖 Multi-Agent System

### Orchestrator Agent

Coordinates all agents, aggregates outputs, and generates final financial analysis.

### Revenue Forecast Agent

Predicts future revenue trends using historical financial data.

### Expense Forecast Agent

Analyzes operational spending and forecasts future expenses.

### KPI Monitoring Agent

Tracks performance metrics and generates alerts when targets are not met.

### Scenario Modeling Agent

Creates financial projections for **Base, Upside, and Downside scenarios**.

### Variance Analysis Agent

Identifies deviations between forecasted and actual metrics.

### Budget Validation Agent

Checks departmental spending against approved budgets.

### Strategic Initiative Agent

Evaluates ROI and expected business impact of initiatives.

### Market Benchmark Agent

Compares company performance against industry benchmarks.

### Reporting / Insight Agent

Generates executive-level insights using LLM reasoning.

---

## 🛠️ Tech Stack

### Backend

* Python
* FastAPI
* SQLAlchemy
* Pandas
* Neon PostgreSQL
* LLM Integration (Gemini / Groq)

### Frontend

* React
* TypeScript
* Vite
* Recharts

### Database

* Neon PostgreSQL (Cloud)

---

## 🔗 API Endpoint

Run financial analysis for a company:

```
GET /analysis/{company}
```

Example:

```
GET /analysis/cloudcrm_inc
```

Response includes:

* Revenue Forecast
* Expense Forecast
* KPI Alerts
* Budget Alerts
* Scenario Projections
* Strategic Initiatives
* Market Benchmarks
* AI-Generated Insights

---

## 📂 Project Structure

```
fpna-agent-platform
│
├ backend
├ frontend
├ .gitignore
└ README.md
```

(Detailed structure maintained inside backend and frontend folders)

---

## ⚙️ Local Installation

### Clone Repository

```
git clone [https://github.com/yourusername/fpna-agent-platform.git](https://github.com/madhukodali23/Financial-Planning-And-Analysis-Platform.git)
cd fpna-agent-platform
```

---

### Backend Setup

```
cd backend
python -m venv venv
venv\Scripts\activate     (Windows)

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs at:

```
http://localhost:8000
```

---

### Frontend Setup

```
cd frontend
npm install
npm run dev
```

Frontend runs at:

```
http://localhost:5173
```

---

## 📊 Dashboard Capabilities

* Financial Forecast Visualization
* KPI Monitoring Panel
* Budget Alert System
* Scenario Comparison Charts
* Strategic Initiative Evaluation
* AI Generated Business Insights

---

## 🎯 Real-World Use Cases

* Financial Planning Automation
* Startup Revenue Forecasting
* Budget Risk Detection
* Executive Decision Support
* Industry Benchmark Analysis
* Strategic Planning Assistance

---

## 🚀 Future Enhancements

* Real-time financial data pipelines
* Advanced ML forecasting models
* Agent-to-Agent autonomous communication
* Cloud monitoring & logging
* Authentication & Role-Based Access
* Interactive scenario simulation

---

## 👨‍💻 Author

**Madhu Kanth Kodali**
B.Tech CSE | Full Stack Developer | AI Enthusiast

---

## 📜 License

Developed for educational, research, and demonstration purposes.
