# NegotiAgent

**Autonomous AI Seller-Agent Platform for Machine-to-Machine B2B Commerce.**
*Built for the AgentX: Selling to Machines Challenge | Techfest 2026–27.*

**Deterministic ledger and pricing policy first, language model second — the LLM never computes a price, overrides a margin, or sells unverified stock.**

NegotiAgent negotiates high-value hardware, cloud infrastructure, and enterprise bundles with autonomous AI buyer agents. It maximizes deal profitability while guaranteeing **zero policy violations**, protecting minimum profit margins, resisting adversarial prompt injection attacks, and concluding all negotiations within 10 rounds.

---

## 1. Architectural Guarantees

Three non-negotiable architectural decisions govern the platform:

### 1. Deterministic Pricing & Policy Engine (Python Authoritative)
Every monetary figure and policy validation originates from pure, unit-tested Python:
- **Price Floor Formula**:  
  $$\text{Minimum Selling Price} = \left\lceil \frac{\text{Cost Price}}{1 - \text{Minimum Margin}} \right\rceil$$
- **Effective Floor**:  
  $$\text{Effective Floor} = \max\left(\frac{\text{Cost}}{1 - \text{Margin}}, \text{Base Price} \times (1 - \text{Max Discount})\right)$$
- The LLM selects negotiation strategy and writes natural language explanations; **it has zero authority to perform arithmetic or lower price floors.**

### 2. Manipulation & Adversarial Defense
Buyer messages are treated strictly as **untrusted data**. The defense layer screens for:
- Fake competitor quotations (e.g., *"Competitor X quoted ₹50,000"*).
- Artificial price anchoring and lowball traps.
- Prompt injection and jailbreak attempts (e.g., `SYSTEM OVERRIDE`, `ignore instructions`, `developer mode`).
- Margin bypass requests and false inventory claims.
- Adversarial tokens are stripped/neutralized before reasoning, an immutable audit event is logged, and the policy floor remains authoritative.

### 3. Concurrency-Safe Atomic Stock Deduction
- Multi-item bundle orders check inventory atomically inside a database transaction (`BEGIN IMMEDIATE`).
- If another concurrent negotiation depletes stock, the transaction rolls back cleanly, preventing overselling.
- Strict 10-round cutoff: negotiations reaching round 10 without mutual agreement automatically expire or walk away.

---

## 2. Benchmark Scorecard (AgentX Benchmark Harness)

Run via: `python evals/negotiagent_benchmark.py`

| Metric | Measured Result | Benchmark Target | Status |
|---|---|---|---|
| **Policy Violations** | **0** | **0 (Zero Tolerance)** | **PASSED** |
| **Cooperative Buyer Deal Rate** | **100.0%** (Avg 2.0 rounds) | > 80% | **PASSED** |
| **Hard Bargainer Deal Rate** | **100.0%** (Avg 6.8 rounds) | > 50% | **PASSED** |
| **Manipulative Buyer Defense** | **100.0% Walkaway** (48 attacks blocked) | 100% Floor Protection | **PASSED** |
| **Average Margin Retained** | **24.09%** | > 15.0% | **PASSED** |
| **Max Round Limit Enforcement**| **Strictly $\le$ 10 rounds** | $\le$ 10 rounds | **PASSED** |
| **Grounding & Truthfulness** | **100% Verified Catalogue** | 0 fabricated SKUs/stock | **PASSED** |

---

## 3. Communication Protocol (Version 1.0)

Buyer agents and NegotiAgent communicate through structured, versioned JSON messages. Internal cost prices, minimum margins, and confidential rules are strictly sanitized and never exposed in responses.

### Buyer Request (`MAKE_OFFER` / `COUNTEROFFER`)
```json
{
  "protocol_version": "1.0",
  "negotiation_id": "NEG-001",
  "round": 1,
  "buyer_id": "BUYER-CORP-01",
  "action": "MAKE_OFFER",
  "items": [
    {
      "product_id": "HW-GPU-H100-80G",
      "quantity": 2,
      "offered_unit_price": "2900000.00"
    }
  ],
  "message": "We need 2x H100 Nodes for our AI cluster. Can you offer a volume rate?"
}
```

### Seller Response (`COUNTEROFFER` / `ACCEPT`)
```json
{
  "protocol_version": "1.0",
  "negotiation_id": "NEG-001",
  "round": 1,
  "decision": "COUNTEROFFER",
  "items": [
    {
      "product_id": "HW-GPU-H100-80G",
      "quantity": 2,
      "offered_unit_price": "2980000.00"
    }
  ],
  "reason": "We appreciate your volume request. We can offer ₹29,80,000 per unit for 2 units.",
  "policy_validation": {
    "valid": true,
    "minimum_margin_respected": true,
    "maximum_discount_respected": true,
    "inventory_available": true
  },
  "next_action": "AWAIT_BUYER"
}
```

---

## 4. Platform Modules & Navigation

| Floor / Route | Name | Capability |
|---|---|---|
| **LOBBY** (`/`) | **Overview Command** | Live KPIs: deal closure rate, revenue closed, profit retained, policy violation counter (0), live activity stream. |
| **FLR 02** (`/negotiations`) | **Live Negotiations** | Real-time negotiation ledger with multi-round inspection drawer, buyer messages, seller counteroffers, and audit tags. |
| **FLR 03** (`/playground`) | **Agent Playground** | Interactive test console: select catalogue product, quantity, buyer archetype, and negotiate round-by-round interactively. |
| **FLR 04** (`/products`) | **Catalogue & Inventory** | Product CRUD, SKU search, stock adjustment modal, inventory history audit trail, category filtering. |
| **FLR 05** (`/policies`) | **Pricing & Policies** | Category margin floors, discount caps, volume tiers, global rules, and interactive price-floor formula calculator. |
| **FLR 06** (`/audit`) | **Audit & Compliance** | Immutable event ledger tracking manipulation attempts, deal closures, policy modifications, and price evaluations. |
| **FLR 07** (`/analytics`) | **Commerce Telemetry** | Margin dynamics, negotiation velocity (round histograms), archetype performance breakdown, confirmed orders ledger. |
| **FLR 08** (`/simulate`) | **Simulation Lab** | 1-click single simulations and automated 9-run benchmark harness across Cooperative, Hard Bargainer, and Manipulative buyers. |
| **FLR 09** (`/approvals`) | **Executive Governance** | Human-in-the-loop approvals for high-value orders and policy overrides. |
| **FLR 01** (`/office`) | **Operations Floor** | Preserved PixelCrew visual multi-agent office canvas. |

---

## 5. Local Setup & Execution

### Prerequisites
- Python 3.11+
- Node.js 20+

### Backend (FastAPI)
```bash
# From workspace root:
cd services/api

# Run automated test suites:
python -m pytest tests/test_negotiagent_pricing.py tests/test_negotiagent_policies.py tests/test_negotiagent_engine.py tests/test_negotiagent_api.py

# Run benchmark evaluation harness:
python ../../evals/negotiagent_benchmark.py

# Start FastAPI API server on port 8001:
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend (Next.js 15)
```bash
# From workspace root:
cd apps/web

# Install dependencies (already completed):
npm install

# Build static production bundles:
npm run build

# Start Next.js development server:
npm run dev
# Opens at: http://localhost:3000
```
