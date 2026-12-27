"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Clock,
  Minus,
  Plus,
  ShoppingBag,
  Trash2,
} from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { cartApi } from "@/lib/api";

export function CartPanel({ compact = false }: { compact?: boolean }) {
  const { cart, setCart, user } = useApp();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!user) {
    return (
      <div className="rounded-2xl border border-[#ece7e1] bg-white p-5 shadow-xs">
        <div className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
          <ShoppingBag className="h-4 w-4 text-orange-600" />
          Live Cart
        </div>
        <p className="mt-2 text-sm text-zinc-500">
          Sign in to sync your persistent cart and delivery ETA.
        </p>
        <Link
          href="/login"
          className="mt-4 inline-flex w-full items-center justify-center rounded-xl bg-orange-600 px-4 py-2 text-sm font-semibold text-white hover:bg-orange-700"
        >
          Log in
        </Link>
      </div>
    );
  }

  const handleQty = async (itemId: string, nextQty: number) => {
    setBusyId(itemId);
    setError(null);
    try {
      const updated = await cartApi.updateItem(itemId, nextQty);
      setCart(updated);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to update item");
    } finally {
      setBusyId(null);
    }
  };

  const handleClear = async () => {
    setBusyId("clear");
    setError(null);
    try {
      const updated = await cartApi.clear();
      setCart(updated);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to clear cart");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="rounded-2xl border border-[#ece7e1] bg-white p-5 shadow-xs">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShoppingBag className="h-4 w-4 text-orange-600" />
          <h2 className="text-base font-semibold text-zinc-900">Your Cart</h2>
        </div>
        {cart && cart.items.length > 0 && (
          <button
            onClick={handleClear}
            disabled={busyId === "clear"}
            className="text-xs font-medium text-zinc-500 hover:text-rose-600"
          >
            Clear all
          </button>
        )}
      </div>

      {error && (
        <div className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      )}

      {!cart || cart.items.length === 0 ? (
        <div className="mt-5 rounded-xl border border-dashed border-[#ece7e1] bg-[#faf8f5] p-6 text-center">
          <p className="text-sm font-medium text-zinc-700">Your cart is empty</p>
          <p className="mt-1 text-xs text-zinc-500">
            Ask Genie for recommendations or browse restaurants to add dishes.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-3 flex items-center justify-between rounded-xl bg-orange-50/70 px-3 py-2 text-xs">
            <span className="font-semibold text-zinc-800">
              {cart.restaurant_name} ({cart.restaurant_id})
            </span>
            {cart.eta_available && cart.eta_minutes !== null ? (
              <span className="flex items-center gap-1 font-medium text-orange-700">
                <Clock className="h-3.5 w-3.5" />
                {cart.eta_minutes} min ETA
              </span>
            ) : (
              <span className="text-amber-700">Address needed for ETA</span>
            )}
          </div>

          {cart.warnings.length > 0 && (
            <div className="mt-3 space-y-1">
              {cart.warnings.map((w, idx) => (
                <div
                  key={idx}
                  className="flex items-start gap-2 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800"
                >
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          )}

          <div className={`mt-4 space-y-3 ${compact ? "max-h-60 overflow-y-auto pr-1" : ""}`}>
            {cart.items.map((item) => (
              <div
                key={item.id}
                className="flex items-start justify-between gap-3 border-b border-[#f1ece6] pb-3 last:border-0 last:pb-0"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-zinc-900">
                    {item.dish_name}
                  </p>
                  <p className="text-xs text-zinc-500">
                    {item.dish_id} · ₹{item.unit_price.toFixed(0)} each
                  </p>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    disabled={busyId === item.id}
                    onClick={() => handleQty(item.id, item.quantity - 1)}
                    className="flex h-7 w-7 items-center justify-center rounded-lg border border-[#ece7e1] text-zinc-700 hover:bg-zinc-100"
                    aria-label="Decrease quantity"
                  >
                    {item.quantity === 1 ? (
                      <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                    ) : (
                      <Minus className="h-3.5 w-3.5" />
                    )}
                  </button>
                  <span className="w-5 text-center text-xs font-semibold">
                    {item.quantity}
                  </span>
                  <button
                    disabled={busyId === item.id}
                    onClick={() => handleQty(item.id, item.quantity + 1)}
                    className="flex h-7 w-7 items-center justify-center rounded-lg border border-[#ece7e1] text-zinc-700 hover:bg-zinc-100"
                    aria-label="Increase quantity"
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </button>
                </div>
                <div className="w-16 text-right text-sm font-semibold text-zinc-900">
                  ₹{item.line_total.toFixed(0)}
                </div>
              </div>
            ))}
          </div>

          <div className="mt-4 space-y-1.5 border-t border-[#ece7e1] pt-3 text-xs text-zinc-600">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span>₹{cart.subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery Fee</span>
              <span>{cart.delivery_fee === 0 ? "FREE" : `₹${cart.delivery_fee.toFixed(2)}`}</span>
            </div>
            <div className="flex justify-between">
              <span>Taxes (5% GST)</span>
              <span>₹{cart.tax_amount.toFixed(2)}</span>
            </div>
            <div className="flex justify-between pt-1.5 text-sm font-bold text-zinc-900">
              <span>Total</span>
              <span>₹{cart.total.toFixed(2)}</span>
            </div>
          </div>

          <Link
            href="/checkout"
            className="mt-4 inline-flex w-full items-center justify-center rounded-xl bg-orange-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-orange-700"
          >
            Preview & Confirm Order
          </Link>
        </>
      )}
    </div>
  );
}
