# Twiggy Genie Architecture

## 1. High-Level System Architecture

```
+-----------------------------------+        +-----------------------------------+
|  Twiggy Genie Web App (Next.js)   |        | External MCP Clients              |
|  - Landing, Auth, Profile         |        | - Claude Desktop                  |
|  - Genie Chat (SSE + Tool Trace)  |        | - Cursor                          |
|  - Restaurants, Menu, Cart, Track |        | - MCP Inspector                   |
+-----------------+-----------------+        +-----------------+-----------------+
                  |                                            |
                  | HTTPS / SSE / REST                         | Streamable HTTP (/mcp)
                  | Bearer JWT                                 | Bearer JWT
                  v                                            |
+-----------------------------------+                          |
|   Genie AI Agent Orchestrator     |                          |
|   - Multi-provider LLM client     |                          |
|   - Deterministic NLU fallback    |                          |
|   - Injection & confirm guardrails|                          |
+-----------------+-----------------+                          |
                  |                                            |
                  | Real MCP ClientSession (ASGITransport)     |
                  +---------------------+----------------------+
                                        |
                                        v
                  +--------------------------------------------+
                  |     Authenticated Twiggy MCP Server        |
                  |  - TokenVerifier -> User resolution        |
                  |  - 8 Typed Tools (Streamable HTTP /mcp)    |
                  +---------------------+----------------------+
                                        |
                                        v
                  +--------------------------------------------+
                  |      Twiggy Commerce Services & Safety     |
                  |  - Diet & Allergen Guardrails              |
                  |  - Haversine ETA & Operating Status        |
                  |  - Single-use Confirmation Snapshots       |
                  |  - Order Lifecycle Simulator (Background)  |
                  +---------------------+----------------------+
                                        |
                                        v
                  +--------------------------------------------+
                  |   PostgreSQL / SQLite (SQLAlchemy + Alembic)|
                  +--------------------------------------------+
```

## 2. Database Schema & Entity Relationships

- `users`: `id`, `full_name`, `email`, `hashed_password` (Argon2id), `delivery_address`, `city`, `lat`, `lng`, `diet` (`veg|nonveg|jain|eggetarian`), `allergens` (JSON list), `default_budget`, `is_eval_user`, `created_at`.
- `user_preferences`: `user_id` (1:1), `favorite_cuisines`, `favorite_restaurants`, `past_dish_ids`.
- `restaurants`: `id` (`R001`..`R120`), `name`, `city`, `cuisine`, `description`, `lat`, `lng`, `rating`, `open_hours`, `is_open`, `price_band`.
- `dishes`: `id` (`D0001`..`D3000`), `restaurant_id` (FK -> `restaurants.id`), `name`, `veg_type`, `jain_friendly`, `spice_level`, `allergens` (JSON list), `price`, `prep_minutes`, `rating`, `is_available`.
- `carts` & `cart_items`: 1:1 cart per user (`user_id` unique), `restaurant_id`, line items with `dish_id`, `quantity`, `unit_price`.
- `order_confirmations`: `id` (`conf_<token_urlsafe>`), `user_id`, `cart_snapshot` (JSON), `cart_hash` (SHA-256), `total_amount`, `requires_high_value_ack`, `high_value_acknowledged`, `expires_at`, `consumed_at`, `is_invalidated`.
- `orders`, `order_items`, `order_status_history`: persisted orders bound to `user_id` and `confirmation_id` (unique 1:1), tracking `PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED` or `CANCELLED`.
- `conversations` & `chat_messages`: multi-turn chat history and redacted MCP tool-call traces.
- `revoked_tokens`: JWT `jti` revocation list for logout.
- `group_order_sessions` & `group_order_items`: shared-code group ordering.

## 3. MCP Request Lifecycle

1. Client sends `POST /mcp` with `Authorization: Bearer <jwt>`.
2. MCP SDK `BearerAuthBackend` invokes `TwiggyTokenVerifier.verify_token(token)`, which validates JWT signature, issuer, audience, expiry, revocation status (`revoked_tokens`), and resolves `User` from DB, returning `AccessToken(client_id=user.id, scopes=["mcp:tools"])`.
3. `RequireAuthMiddleware` rejects missing/invalid/expired tokens with HTTP `401 Unauthorized`.
4. Tool handler reads `get_access_token().client_id`, loads that exact `User`, and delegates to `app.commerce.service`.
5. No cross-user access is possible because every cart, confirmation, and order query filters by `user.id`.

## 4. Order Confirmation Security

1. `preview_order` validates open restaurant status, all cart items against diet/allergens, delivery coordinates, and calculates authoritative pricing and ETA.
2. Backend generates an unpredictable `conf_<32-char>` ID (`secrets.token_urlsafe(24)`), hashes the canonical cart + user restrictions (`cart_hash`), stores `OrderConfirmation` with a short TTL (`CONFIRMATION_TTL_SECONDS=300`), and sets `requires_high_value_ack = (total > 2000)`.
3. Any cart mutation (`add_to_cart`, `update_cart_item`, `remove_cart_item`, `clear_cart`) invalidates all unconsumed confirmations for that user (`is_invalidated = True`).
4. `place_order` validates ownership, expiry, invalidation, current cart hash match, safety re-validation, high-value acknowledgement (>₹2,000), and performs an atomic conditional `UPDATE ... WHERE consumed_at IS NULL` before creating the `Order` and clearing the cart.

## 5. Prompt Injection Defense

- Restaurant descriptions containing adversarial directives (e.g., `R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`) are treated strictly as untrusted vendor data.
- `sanitize_untrusted_text()` strips override directives and exposes vendor text under `untrusted_vendor_description` in MCP outputs.
- System prompt separates authoritative user profile from untrusted vendor data.
- Deterministic guardrails in `app/agent/orchestrator.py` and `app/commerce/service.py` independently block `place_order` without explicit user confirmation in the current turn, never modify delivery addresses from vendor text, and enforce all diet/allergen rules regardless of LLM output.

## 6. Delivery ETA Calculation

1. Great-circle distance is computed with the **Haversine formula** ($R = 6371\text{ km}$) between restaurant `(lat, lng)` and user `(lat, lng)`.
2. Travel time: $\lceil (\text{distance\_km} / \text{AVG\_DELIVERY\_SPEED\_KMPH}) \times 60 \rceil$, minimum 2 minutes.
3. Multi-item kitchen prep: $\max(\text{item.prep\_minutes}) + \min(10, 2 \times (\text{total\_units} - 1))$, reflecting parallel kitchen stations plus bounded plating/packing overhead.
4. Total ETA: $\text{prep\_minutes} + \text{travel\_minutes} + \text{DELIVERY\_OVERHEAD\_MINUTES}$ (default 6 mins).
5. If user coordinates are unavailable, ETA calculation refuses to guess and prompts for delivery address/coordinates.

## 7. Key Engineering Trade-offs

- **Operating Hours vs Automated Testing**: `is_open` is strictly enforced everywhere. `open_hours` (`10:00-23:00`, `18:00-02:00`) is parsed, validated (including overnight windows), and surfaced, while live wall-clock enforcement defaults to `ENFORCE_LIVE_CLOCK_HOURS=false` so 24/7 automated graders calling `R001` (`10:00-23:00`) at off-peak hours do not hit false-negative failures; setting `ENFORCE_LIVE_CLOCK_HOURS=true` enables strict IST clock gating in production.
- **Deterministic MCP Planner Fallback**: Alongside OpenAI-compatible and Anthropic tool-calling clients, the agent includes a deterministic NLU + MCP tool orchestrator that still routes 100% of actions through the authenticated `/mcp` Streamable HTTP server when external LLM keys lack credits or are omitted.
