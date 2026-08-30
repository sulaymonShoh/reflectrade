# Reflectrade — Minimalist Trading Journal

A modern, responsive, and minimalist trading journal web application built with **Django**, **HTMX**, **Alpine.js**, **Tailwind CSS**, and **Chart.js**.

Live at: **reflectrade.pythonanywhere.com**

---

## Key Features

1. **Long-Only Trade Journaling**:
   - Ticker symbol, Trade Status (`Open`, `Closed`, `Cancelled / Missed`), Quantity, Entry Price, Stop Loss, Target Price, Exit Price, Fees & Commission.
   - **Context & Psychology (Optional)**: Setup pattern, Entry Trigger, Exit Trigger, Emotion tag (`Disciplined`, `Calm`, `FOMO`, `Greedy`, `Anxious`, etc.), Execution Rating (1 to 5 Stars), Chart Screenshot upload, and Trade Notes.

2. **Automated Real-Time Calculations**:
   - **Net P&L ($)**: `(Exit Price - Entry Price) * Quantity - Commission`
   - **P&L Return (%)**: `(Net P&L / Position Value) * 100`
   - **Planned Dollar Risk ($)**: `(Entry Price - Stop Loss) * Quantity`
   - **% of Account Capital Risked**: `(Dollar Risk / Account Capital) * 100`
   - **Planned Risk-to-Reward (R:R)**: `(Target Price - Entry Price) / (Entry Price - Stop Loss)`
   - **Realized R-Multiple**: `Net P&L / Dollar Risk`
   - **Win Rate (%)**, **Profit Factor**, **Average Win / Loss**, **Win Streaks**, and **Running Account Balance**.

3. **All-in-One Dashboard with Collapsible Stats & Minimalist Chart**:
   - Positioned directly below the top navbar with a smooth expand/collapse toggle.
   - Glowing minimalist equity progression line chart tracking account balance trade-by-trade.
   - Switchable view: **Cumulative Equity Growth Curve** or **P&L per Trade Bar Chart**.

4. **Multi-User Security & Authentication**:
   - Private per-user data isolation.
   - Admin portal for controlling user accounts.
   - In-app password management and secure email password recovery.

5. **Instant HTMX Interactivity**:
   - Live search (ticker, setup, trigger, notes).
   - Multi-criteria filtering (Status, Outcome: Win/Loss/BE, Setup, Emotion, Rating) and sorting.
   - Dynamic modal logging with live auto-calculation preview as you type.
   - Screenshot lightbox zoom modal.
   - No full-page reloads.

---

## Quick Start Guide

### 1. Activate Environment & Run Migrations
```bash
# Activate virtual environment
.\venv\Scripts\activate

# Run database migrations (if needed)
python manage.py migrate
```

### 2. Seed Realistic Demo Trades
```bash
python manage.py seed_demo_data
```

### 3. Start Development Server
```bash
python manage.py runserver
```
Open **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** in your browser.

---

## Running Automated Tests
```bash
python manage.py test
```
