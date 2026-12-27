"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, Clock, Lock, ShieldCheck } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { ordersApi } from "@/lib/api";
import type { OrderPreview } from "@/types";

export default function CheckoutPage() {
  const router = useRouter();
  const { user, refreshCart, loadingAuth } = useApp();
  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [address, setAddress] = useState("");
  const [highValueAck, setHighValueAck] = useState(false);
  const [loading, setLoading] = useState(true);
  const [placing, setPlacing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadPreview = async (customAddr?: string) => {
    setLoading(true);
    setError(null);
    try {
      const p = await ordersApi.preview(customAddr);
      setPreview(p);
      setAddress(p.delivery_address);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not generate order preview");
      setPreview(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!loadingAuth && !user) {
      router.push("/login");
    } else if (user) {
      loadPreview();
    }
  }, [user, loadingAuth, router]);

  const handlePlaceOrder = async () => {
    if (!preview) return;
    setPlacing(true);
    setError(null);
    try {
      const order = await ordersApi.place(preview.confirmation_id, highValueAck);
      await refreshCart();
      router.push(`/orders/${order.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to place order");
    } finally {
      setPlacing(false);
    }
  };

  if (!user) return null;

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-2xl font-bold text-zinc-900">Order Confirmation</h1>
      <p className="mt-1 text-sm text-zinc-500">
        Every checkout generates a short-lived, single-use backend confirmation ID bound to your exact cart.
      </p>

      {error && (
        <div className="mt-4 rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="mt-6 h-56 animate-pulse rounded-2xl bg-zinc-200/70" />
      ) : !preview ? (
        <div className="mt-6 rounded-2xl border border-[#ece7e1] bg-white p-8 text-center">
          <p className="text-sm font-medium text-zinc-700">
            No active preview available. Add items to your cart or provide a delivery address.
          </p>
          <div className="mt-4 flex justify-center gap-3">
            <Link
              href="/chat"
              className="rounded-xl bg-orange-600 px-4 py-2 text-sm font-semibold text-white"
            >
              Order with Genie
            </Link>
            <Link
              href="/restaurants"
              className="rounded-xl border border-[#e5dfd7] px-4 py-2 text-sm font-semibold text-zinc-700"
            >
              Browse Restaurants
            </Link>
          </div>
        </div>
      ) : (
        <div className="mt-6 space-y-5 rounded-3xl border border-[#ece7e1] bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#f1ece6] pb-4">
            <div>
              <p className="text-base font-bold text-zinc-900">
                {preview.restaurant_name} ({preview.restaurant_id})
              </p>
              <p className="text-xs text-zinc-500">
                Delivering to: {preview.delivery_address}
              </p>
            </div>
            <div className="flex items-center gap-1.5 rounded-xl bg-orange-50 px-3 py-1.5 text-xs font-semibold text-orange-700">
              <Clock className="h-3.5 w-3.5" />
              {preview.eta_minutes} min ETA ({preview.distance_km} km)
            </div>
          </div>

          <div className="space-y-2.5">
            {preview.items.map((item) => (
              <div key={item.id} className="flex justify-between text-sm">
                <span>
                  {item.quantity}x <strong>{item.dish_name}</strong>
                </span>
                <span className="font-semibold">₹{item.line_total.toFixed(2)}</span>
              </div>
            ))}
          </div>

          <div className="space-y-1.5 border-t border-[#f1ece6] pt-4 text-sm text-zinc-600">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span>₹{preview.subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery Fee</span>
              <span>{preview.delivery_fee === 0 ? "FREE" : `₹${preview.delivery_fee.toFixed(2)}`}</span>
            </div>
            <div className="flex justify-between">
              <span>Taxes (5% GST)</span>
              <span>₹{preview.tax_amount.toFixed(2)}</span>
            </div>
            <div className="flex justify-between pt-2 text-base font-bold text-zinc-900">
              <span>Final Total</span>
              <span>₹{preview.total_amount.toFixed(2)}</span>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800">
            <span className="flex items-center gap-1.5 font-semibold">
              <ShieldCheck className="h-4 w-4" />
              Diet & Allergen Safety Verified ({user.diet})
            </span>
            <span className="flex items-center gap-1 font-mono text-[11px]">
              <Lock className="h-3 w-3" />
              {preview.confirmation_id}
            </span>
          </div>

          {preview.requires_high_value_confirmation && (
            <label className="flex items-start gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-900 cursor-pointer">
              <input
                type="checkbox"
                checked={highValueAck}
                onChange={(e) => setHighValueAck(e.target.checked)}
                className="mt-0.5 accent-orange-600"
              />
              <div>
                <p className="font-bold flex items-center gap-1">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  High-Value Order Confirmation (&gt; ₹2,000)
                </p>
                <p className="mt-0.5">
                  I explicitly confirm placing this order for ₹{preview.total_amount.toFixed(2)}.
                </p>
              </div>
            </label>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <input
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="Update delivery address"
              className="flex-1 rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
            />
            <button
              type="button"
              onClick={() => loadPreview(address)}
              className="rounded-xl border border-[#e5dfd7] px-4 py-2.5 text-xs font-semibold text-zinc-700 hover:bg-zinc-50"
            >
              Refresh Preview
            </button>
          </div>

          <button
            disabled={
              placing || (preview.requires_high_value_confirmation && !highValueAck)
            }
            onClick={handlePlaceOrder}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-orange-600 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-orange-700 disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" />
            {placing ? "Placing Order..." : `Confirm & Place Order (₹${preview.total_amount.toFixed(2)})`}
          </button>
        </div>
      )}
    </div>
  );
}
