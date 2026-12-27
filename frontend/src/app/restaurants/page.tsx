"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Clock, MapPin, Search, Sparkles, Star } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { commerceApi } from "@/lib/api";
import type { Restaurant } from "@/types";

const CITIES = ["", "Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const CUISINES = [
  "",
  "South Indian",
  "North Indian",
  "Biryani",
  "Chinese",
  "Street Food",
  "Healthy",
  "Desserts",
  "Seafood",
];

function RestaurantsContent() {
  const searchParams = useSearchParams();
  const { user } = useApp();
  const [city, setCity] = useState(searchParams.get("city") || "");
  const [cuisine, setCuisine] = useState(searchParams.get("cuisine") || "");
  const [q, setQ] = useState("");
  const [minRating, setMinRating] = useState("");
  const [openOnly, setOpenOnly] = useState(true);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [timeSlot, setTimeSlot] = useState<{
    meal_slot: string;
    recommended_cuisines: string[];
    restaurants: Restaurant[];
  } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await commerceApi.restaurants({
        city: city || undefined,
        cuisine: cuisine || undefined,
        q: q || undefined,
        min_rating: minRating || undefined,
        open_only: openOnly,
        page_size: 60,
      });
      setRestaurants(res.restaurants);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [city, cuisine, q, minRating, openOnly]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (user) {
      commerceApi.recommendations().then(setTimeSlot).catch(() => {});
    }
  }, [user]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-zinc-900">
            Discover Restaurants
          </h1>
          <p className="mt-1 text-sm text-zinc-500">
            Showing {restaurants.length} of {total} verified kitchens
            {user ? ` · Filtered safely for ${user.diet}` : ""}
          </p>
        </div>
        <Link
          href="/chat"
          className="inline-flex items-center gap-2 rounded-xl bg-orange-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-orange-700"
        >
          <Sparkles className="h-4 w-4" />
          Ask Genie Instead
        </Link>
      </div>

      {/* Time-of-day recommendations */}
      {timeSlot && timeSlot.restaurants.length > 0 && (
        <div className="mt-6 rounded-2xl border border-orange-200 bg-gradient-to-r from-orange-50 to-amber-50/70 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-bold text-orange-900">
              <Sparkles className="h-4 w-4 text-orange-600" />
              {timeSlot.meal_slot} Picks in {user?.city}
            </div>
            <span className="text-xs text-orange-700">
              Suggested cuisines: {timeSlot.recommended_cuisines.join(" · ")}
            </span>
          </div>
          <div className="mt-3 flex gap-3 overflow-x-auto pb-1">
            {timeSlot.restaurants.slice(0, 4).map((r) => (
              <Link
                key={r.id}
                href={`/restaurants/${r.id}`}
                className="min-w-[210px] rounded-xl border border-orange-200/70 bg-white p-3 text-xs shadow-2xs hover:border-orange-400"
              >
                <p className="font-bold text-zinc-900">{r.name}</p>
                <p className="text-zinc-500">
                  {r.cuisine} · ★ {r.rating}
                </p>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="mt-6 grid gap-3 rounded-2xl border border-[#ece7e1] bg-white p-4 shadow-xs sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-3 h-4 w-4 text-zinc-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search restaurant, dish, or ID (e.g., R001)..."
            className="w-full rounded-xl border border-[#e5dfd7] py-2 pl-9 pr-3 text-sm focus:border-orange-500 focus:outline-none"
          />
        </div>
        <select
          value={city}
          onChange={(e) => setCity(e.target.value)}
          className="rounded-xl border border-[#e5dfd7] bg-white px-3 py-2 text-sm"
        >
          {CITIES.map((c) => (
            <option key={c} value={c}>
              {c || "All Cities"}
            </option>
          ))}
        </select>
        <select
          value={cuisine}
          onChange={(e) => setCuisine(e.target.value)}
          className="rounded-xl border border-[#e5dfd7] bg-white px-3 py-2 text-sm"
        >
          {CUISINES.map((c) => (
            <option key={c} value={c}>
              {c || "All Cuisines"}
            </option>
          ))}
        </select>
        <div className="flex items-center justify-between gap-2">
          <select
            value={minRating}
            onChange={(e) => setMinRating(e.target.value)}
            className="flex-1 rounded-xl border border-[#e5dfd7] bg-white px-3 py-2 text-sm"
          >
            <option value="">Any Rating</option>
            <option value="4.0">4.0+ ★</option>
            <option value="4.5">4.5+ ★</option>
          </select>
          <label className="flex items-center gap-1.5 text-xs font-medium text-zinc-600">
            <input
              type="checkbox"
              checked={openOnly}
              onChange={(e) => setOpenOnly(e.target.checked)}
              className="accent-orange-600"
            />
            Open
          </label>
        </div>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-44 animate-pulse rounded-2xl bg-zinc-200/70" />
          ))}
        </div>
      ) : restaurants.length === 0 ? (
        <div className="mt-10 rounded-2xl border border-dashed border-[#ece7e1] bg-white p-12 text-center">
          <p className="text-sm font-semibold text-zinc-700">
            No matching restaurants found.
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            Try clearing a filter or switching city.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {restaurants.map((r) => (
            <Link
              key={r.id}
              href={`/restaurants/${r.id}`}
              className="group flex flex-col justify-between rounded-2xl border border-[#ece7e1] bg-white p-5 shadow-xs transition hover:-translate-y-0.5 hover:border-orange-300 hover:shadow-md"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono text-[10px] font-semibold text-zinc-400">
                      {r.id}
                    </span>
                    <h2 className="text-base font-bold text-zinc-900 group-hover:text-orange-600">
                      {r.name}
                    </h2>
                  </div>
                  <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 text-xs font-bold text-emerald-700">
                    <Star className="h-3.5 w-3.5 fill-emerald-600" />
                    {r.rating.toFixed(1)}
                  </span>
                </div>
                <p className="mt-1 text-xs font-medium text-orange-600">
                  {r.cuisine} · {"₹".repeat(r.price_band)}
                </p>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-[#f1ece6] pt-3 text-xs text-zinc-500">
                <span className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" />
                  {r.city}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  {r.eta_minutes ? `${r.eta_minutes} min` : r.open_hours}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    r.is_open
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-rose-50 text-rose-700"
                  }`}
                >
                  {r.is_open ? "OPEN" : "CLOSED"}
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export default function RestaurantsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-zinc-500">Loading restaurants...</div>}>
      <RestaurantsContent />
    </Suspense>
  );
}
