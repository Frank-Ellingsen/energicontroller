# Energicontroller - Hydropower Analytics Dashboard

Interactive COO and CFO reports for hydropower energy management. Built with Python, Dash, and Plotly.

## Overview
This project provides a unified dashboard to monitor both operational and financial performance of hydropower plants.

- **COO Report**: Operational metrics including actual vs. forecasted production, plant availability, and facility performance over time.
- **CFO Report**: Financial metrics including total revenue, revenue at risk (imbalance impact), and capture price analysis.

## Features
- **Interactive Multi-page Dashboard**: Switch between COO and CFO views.
- **Data-Driven Insights**: Powered by a SQLite database (`Data/energicontroller.db`) processed via an ETL pipeline.
- **Professional Layout**: Styled with Dash Bootstrap Components for a modern look.

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/energicontroller.git
   cd energicontroller
   ```

2. **Set up a virtual environment** (optional but recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Dashboard

To start the interactive dashboard, run:

```bash
python dashboard/main_app.py
```

Then open your web browser and navigate to `http://127.0.0.1:8050`.

## Project Structure
- `dashboard/`: Contains the Dash application and page definitions.
- `Data/`: SQLite database and raw CSV files.
- `src/`: Core logic for ETL processing and KPI calculations.
- `tests/`: Unit tests for data validation and KPI logic.

## Data Source
The dashboard uses a SQLite star schema populated from raw hydropower production and forecasting data.
