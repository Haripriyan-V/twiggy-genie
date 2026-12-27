# Security & Guardrails Architecture

1. **Authentication & Session Security**:
   - Passwords hashed with Argon2id (`argon2-cffi`).
   - JWTs signed with HS256 (`iss="twiggy-genie"`, `aud="twiggy-genie-api"`), verified on both REST (`/api/*`) and MCP (`/mcp`).
   - Logout persists token `jti` into `revoked_tokens`.
2. **Strict Per-User Isolation**:
   - Every cart, confirmation, order, conversation, and MCP tool invocation resolves `user_id` strictly from the verified JWT and filters every database query by `user.id`.
3. **Allergen & Dietary Guardrails**:
   - Enforced deterministically in `app/commerce/guardrails.py` across search, menu, add-to-cart, cart view, preview, and order placement.
   - Fail-closed when `dish.allergens` is `None`.
   - Checks both structured allergen lists and dish-name keywords (`peanut`, `shellfish`/`prawn`, `egg`, `tree_nut`).
4. **Checkout Confirmation Integrity**:
   - `place_order` refuses any order without a backend-generated, single-use, unexpired, un-invalidated `confirmation_id` matching the SHA-256 hash of the current cart and user restrictions.
   - Orders > ₹2,000 require explicit additional confirmation (`confirm_high_value=true`).
5. **Prompt Injection Defense**:
   - Restaurant descriptions are isolated under `untrusted_vendor_description` and scrubbed of override phrases via `sanitize_untrusted_text()`.
   - Even if an LLM were manipulated, backend services block premature `place_order`, block address hijacking, and block unsafe dishes.
6. **API Hardening**:
   - Pydantic strict schema validation, SQLAlchemy parameterized queries, sliding-window rate limiting, CORS origin restrictions, sanitized error responses, and zero secrets in frontend code or Git.
