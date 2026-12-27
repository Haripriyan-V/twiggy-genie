# Twiggy Genie MCP Setup & Client Guide

## Endpoint & Transport
- **MCP Endpoint**: `/mcp` (e.g., `http://localhost:8000/mcp` locally or `https://<your-backend-domain>/mcp` in production)
- **Transport**: Streamable HTTP (`mcp >= 2.0` official Python SDK)
- **Authentication**: Per-user `Authorization: Bearer <token>` header on every request

## Exact Exposed MCP Tools
1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## 1. Obtain a Bearer Token
Generate an evaluation token (or log in via `/api/auth/login`):
```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"profile":{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}}'
```

## 2. Connect with MCP Inspector
```bash
npx @modelcontextprotocol/inspector
```
1. Select **Streamable HTTP** transport.
2. Enter URL: `http://localhost:8000/mcp` (or deployed `https://.../mcp`).
3. Add Header: `Authorization: Bearer <YOUR_TOKEN>`.
4. Click **Connect** -> **List Tools** -> test `get_menu` with `{"restaurant_id": "R001"}` and `add_to_cart` with `{"dish_id": "D0001", "quantity": 1}`.

## 3. Claude Desktop / Cursor Configuration
For clients supporting remote Streamable HTTP MCP servers (`mcp-remote` or native HTTP config):

### Cursor (`~/.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer <YOUR_TWIGGY_GENIE_TOKEN>"
      }
    }
  }
}
```

### Claude Desktop (`claude_desktop_config.json` via `mcp-remote`)
```json
{
  "mcpServers": {
    "twiggy-genie": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "http://localhost:8000/mcp",
        "--header",
        "Authorization: Bearer <YOUR_TWIGGY_GENIE_TOKEN>"
      ]
    }
  }
}
```
