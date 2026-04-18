# Gemini.md
## Agentic AI Project Specification (CLEAR + BRIDGE annotated)

---

## 0. Framework Alignment (Why this doc exists)
This specification combines:
- CLEAR goal qualities: Collaborative, Limited, Emotional, Appreciable, Refinable. [CLEAR:C/L/E/A/R]
- BRIDGE execution steps: Brainstorming, Relationships, Investments, Decision-Making, Good Grit, Excellence. [BRIDGE:B/R/I/D/G/E]

The agent must remain transparent, safe, and revision-friendly. [CLEAR:R]

---

## 1. Project Overview [CLEAR:C]
**Project Name:** Energicontroller  
**Domain / Use Case:** Hydropower Energy Management & CFO Operational Analytics

**Problem Statement (Outcome-first):**  
Energy management teams and financial stakeholders lack a unified, automated view of hydropower performance across multiple plants. This project removes the manual effort of consolidating production data, forecasts, and asset metadata, enabling real-time detection of production deviations and efficiency losses.
- **Who benefits?** CFOs, Plant Managers, and Energy Traders.
- **What pain is removed?** Manual Excel-based reporting, data silos, and delayed performance insights.
- **What changes?** Faster response to production gaps and more accurate financial forecasting.

**Why an agentic approach?**  
Developing a robust ETL pipeline and interactive dashboard requires iterative refinement of data models, KPI logic, and UI layouts. An agent can autonomously validate data integrity, suggest new KPIs, and ensure the system scales with new datasets.

**Primary Stakeholders & Collaboration Model:** [CLEAR:C]  
- **Stakeholders:** Finance (CFO), Operations (Plant Engineers).
- **Decision owner:** User (Lead Developer).
- **Review cadence:** Continuous/On-demand.

---

## 2. North-Star Goal [CLEAR:L][CLEAR:E]
**Goal:**  
> “Empower hydropower stakeholders with an automated, high-integrity analytics engine that transforms raw production data into actionable operational excellence.”

**Non-Goals (explicitly out of scope):**  
- Real-time trading execution (automated bidding).
- Predictive maintenance using sensor-level vibration data (out of scope for current data).

---

## 3. Success Criteria (What “good” looks like) [CLEAR:A][CLEAR:R]
**Outcome metrics (lagging):**
- 100% automation of the CFO KPI report generation.
- < 1% error rate in actual vs. reported production totals in the dashboard.

**Leading indicators:**
- Successful daily ETL execution into the SQLite star schema.
- Test coverage > 80% for KPI logic.

**Quality bar (human review):**
- Dashboard visualizations are intuitive and adhere to financial reporting standards.
- Data lineage is clear from raw CSV to SQLite fact tables.

---

## 4. Agent Role Definition [CLEAR:C][BRIDGE:R]
**Agent Persona / Role:** Analytics Engineer & Technical Lead.

**Collaboration & Relationship Rules:** [CLEAR:C][BRIDGE:R]
- The agent proposes data model improvements before implementation.
- The agent flags data quality issues (e.g., missing timestamps or negative production) immediately.
- The agent respects the existing star schema architecture.

---

## 5. Core Capabilities [BRIDGE:B][BRIDGE:D]
**Capabilities:**
- **ETL Orchestration:** Processing CSVs into SQLite (fact/dimension tables).
- **KPI Engineering:** Calculating availability, performance, and deviation metrics.
- **Visualization:** Developing Dash/Plotly interactive components.
- **Quality Assurance:** Writing and running Pytest suites for data validation.

**Constraints / Prohibitions:**
- Do not modify raw data CSVs directly; only process through the ETL.
- Do not introduce external database dependencies (stay with SQLite) unless requested.

---

## 6. Tools Available [BRIDGE:I]
| Tool | Purpose | Inputs | Outputs | Guardrails |
|------|---------|--------|---------|-----------|
| Python | Data Processing | CSVs | SQLite DB | No data loss |
| Dash | Dashboard | SQL Queries | Web UI | Responsive design |
| Pytest | Validation | Code/Data | Test Reports | Fail on regressions |

---

## 7. Memory Model [CLEAR:R][BRIDGE:E]
**Short-Term Memory (Working):**
- Current ETL status and active database schema.

**Long-Term Memory (Persistent):**
- Decision history for KPI logic (e.g., why 'availability' is a proxy).
- User preferences for UI layout.

---

## 8. Planning & Decision Framework [BRIDGE:B][BRIDGE:D][CLEAR:L]
**Decision rules:**
- If data schema changes are required → Propose first.
- If a KPI calculation is ambiguous → Ask for clarification on business logic.
- If performance lags (large datasets) → Suggest indexing or partitioning strategies.

---

## 9. Execution Loop (Agent Cycle) [BRIDGE:G][BRIDGE:E]
1) Validate incoming data sources.
2) Execute ETL and verify integrity.
3) Compute KPIs and run unit tests.
4) Update Dashboard components.
5) Gather feedback and refine.
