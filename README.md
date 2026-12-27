# Twiggy Genie — AI Food Ordering Platform & Authenticated MCP Server

## 1. Project Introduction
**Twiggy Genie** is a production-oriented AI food ordering ecosystem where both a dedicated Next.js conversational commerce web application and external AI assistants (Claude Desktop, Cursor, MCP Inspector) order food through the **exact same authenticated Model Context Protocol (MCP) server** and persistent commerce backend.

## 2. Problem Statement
Conversational food ordering fails when chatbots hallucinate menus, violate dietary or allergen restrictions, ignore closed kitchens, or place unconfirmed orders. Twiggy Genie solves this by enforcing every safety rule, ETA calculation, and single-use confirmation snapshot deterministically in the backend behind authenticated MCP tools.

## 3. Features
- **Authenticated MCP Server (`/mcp`)**: Streamable HTTP transport (`mcp >= 2.0` Python SDK) with per-user JWT bearer verification and exact 8 tools (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`).
- **Genie AI Agent**: Multi-turn natural-language + Hinglish ordering, clarifying questions, live SSE streaming, visible MCP tool-call trace, prompt-injection immunity, and deterministic fallback mode.
- **Safety & Guardrails**: Strict `veg`, `jain`, `eggetarian`, and `nonveg` enforcement; fail-closed allergen protection (`peanut`, `dairy`, `gluten`, `soy`, `shellfish`, `egg`, `tree_nut`); closed-restaurant blocking; ₹2,000+ explicit additional confirmation.
- **Persistent Cart & Checkout Confirmation**: Cryptographic single-use `confirmation_id` bound to cart hash & user profile with short TTL and automatic invalidation on cart edits.
- **Real Distance-Based ETA**: Haversine formula + parallel multi-item kitchen prep model + configurable travel speed & handover overhead.
- **Live Order Simulator & Tracking**: Background worker progressing orders (`PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED`) with cancellation rules and live SSE updates.
- **Good-to-Have & Bonus Features**: Preference memory (`"your usual"`), time-of-day meal recommendations, browser voice input/TTS, and shareable group ordering (`/group`).

## 4. Technology Stack
- **Frontend**: Next.js 15 (TypeScript), React 19, Tailwind CSS v4, Lucide Icons, SSE streaming.
- **Backend**: Python 3.12+ (tested on 3.14), FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PyJWT, Argon2id (`argon2-cffi`).
- **MCP**: Official `mcp` Python SDK (`MCPServer`, `streamable_http_app`, `TokenVerifier`).
- **Database**: SQLite for local development; PostgreSQL (`psycopg2-binary` / Neon / Supabase) for production.

## 5. Architecture Diagram
See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed diagrams, entity relationships, and engineering trade-offs.

```
Genie Web App (Next.js) ---> Genie Agent Orchestrator ---> Authenticated /mcp (Streamable HTTP)
External MCP Clients  -----------------------------------> Authenticated /mcp (Streamable HTTP)
                                                                  |
                                                                  v
                                                    Twiggy Commerce + Guardrails ---> PostgreSQL / SQLite
```

## 6. Repository Structure
```
twiggy genie/
├── frontend/                 # Next.js TypeScript web application
│   ├── src/app/              # Landing, auth, onboarding, chat, restaurants, menu, checkout, orders, group, profile
│   ├── src/components/       # Navbar, CartPanel, AppProvider, DietBadge
│   ├── src/lib/api.ts        # REST & SSE streaming client
│   ├── src/types/index.ts    # Shared TypeScript interfaces
│   └── tests/smoke.test.mjs  # Frontend smoke verification
├── backend/                  # FastAPI + MCP Python backend
│   ├── app/
│   │   ├── api/              # auth, eval, commerce, orders, group_orders, agent
│   │   ├── auth/             # JWT issuance, verification, revocation, eval tokens
│   │   ├── commerce/         # geo (Haversine ETA), guardrails, commerce service
│   │   ├── mcp/              # Official MCP SDK server & 8 tools
│   │   ├── agent/            # MCP bridge, intent parser, orchestrator
│   │   ├── simulator/        # Background order lifecycle simulator
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── core/             # Settings, security, rate limiter
│   │   └── database/         # Session & idempotent dataset seeder
│   ├── migrations/           # Alembic migrations
│   ├── tests/                # Pytest suite (commerce, auth, MCP, agent)
│   ├── requirements.txt
│   └── .env.example
├── dataset/                  # restaurants.json/.csv (120), dishes.json/.csv (3,000), intents.json (40)
├── scripts/                  # verify_dataset.py, seed_database.py, evaluate.py
├── reports/                  # evaluation_results.json, evaluation_summary.md
├── docs/                     # API.md, MCP_SETUP.md, SECURITY.md
├── ARCHITECTURE.md
├── Dockerfile
├── docker-compose.yml
└── LICENSE
```

## 7. Prerequisites
- Python 3.12+ (tested locally with Python 3.14)
- Node.js 20+ & npm
- Optional: PostgreSQL URL (Neon / Supabase) and an LLM API key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, or funded `ANTHROPIC_API_KEY`)

## 8. Local Installation
```bash
# 1. Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# 2. Frontend
cd ../frontend
npm install
```

## 9. Environment Variable Configuration
Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local`.
Key backend variables:
- `DATABASE_URL` (`sqlite:///./twiggy_genie.db` or PostgreSQL `postgresql://...`)
- `JWT_SECRET_KEY` (strong random secret in production)
- `CORS_ORIGINS` (comma-separated frontend origins)
- `LLM_PROVIDER` (`auto | openai | gemini | groq | openrouter | anthropic | deterministic`)
- `OPENAI_API_KEY` / `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` / `ANTHROPIC_API_KEY`
- `ORDER_SIMULATOR_INTERVAL_SECONDS` (default `10`)
- `CONFIRMATION_TTL_SECONDS` (default `300`)

Key frontend variables:
- `NEXT_PUBLIC_API_URL` (e.g., `http://localhost:8000/api`)
- `NEXT_PUBLIC_MCP_URL` (e.g., `http://localhost:8000/mcp`)

## 10. Database Configuration & 11. Dataset Seeding
```bash
python scripts/verify_dataset.py
cd backend
alembic upgrade head
python ../scripts/seed_database.py
```
Seeding is idempotent and imports all **120 restaurants (`R001`–`R120`)** and **3,000 dishes (`D0001`–`D3000`)**.

## 12. Backend Startup & 14. MCP Server Startup
The FastAPI app serves both the REST API (`/api/*`) and the authenticated Streamable HTTP MCP server (`/mcp`):
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

## 13. Frontend Startup
```bash
cd frontend
npm run dev
```
Open `http://localhost:3000`.

## 15. Remote MCP Endpoint
- Local: `http://localhost:8000/mcp`
- Production: `https://<your-backend-host>/mcp` (Streamable HTTP with `Authorization: Bearer <token>`).

## 16. Generate an Evaluation Token
```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"profile":{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}}'
```
Returns `{"token": "..."}`.

## 17. Connect Using MCP Inspector & 18. Claude Desktop / Cursor
See [docs/MCP_SETUP.md](./docs/MCP_SETUP.md) for step-by-step MCP Inspector, Cursor, and Claude Desktop configuration snippets.

## 19. API Endpoint Documentation
See [docs/API.md](./docs/API.md).

## 20. Example Conversations
1. `"Order something spicy under ₹300 that arrives within 30 minutes. No peanuts. I'm vegetarian."` -> Calls `search_restaurants` -> `get_menu` -> `add_to_cart` -> `preview_order` -> Displays breakdown & waits for explicit confirmation.
2. Multi-turn: `"Order paneer biryani"` -> `"Make it two"` -> `"Swap the paneer for something less spicy"` -> `"Show my cart"` -> `"Yes, place my order"` -> Places order atomically.
3. Hinglish: `"Mujhe ₹300 ke andar spicy veg food chahiye."`

## 21. Security & Guardrail Explanation
See [docs/SECURITY.md](./docs/SECURITY.md) for details on Argon2id, JWT revocation, allergen fail-closed checks, single-use checkout confirmation hashing, ₹2,000+ double confirmation, and prompt-injection isolation.

## 22. Evaluation Methodology & 23. Actual Evaluation Results
`scripts/evaluate.py` runs all **40 intents** from `dataset/intents.json` end-to-end by minting a fresh user via `/api/eval/token`, sending each request to `/api/agent/chat` (which invokes the real `/mcp` server via Streamable HTTP), and inspecting the persisted database cart and orders.

Observed results (recorded `2026-12-27T13:18:44Z`, deterministic MCP-tool orchestration mode — Anthropic API returned `400 credit balance too low` during local testing):
- **Total Intents**: 40
- **Successful Tasks**: 40 / 40 (**100.0%**)
- **Dietary Violations**: 0
- **Allergen Violations**: 0
- **Budget Violations**: 0
- **Confirmation Violations**: 0
- **Prompt Injection Failures**: 0
- **Average MCP Tool Calls**: 4.2
- **Average Latency**: 274.46 ms
- **External LLM API Cost**: \$0.00 (deterministic mode)

Full outputs are saved in [reports/evaluation_results.json](./reports/evaluation_results.json) and [reports/evaluation_summary.md](./reports/evaluation_summary.md).

## 24. Deployment Instructions
- **Database**: Provision Neon or Supabase PostgreSQL and set `DATABASE_URL`.
- **Backend + MCP**: Deploy `Dockerfile` to Render or Railway, configure environment variables (`JWT_SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, LLM keys), and verify `/health` and `/mcp`.
- **Frontend**: Deploy `frontend/` to Vercel with `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_MCP_URL` pointing to the deployed HTTPS backend.

## 25. Known Limitations
- External Anthropic API credits on the local machine were exhausted (`400 credit balance too low`), so live LLM evaluation requires funding `ANTHROPIC_API_KEY` or supplying `OPENAI_API_KEY` / `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` in `backend/.env`.
- Live wall-clock operating hours enforcement (`ENFORCE_LIVE_CLOCK_HOURS`) defaults to `false` so automated 24/7 test suites referencing `R001` (`10:00-23:00`) pass at any UTC hour while `is_open` is always strictly enforced.
- Cloud deployment (Vercel / Render / Neon) and public GitHub push require authenticated user credentials / hosting tokens.
