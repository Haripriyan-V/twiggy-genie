"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Copy, Plus, ShoppingBag, Users } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { commerceApi, groupApi } from "@/lib/api";
import type { Dish } from "@/types";

export default function GroupSessionPage() {
  const params = useParams<{ code: string }>();
  const router = useRouter();
  const { user, setCart } = useApp();
  const [group, setGroup] = useState<any>(null);
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [participant, setParticipant] = useState("");
  const [dishId, setDishId] = useState("D0001");
  const [qty, setQty] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    try {
      const g = await groupApi.get(params.code);
      setGroup(g);
      if (g.restaurant_id) {
        const menu = await commerceApi.menu(g.restaurant_id, false);
        setDishes(menu.dishes);
        if (menu.dishes.length > 0) setDishId(menu.dishes[0].id);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Group not found");
    }
  }, [params.code]);

  useEffect(() => {
    load();
    if (user && !participant) {
      setParticipant(user.full_name);
    }
  }, [load, user, participant]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const updated = await groupApi.addItem(params.code, participant || "Guest", dishId, qty);
      setGroup(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not add dish");
    }
  };

  const handleImportCheckout = async () => {
    if (!user) {
      router.push("/login");
      return;
    }
    setError(null);
    try {
      const cart = await groupApi.importToCart(params.code);
      setCart(cart);
      router.push("/checkout");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to import group cart");
    }
  };

  if (!group) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-12 text-sm text-zinc-500">
        {error || "Loading group session..."}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="rounded-3xl border border-[#ece7e1] bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#f1ece6] pb-4">
          <div>
            <div className="flex items-center gap-2 text-orange-600">
              <Users className="h-4 w-4" />
              <span className="font-mono text-xs font-bold">{group.share_code}</span>
            </div>
            <h1 className="mt-1 text-2xl font-bold text-zinc-900">{group.title}</h1>
            <p className="text-xs text-zinc-500">
              Restaurant: {group.restaurant_id || "Will lock to first dish added"}
            </p>
          </div>
          <button
            onClick={() => {
              navigator.clipboard.writeText(window.location.href);
              setCopied(true);
              setTimeout(() => setCopied(false), 2000);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#e5dfd7] px-3.5 py-2 text-xs font-semibold hover:bg-zinc-50"
          >
            <Copy className="h-3.5 w-3.5" />
            {copied ? "Link Copied!" : "Copy Share Link"}
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-xl bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleAdd} className="mt-5 grid gap-3 sm:grid-cols-4">
          <input
            required
            value={participant}
            onChange={(e) => setParticipant(e.target.value)}
            placeholder="Your name"
            className="rounded-xl border border-[#e5dfd7] px-3 py-2 text-sm"
          />
          {dishes.length > 0 ? (
            <select
              value={dishId}
              onChange={(e) => setDishId(e.target.value)}
              className="rounded-xl border border-[#e5dfd7] bg-white px-3 py-2 text-sm sm:col-span-2"
            >
              {dishes.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.id} · {d.name} (₹{d.price})
                </option>
              ))}
            </select>
          ) : (
            <input
              required
              value={dishId}
              onChange={(e) => setDishId(e.target.value)}
              placeholder="Dish ID (e.g. D0001)"
              className="rounded-xl border border-[#e5dfd7] px-3 py-2 text-sm sm:col-span-2"
            />
          )}
          <div className="flex gap-2">
            <input
              type="number"
              min={1}
              max={20}
              value={qty}
              onChange={(e) => setQty(Number(e.target.value))}
              className="w-16 rounded-xl border border-[#e5dfd7] px-2.5 py-2 text-sm"
            />
            <button
              type="submit"
              className="flex-1 inline-flex items-center justify-center gap-1 rounded-xl bg-orange-600 px-3 py-2 text-xs font-semibold text-white hover:bg-orange-700"
            >
              <Plus className="h-3.5 w-3.5" />
              Add
            </button>
          </div>
        </form>

        <div className="mt-6 space-y-2">
          <h2 className="text-sm font-bold text-zinc-900">
            Shared Cart ({group.items.length} entries · Subtotal ₹{group.subtotal.toFixed(2)})
          </h2>
          {group.items.length === 0 ? (
            <p className="text-xs text-zinc-400">No items added yet.</p>
          ) : (
            group.items.map((item: any) => (
              <div
                key={item.id}
                className="flex items-center justify-between rounded-xl border border-[#f1ece6] bg-[#faf8f5] px-4 py-2.5 text-sm"
              >
                <div>
                  <span className="font-semibold text-zinc-900">{item.participant_name}</span>{" "}
                  added {item.quantity}x <strong>{item.dish_name}</strong>{" "}
                  <span className="font-mono text-xs text-zinc-400">({item.dish_id})</span>
                </div>
                <span className="font-semibold">₹{item.line_total.toFixed(2)}</span>
              </div>
            ))
          )}
        </div>

        {group.items.length > 0 && (
          <button
            onClick={handleImportCheckout}
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-zinc-900 px-5 py-3 text-sm font-semibold text-white hover:bg-zinc-800"
          >
            <ShoppingBag className="h-4 w-4" />
            Host: Import Group Items & Checkout
          </button>
        )}
      </div>
    </div>
  );
}
