from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Any, Dict, List

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def _redact_sensitive(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {
            k: ("[REDACTED]" if k.lower() in {"token", "password", "authorization", "secret"} else _redact_sensitive(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_redact_sensitive(i) for i in obj]
    return obj


def _extract_tool_payload(result: Any) -> Dict[str, Any]:
    structured = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    content = getattr(result, "content", None) or []
    for block in content:
        text = getattr(block, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
                return {"result": parsed}
            except json.JSONDecodeError:
                return {"text": text}
    return {"isError": getattr(result, "is_error", getattr(result, "isError", False))}


class McpUserSession:
    """Connects the Genie AI Agent to the authenticated /mcp Streamable HTTP endpoint."""

    def __init__(self, asgi_app: Any, bearer_token: str) -> None:
        self.asgi_app = asgi_app
        self.bearer_token = bearer_token
        self.trace: List[Dict[str, Any]] = []

    @asynccontextmanager
    async def connect(self):
        transport = httpx2.ASGITransport(app=self.asgi_app)
        async with httpx2.AsyncClient(
            transport=transport,
            base_url="http://twiggy-mcp.internal",
            headers={"Authorization": f"Bearer {self.bearer_token}"},
            timeout=30.0,
        ) as http_client:
            async with streamable_http_client(
                "http://twiggy-mcp.internal/mcp",
                http_client=http_client,
                terminate_on_close=True,
            ) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    yield session

    async def list_openai_tools(self, session: ClientSession) -> List[Dict[str, Any]]:
        tools_res = await session.list_tools()
        openai_tools: List[Dict[str, Any]] = []
        for t in tools_res.tools:
            schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
            openai_tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description or "",
                        "parameters": schema,
                    },
                }
            )
        return openai_tools

    async def list_anthropic_tools(self, session: ClientSession) -> List[Dict[str, Any]]:
        tools_res = await session.list_tools()
        out: List[Dict[str, Any]] = []
        for t in tools_res.tools:
            schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
            out.append(
                {
                    "name": t.name,
                    "description": t.description or "",
                    "input_schema": schema,
                }
            )
        return out

    async def call_tool(self, session: ClientSession, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        clean_args = {k: v for k, v in arguments.items() if v is not None}
        raw_res = await session.call_tool(name, clean_args)
        payload = _extract_tool_payload(raw_res)
        success = not bool(getattr(raw_res, "is_error", getattr(raw_res, "isError", False)))
        if isinstance(payload, dict) and "success" in payload:
            success = bool(payload["success"])
        if isinstance(payload, dict) and "cancelled" in payload and name == "cancel_order":
            success = bool(payload["cancelled"])

        self.trace.append(
            {
                "tool_name": name,
                "arguments": _redact_sensitive(clean_args),
                "result_summary": _summarize_payload(name, payload),
                "success": success,
            }
        )
        return payload


def _summarize_payload(tool_name: str, payload: Dict[str, Any]) -> Any:
    if tool_name == "search_restaurants":
        rests = payload.get("restaurants", [])
        return {
            "total_matches": payload.get("total_matches", len(rests)),
            "top_restaurants": [
                {"id": r.get("restaurant_id"), "name": r.get("name"), "eta": r.get("eta_minutes")}
                for r in rests[:3]
            ],
        }
    if tool_name == "get_menu":
        return {
            "restaurant_id": payload.get("restaurant_id"),
            "restaurant_name": payload.get("restaurant_name"),
            "total_dishes": payload.get("total_dishes"),
        }
    if tool_name in ("add_to_cart", "view_cart"):
        cart = payload.get("cart", payload)
        return {
            "success": payload.get("success", True),
            "message": payload.get("message"),
            "item_count": cart.get("item_count"),
            "total": cart.get("total"),
            "eta_minutes": cart.get("eta_minutes"),
        }
    if tool_name == "preview_order":
        return {
            "success": payload.get("success"),
            "confirmation_id": payload.get("confirmation_id"),
            "requires_high_value_confirmation": payload.get("requires_high_value_confirmation"),
            "total_amount": (payload.get("preview") or {}).get("total_amount"),
            "eta_minutes": (payload.get("preview") or {}).get("eta_minutes"),
            "message": payload.get("message"),
        }
    if tool_name == "place_order":
        order = payload.get("order") or {}
        return {
            "success": payload.get("success"),
            "order_id": order.get("id"),
            "status": order.get("status"),
            "total_amount": order.get("total_amount"),
            "message": payload.get("message"),
        }
    return _redact_sensitive(payload)
