import type {
  AgentChatResponse,
  Cart,
  Order,
  OrderPreview,
  Restaurant,
  User,
} from "@/types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

const TOKEN_KEY = "twiggy_genie_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  requireAuth = false
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  } else if (requireAuth) {
    throw new ApiError("Please log in to continue.", 401);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    let code: string | undefined;
    try {
      const errBody = await res.json();
      if (typeof errBody.detail === "string") {
        msg = errBody.detail;
      } else if (errBody.detail && typeof errBody.detail === "object") {
        msg = errBody.detail.message || msg;
        code = errBody.detail.code;
      }
    } catch {
      // ignore JSON parse failure
    }
    throw new ApiError(msg, res.status, code);
  }
  return (await res.json()) as T;
}

// Auth
export const authApi = {
  signup: (data: {
    full_name: string;
    email: string;
    password: string;
    city: string;
    delivery_address?: string;
    diet: string;
    allergens: string[];
    default_budget?: number;
  }) =>
    apiFetch<{ access_token: string; user: User }>("/auth/signup", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  login: (data: { email: string; password: string }) =>
    apiFetch<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  logout: () => apiFetch<{ message: string }>("/auth/logout", { method: "POST" }),

  me: () => apiFetch<User>("/auth/me", {}, true),

  updateProfile: (data: Partial<User>) =>
    apiFetch<User>(
      "/auth/profile",
      { method: "PUT", body: JSON.stringify(data) },
      true
    ),

  preferences: () =>
    apiFetch<{
      favorite_cuisines: Record<string, number>;
      favorite_restaurants: Record<string, number>;
      past_dish_ids: string[];
    }>("/auth/preferences", {}, true),

  clearPreferences: () =>
    apiFetch<{ cleared: boolean }>("/auth/preferences", { method: "DELETE" }, true),
};

// Commerce
export const commerceApi = {
  restaurants: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== null) {
        qs.set(k, String(v));
      }
    });
    return apiFetch<{
      total: number;
      page: number;
      page_size: number;
      restaurants: Restaurant[];
    }>(`/restaurants?${qs.toString()}`);
  },

  menu: (restaurantId: string, applySafety = true) =>
    apiFetch<{ restaurant: Restaurant; dishes: import("@/types").Dish[]; total_dishes: number }>(
      `/restaurants/${encodeURIComponent(restaurantId)}/menu?apply_profile_safety=${applySafety}`
    ),

  recommendations: () =>
    apiFetch<{
      meal_slot: string;
      recommended_cuisines: string[];
      restaurants: Restaurant[];
    }>("/recommendations", {}, true),
};

// Cart
export const cartApi = {
  get: () => apiFetch<Cart>("/cart", {}, true),
  addItem: (dish_id: string, quantity = 1, replaceRestaurant = false) =>
    apiFetch<Cart>(
      `/cart/items?replace_restaurant=${replaceRestaurant}`,
      { method: "POST", body: JSON.stringify({ dish_id, quantity }) },
      true
    ),
  updateItem: (itemId: string, quantity: number) =>
    apiFetch<Cart>(
      `/cart/items/${encodeURIComponent(itemId)}`,
      { method: "PUT", body: JSON.stringify({ quantity }) },
      true
    ),
  removeItem: (itemId: string) =>
    apiFetch<Cart>(`/cart/items/${encodeURIComponent(itemId)}`, { method: "DELETE" }, true),
  clear: () => apiFetch<Cart>("/cart", { method: "DELETE" }, true),
};

// Orders
export const ordersApi = {
  preview: (delivery_address?: string) =>
    apiFetch<OrderPreview>(
      "/orders/preview",
      { method: "POST", body: JSON.stringify(delivery_address ? { delivery_address } : {}) },
      true
    ),
  place: (confirmation_id: string, confirm_high_value = false) =>
    apiFetch<Order>(
      "/orders",
      { method: "POST", body: JSON.stringify({ confirmation_id, confirm_high_value }) },
      true
    ),
  list: () => apiFetch<Order[]>("/orders", {}, true),
  get: (orderId: string) => apiFetch<Order>(`/orders/${encodeURIComponent(orderId)}`, {}, true),
  cancel: (orderId: string, reason = "Cancelled by customer") =>
    apiFetch<{ cancelled: boolean; reason: string; order: Order }>(
      `/orders/${encodeURIComponent(orderId)}/cancel`,
      { method: "POST", body: JSON.stringify({ reason }) },
      true
    ),
};

// Group Orders
export const groupApi = {
  create: (title: string, restaurant_id?: string) =>
    apiFetch<{
      id: string;
      share_code: string;
      title: string;
      restaurant_id: string | null;
      status: string;
      items: Array<{
        id: string;
        participant_name: string;
        dish_id: string;
        dish_name: string;
        veg_type: string;
        quantity: number;
        unit_price: number;
        line_total: number;
      }>;
      subtotal: number;
    }>("/group-orders", { method: "POST", body: JSON.stringify({ title, restaurant_id }) }, true),
  get: (code: string) => apiFetch<any>(`/group-orders/${encodeURIComponent(code)}`),
  addItem: (code: string, participant_name: string, dish_id: string, quantity = 1) =>
    apiFetch<any>(`/group-orders/${encodeURIComponent(code)}/items`, {
      method: "POST",
      body: JSON.stringify({ participant_name, dish_id, quantity }),
    }),
  importToCart: (code: string) =>
    apiFetch<Cart>(`/group-orders/${encodeURIComponent(code)}/checkout-to-cart`, { method: "POST" }, true),
};

// Agent Chat + SSE Streaming
export const agentApi = {
  conversations: () =>
    apiFetch<Array<{ id: string; title: string; updated_at: string }>>("/agent/conversations", {}, true),

  getConversation: (id: string) =>
    apiFetch<{
      id: string;
      title: string;
      messages: Array<{
        id: string;
        role: "user" | "assistant";
        content: string;
        tool_calls: import("@/types").ToolCallTrace[];
        created_at: string;
      }>;
    }>(`/agent/conversations/${encodeURIComponent(id)}`, {}, true),

  streamChat: async (
    message: string,
    conversationId: string | null,
    handlers: {
      onStatus?: (stage: string) => void;
      onToolCall?: (tc: import("@/types").ToolCallTrace) => void;
      onToken?: (text: string) => void;
      onDone?: (res: AgentChatResponse) => void;
    }
  ): Promise<void> => {
    const token = getStoredToken();
    if (!token) throw new ApiError("Please log in to chat with Genie.", 401);

    const res = await fetch(`${API_BASE}/agent/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ message, conversation_id: conversationId }),
    });
    if (!res.ok || !res.body) {
      throw new ApiError(`Chat request failed (${res.status})`, res.status);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    let currentEvent = "message";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.startsWith("event:")) {
          currentEvent = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          const raw = line.slice(5).trim();
          if (!raw) continue;
          try {
            const payload = JSON.parse(raw);
            if (currentEvent === "status") handlers.onStatus?.(payload.stage);
            else if (currentEvent === "tool_call") handlers.onToolCall?.(payload);
            else if (currentEvent === "token") handlers.onToken?.(payload.text);
            else if (currentEvent === "done") handlers.onDone?.(payload);
          } catch {
            // ignore non-json SSE keepalive
          }
        }
      }
    }
  },
};
