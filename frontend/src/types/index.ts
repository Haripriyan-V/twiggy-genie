export type DietType = "veg" | "nonveg" | "jain" | "eggetarian";

export interface User {
  id: string;
  full_name: string;
  email: string;
  delivery_address: string | null;
  city: string;
  lat: number | null;
  lng: number | null;
  diet: DietType;
  allergens: string[];
  default_budget: number | null;
  created_at: string;
}

export interface Dish {
  id: string;
  restaurant_id: string;
  name: string;
  veg_type: "veg" | "egg" | "nonveg";
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
  is_available: boolean;
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  lat: number;
  lng: number;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
  eta_minutes: number | null;
  distance_km: number | null;
  matching_dishes?: Dish[] | null;
}

export interface CartItem {
  id: string;
  dish_id: string;
  dish_name: string;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  quantity: number;
  unit_price: number;
  line_total: number;
  prep_minutes: number;
}

export interface Cart {
  cart_id: string;
  user_id: string;
  restaurant_id: string | null;
  restaurant_name: string | null;
  restaurant_is_open: boolean | null;
  items: CartItem[];
  item_count: number;
  subtotal: number;
  delivery_fee: number;
  tax_amount: number;
  total: number;
  eta_minutes: number | null;
  eta_available: boolean;
  eta_note?: string | null;
  warnings: string[];
}

export interface OrderPreview {
  confirmation_id: string;
  expires_at: string;
  restaurant_id: string;
  restaurant_name: string;
  delivery_address: string;
  items: CartItem[];
  subtotal: number;
  delivery_fee: number;
  tax_amount: number;
  total_amount: number;
  eta_minutes: number;
  distance_km: number;
  requires_high_value_confirmation: boolean;
  warnings: string[];
  diet_and_allergen_verified: boolean;
}

export interface OrderStatusHistoryItem {
  status: string;
  note: string | null;
  timestamp: string;
}

export interface OrderItem {
  id: string;
  dish_id: string;
  dish_name: string;
  quantity: number;
  unit_price: number;
  total_price: number;
}

export interface Order {
  id: string;
  user_id: string;
  restaurant_id: string;
  restaurant_name: string | null;
  confirmation_id: string;
  status: string;
  subtotal: number;
  delivery_fee: number;
  tax_amount: number;
  total_amount: number;
  eta_minutes: number;
  delivery_address: string;
  cancelled_reason: string | null;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  status_history: OrderStatusHistoryItem[];
}

export interface ToolCallTrace {
  tool_name: string;
  arguments: Record<string, unknown>;
  result_summary: Record<string, unknown>;
  success: boolean;
}

export interface AgentChatResponse {
  conversation_id: string;
  reply: string;
  provider_used: string;
  tool_calls: ToolCallTrace[];
  cart: Cart | null;
  pending_preview: OrderPreview | null;
  order: Order | null;
  requires_clarification: boolean;
  requires_confirmation: boolean;
  requires_high_value_confirmation: boolean;
}

export interface ChatMessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_calls?: ToolCallTrace[];
  preview?: OrderPreview | null;
  order?: Order | null;
  requires_high_value_confirmation?: boolean;
}
