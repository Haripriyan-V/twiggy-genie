"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Clock, PackageCheck } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { ordersApi } from "@/lib/api";
import type { Order } from "@/types";

export default function OrdersListPage() {
  const router = useRouter();
  const { user, loadingAuth } = useApp();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!loadingAuth && !user) {
      router.push("/login");
    } else if (user) {
      ordersApi
        .list()
        .then(setOrders)
        .finally(() => setLoading(false));
    }
  }, [user, loadingAuth, router]);

  if (!user) return null;

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900">Your Orders</h1>
          <p className="mt-1 text-sm text-zinc-500">
            Track live kitchen preparation and delivery status.
          </p>
        </div>
        <Link
          href="/chat"
          className="rounded-xl bg-orange-600 px-4 py-2 text-sm font-semibold text-white hover:bg-orange-700"
        >
          New Order
        </Link>
      </div>

      {loading ? (
        <div className="mt-6 space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="h-24 animate-pulse rounded-2xl bg-zinc-200/70" />
          ))}
        </div>
      ) : orders.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-[#ece7e1] bg-white p-12 text-center">
          <PackageCheck className="mx-auto h-8 w-8 text-orange-600" />
          <p className="mt-2 text-sm font-semibold text-zinc-800">No orders yet</p>
          <p className="mt-1 text-xs text-zinc-500">Start chatting with Genie to place your first meal.</p>
        </div>
      ) : (
        <div className="mt-6 space-y-4">
          {orders.map((o) => (
            <Link
              key={o.id}
              href={`/orders/${o.id}`}
              className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#ece7e1] bg-white p-5 shadow-2xs transition hover:border-orange-300"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-zinc-500">{o.id}</span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                      o.status === "DELIVERED"
                        ? "bg-emerald-50 text-emerald-700"
                        : o.status === "CANCELLED"
                          ? "bg-rose-50 text-rose-700"
                          : "bg-orange-50 text-orange-700"
                    }`}
                  >
                    {o.status}
                  </span>
                </div>
                <p className="mt-1 text-base font-bold text-zinc-900">
                  {o.restaurant_name || o.restaurant_id}
                </p>
                <p className="text-xs text-zinc-500">
                  {o.items.map((i) => `${i.quantity}x ${i.dish_name}`).join(", ")}
                </p>
              </div>
              <div className="flex items-center gap-4 text-right">
                <div>
                  <p className="text-sm font-bold text-zinc-900">₹{o.total_amount.toFixed(2)}</p>
                  <p className="flex items-center justify-end gap-1 text-xs text-zinc-500">
                    <Clock className="h-3 w-3" />
                    {o.eta_minutes}m ETA
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-zinc-400" />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
