"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Clock, MapPin, Plus, ShieldAlert, Star } from "lucide-react";
import Link from "next/link";
import { useApp } from "@/components/AppProvider";
import { CartPanel } from "@/components/CartPanel";
import { DietBadge, SpiceIndicator } from "@/components/DietBadge";
import { cartApi, commerceApi } from "@/lib/api";
import type { Dish, Restaurant } from "@/types";

export default function RestaurantMenuPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { user, setCart } = useApp();
  const [restaurant, setRestaurant] = useState<Restaurant | null>(null);
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [loading, setLoading] = useState(true);
  const [addingId, setAddingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    commerceApi
      .menu(params.id, true)
      .then((res) => {
        setRestaurant(res.restaurant);
        setDishes(res.dishes);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load menu"))
      .finally(() => setLoading(false));
  }, [params.id]);

  const handleAdd = async (dishId: string, replace = false) => {
    if (!user) {
      router.push("/login");
      return;
    }
    setAddingId(dishId);
    setError(null);
    try {
      const updated = await cartApi.addItem(dishId, 1, replace);
      setCart(updated);
    } catch (e: any) {
      if (e?.code === "RESTAURANT_MISMATCH") {
        if (window.confirm(`${e.message} Replace your cart with this restaurant?`)) {
          return handleAdd(dishId, true);
        }
      } else {
        setError(e instanceof Error ? e.message : "Could not add item");
      }
    } finally {
      setAddingId(null);
    }
  };

  if (loading) {
    return <div className="mx-auto max-w-7xl px-4 py-12 text-sm text-zinc-500">Loading menu...</div>;
  }

  if (!restaurant) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center">
        <p className="text-sm text-rose-600">{error || "Restaurant not found."}</p>
        <Link href="/restaurants" className="mt-4 inline-block text-sm font-semibold text-orange-600">
          ← Back to restaurants
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <Link
        href="/restaurants"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-zinc-500 hover:text-orange-600"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        All Restaurants
      </Link>

      <div className="mt-4 rounded-3xl border border-[#ece7e1] bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <span className="font-mono text-xs text-zinc-400">{restaurant.id}</span>
            <h1 className="text-2xl font-bold text-zinc-900 sm:text-3xl">{restaurant.name}</h1>
            <p className="mt-1 text-sm text-zinc-600">
              {restaurant.cuisine} · {restaurant.city} · Hours {restaurant.open_hours}
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1 rounded-xl bg-emerald-50 px-3 py-1.5 text-sm font-bold text-emerald-700">
              <Star className="h-4 w-4 fill-emerald-600" />
              {restaurant.rating.toFixed(1)}
            </span>
            <span
              className={`rounded-xl px-3 py-1.5 text-xs font-bold ${
                restaurant.is_open
                  ? "bg-emerald-100 text-emerald-800"
                  : "bg-rose-100 text-rose-800"
              }`}
            >
              {restaurant.is_open ? "OPEN NOW" : "CLOSED"}
            </span>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-4 text-xs text-zinc-500">
          <span className="flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" />
            {restaurant.city}
          </span>
          {restaurant.eta_minutes && (
            <span className="flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" />
              Estimated delivery ~{restaurant.eta_minutes} mins
            </span>
          )}
        </div>
      </div>

      {!restaurant.is_open && (
        <div className="mt-4 flex items-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <ShieldAlert className="h-4 w-4" />
          This restaurant is currently closed and does not accept orders.
        </div>
      )}

      {error && (
        <div className="mt-4 rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>
      )}

      <div className="mt-6 grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-3">
          <h2 className="text-base font-bold text-zinc-900">
            Menu ({dishes.length} safe dishes{user ? ` for ${user.diet}` : ""})
          </h2>
          {dishes.map((d) => (
            <div
              key={d.id}
              className="flex items-center justify-between gap-4 rounded-2xl border border-[#ece7e1] bg-white p-4 shadow-2xs"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <DietBadge vegType={d.veg_type} jainFriendly={d.jain_friendly} />
                  <SpiceIndicator level={d.spice_level} />
                  <span className="font-mono text-[10px] text-zinc-400">{d.id}</span>
                </div>
                <h3 className="mt-1.5 text-sm font-bold text-zinc-900">{d.name}</h3>
                <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-zinc-500">
                  <span className="font-semibold text-zinc-900">₹{d.price.toFixed(0)}</span>
                  <span>{d.prep_minutes}m prep</span>
                  <span>★ {d.rating.toFixed(1)}</span>
                  {d.allergens.length > 0 && (
                    <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] text-amber-800">
                      Contains: {d.allergens.join(", ")}
                    </span>
                  )}
                </div>
              </div>
              <button
                disabled={!restaurant.is_open || addingId === d.id}
                onClick={() => handleAdd(d.id)}
                className="inline-flex shrink-0 items-center gap-1 rounded-xl border border-orange-200 bg-orange-50 px-3.5 py-2 text-xs font-bold text-orange-700 transition hover:bg-orange-600 hover:text-white disabled:opacity-40"
              >
                <Plus className="h-3.5 w-3.5" />
                Add
              </button>
            </div>
          ))}
        </div>

        <aside className="lg:col-span-4">
          <CartPanel />
        </aside>
      </div>
    </div>
  );
}
