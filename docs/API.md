# Twiggy Genie REST API Reference

Base URL: `/api` (plus `/health` and `/mcp`)

## Authentication & Profile
- `POST /api/auth/signup` — Register user (`veg | nonveg | jain | eggetarian`, allergens, city, address) -> JWT + user
- `POST /api/auth/login` — Authenticate with email & password -> JWT + user
- `POST /api/auth/logout` — Revoke current JWT (`revoked_tokens`)
- `GET /api/auth/me` — Get current authenticated user
- `PUT /api/auth/profile` — Update name, city, delivery address/coords, diet, allergens, default budget
- `GET /api/auth/preferences` / `DELETE /api/auth/preferences` — View or clear saved preference memory

## Automated Evaluation Contract
- `POST /api/eval/token`
  - Request: `{"profile": {"diet": "veg|jain|eggetarian|nonveg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}}`
  - Response: `{"token": "<jwt>"}`

## Restaurants & Dishes
- `GET /api/restaurants` — Search & filter by `city`, `cuisine`, `vegetarian`, `jain_friendly`, `min_rating`, `max_budget`, `max_eta`, `spice_level`, `exclude_allergens`, `open_only`, `price_band`, `q`, `sort_by`, `page`, `page_size`
- `GET /api/restaurants/{restaurant_id}` — Restaurant details (`R001`..`R120`) + Haversine ETA
- `GET /api/restaurants/{restaurant_id}/menu` — Restaurant menu filtered safely
- `GET /api/dishes` — Search dishes with dietary, allergen, spice, price & prep filters
- `GET /api/dishes/{dish_id}` — Dish details (`D0001`..`D3000`)
- `GET /api/search?q=...` — Unified restaurant + dish search
- `GET /api/recommendations` — Time-of-day meal slot recommendations

## Cart & Orders
- `GET /api/cart` — Persistent cart with totals & ETA
- `POST /api/cart/items` — Add dish (`dish_id`, `quantity`), enforces open status + diet + allergens
- `PUT /api/cart/items/{item_id}` — Update quantity (invalidates active confirmations)
- `DELETE /api/cart/items/{item_id}` / `DELETE /api/cart` — Remove item or clear cart
- `POST /api/orders/preview` — Generate single-use `confirmation_id` bound to cart snapshot
- `POST /api/orders` — Place order with `confirmation_id` (and `confirm_high_value: true` if > ₹2,000)
- `GET /api/orders` — List user's orders
- `GET /api/orders/{order_id}` — Order detail (owner only)
- `GET /api/orders/{order_id}/track` — Current status & timestamped history
- `GET /api/orders/{order_id}/stream` — Live SSE stream of order status updates
- `POST /api/orders/{order_id}/cancel` — Cancel order in `PLACED`, `ACCEPTED`, or `PREPARING`

## Genie AI Agent
- `POST /api/agent/chat` — Single turn with MCP tool execution trace
- `POST /api/agent/chat/stream` — SSE stream (`status`, `tool_call`, `token`, `done`)
- `GET /api/agent/conversations` / `GET /api/agent/conversations/{id}` — Conversation history

## Group Ordering (Bonus)
- `POST /api/group-orders` — Create shareable group session (`GRP-XXXXXX`)
- `GET /api/group-orders/{share_code}` — View group cart
- `POST /api/group-orders/{share_code}/items` — Participant adds dish
- `POST /api/group-orders/{share_code}/checkout-to-cart` — Host imports into personal checkout cart
