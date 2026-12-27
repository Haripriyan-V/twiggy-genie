"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, CheckCircle2, Clock, Radio, XCircle } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { API_BASE, getStoredToken, ordersApi } from "@/lib/api";
import type { Order } from "@/types";

const STEPS = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
];

export default function OrderTrackingPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { user, loadingAuth } = useApp();
  const [order, setOrder] = useState<Order | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    if (!loadingAuth && !user) {
      router.push("/login");
      return;
    }
    if (!user) return;

    ordersApi
      .get(params.id)
      .then(setOrder)
      .catch((e) => setError(e instanceof Error ? e.message : "Order not found"));

    const token = getStoredToken();
    if (!token) return;
    const es = new EventSource(
      `${API_BASE}/orders/${encodeURIComponent(params.id)}/stream?token=${encodeURIComponent(token)}`
    );
    es.addEventListener("order_status", (evt) => {
      try {
        const updated = JSON.parse((evt as MessageEvent).data) as Order;
        setOrder(updated);
      } catch {
        // ignore parse errors
      }
    });
    es.onerror = () => {
      es.close();
    };
    return () => {
      es.close();
    };
  }, [params.id, user, loadingAuth, router]);

  const handleCancel = async () => {
    if (!order) return;
    setCancelling(true);
    setError(null);
    try {
      const res = await ordersApi.cancel(order.id);
      setOrder(res.order);
      if (!res.cancelled) {
        setError(res.reason);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Cancel failed");
    } finally {
      setCancelling(false);
    }
  };

  if (!user) return null;

  const activeIdx = order ? STEPS.indexOf(order.status) : -1;
  const canCancel =
    order && ["PLACED", "ACCEPTED", "PREPARING"].includes(order.status);

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <Link
        href="/orders"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-zinc-500 hover:text-orange-600"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        All Orders
      </Link>

      {error && (
        <div className="mt-4 rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {!order ? (
        <div className="mt-6 h-56 animate-pulse rounded-2xl bg-zinc-200/70" />
      ) : (
        <div className="mt-4 space-y-6 rounded-3xl border border-[#ece7e1] bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#f1ece6] pb-4">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-bold text-zinc-500">{order.id}</span>
                <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 px-2.5 py-0.5 text-[11px] font-semibold text-orange-700">
                  <Radio className="h-3 w-3 animate-pulse" />
                  Live SSE
                </span>
              </div>
              <h1 className="mt-1 text-2xl font-bold text-zinc-900">
                {order.restaurant_name || order.restaurant_id}
              </h1>
              <p className="text-xs text-zinc-500">Delivering to: {order.delivery_address}</p>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold text-zinc-900">₹{order.total_amount.toFixed(2)}</p>
              <p className="flex items-center justify-end gap-1 text-xs font-medium text-orange-600">
                <Clock className="h-3.5 w-3.5" />
                ETA {order.eta_minutes} mins
              </p>
            </div>
          </div>

          {order.status === "CANCELLED" ? (
            <div className="flex items-center gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
              <XCircle className="h-5 w-5 shrink-0" />
              <div>
                <p className="font-bold">Order Cancelled</p>
                <p className="text-xs">{order.cancelled_reason || "Cancelled"}</p>
              </div>
            </div>
          ) : (
            <div className="grid gap-2 sm:grid-cols-5">
              {STEPS.map((step, idx) => {
                const done = idx <= activeIdx;
                return (
                  <div
                    key={step}
                    className={`rounded-xl border p-3 text-center text-[11px] font-bold transition ${
                      done
                        ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                        : "border-[#ece7e1] bg-[#faf8f5] text-zinc-400"
                    }`}
                  >
                    <CheckCircle2
                      className={`mx-auto mb-1 h-4 w-4 ${
                        done ? "text-emerald-600" : "text-zinc-300"
                      }`}
                    />
                    {step.replace(/_/g, " ")}
                  </div>
                );
              })}
            </div>
          )}

          <div>
            <h2 className="text-sm font-bold text-zinc-900">Items</h2>
            <div className="mt-2 space-y-1.5 text-sm">
              {order.items.map((item) => (
                <div key={item.id} className="flex justify-between text-zinc-700">
                  <span>
                    {item.quantity}x {item.dish_name}
                  </span>
                  <span className="font-medium">₹{item.total_price.toFixed(2)}</span>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h2 className="text-sm font-bold text-zinc-900">Status History</h2>
            <div className="mt-2 space-y-2 border-l-2 border-orange-200 pl-4">
              {order.status_history.map((h, i) => (
                <div key={i} className="text-xs">
                  <p className="font-bold text-zinc-900">{h.status}</p>
                  {h.note && <p className="text-zinc-600">{h.note}</p>}
                  <p className="text-[10px] text-zinc-400">
                    {new Date(h.timestamp).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {canCancel && (
            <button
              onClick={handleCancel}
              disabled={cancelling}
              className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-bold text-rose-700 hover:bg-rose-100"
            >
              {cancelling ? "Cancelling..." : "Cancel Order"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
