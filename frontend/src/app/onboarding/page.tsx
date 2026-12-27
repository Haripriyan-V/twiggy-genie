"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { authApi } from "@/lib/api";
import type { DietType } from "@/types";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const ALLERGENS = ["peanut", "dairy", "gluten", "soy", "shellfish", "egg", "tree_nut"];

export default function OnboardingPage() {
  const router = useRouter();
  const { user, setUser, loadingAuth } = useApp();
  const [diet, setDiet] = useState<DietType>("veg");
  const [allergens, setAllergens] = useState<string[]>([]);
  const [budget, setBudget] = useState("500");
  const [city, setCity] = useState("Bengaluru");
  const [address, setAddress] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!loadingAuth && !user) {
      router.push("/login");
    } else if (user) {
      setDiet(user.diet);
      setAllergens(user.allergens || []);
      setBudget(String(user.default_budget || 500));
      setCity(user.city);
      setAddress(user.delivery_address || "");
    }
  }, [user, loadingAuth, router]);

  const toggleAllergen = (a: string) => {
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await authApi.updateProfile({
        diet,
        allergens,
        default_budget: Number(budget) || 500,
        city,
        delivery_address: address,
      });
      setUser(updated);
      router.push("/chat");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      <div className="rounded-3xl border border-[#ece7e1] bg-white p-8 shadow-sm">
        <div className="flex items-center gap-2 text-emerald-700">
          <ShieldCheck className="h-5 w-5" />
          <span className="text-xs font-bold uppercase tracking-wider">Personalize Safety & Delivery</span>
        </div>
        <h1 className="mt-2 text-2xl font-bold text-zinc-900">Confirm Your Food Profile</h1>
        <p className="mt-1 text-sm text-zinc-500">
          Genie checks these preferences on every restaurant search, cart mutation, and checkout.
        </p>

        <form onSubmit={handleSave} className="mt-6 space-y-5">
          <div>
            <label className="block text-xs font-semibold text-zinc-700">Dietary Classification</label>
            <div className="mt-2 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {(["veg", "jain", "eggetarian", "nonveg"] as DietType[]).map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDiet(d)}
                  className={`rounded-xl border py-2.5 text-xs font-semibold uppercase transition ${
                    diet === d
                      ? "border-orange-600 bg-orange-50 text-orange-700"
                      : "border-[#e5dfd7] text-zinc-700 hover:bg-zinc-50"
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">Allergens to Block</label>
            <div className="mt-2 flex flex-wrap gap-2">
              {ALLERGENS.map((a) => (
                <button
                  key={a}
                  type="button"
                  onClick={() => toggleAllergen(a)}
                  className={`rounded-full border px-3.5 py-1.5 text-xs font-medium capitalize ${
                    allergens.includes(a)
                      ? "border-rose-500 bg-rose-50 text-rose-700"
                      : "border-[#e5dfd7] text-zinc-600"
                  }`}
                >
                  {a.replace("_", " ")}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-zinc-700">City</label>
              <select
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[#e5dfd7] bg-white px-3.5 py-2.5 text-sm"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-zinc-700">Default Budget (₹)</label>
              <input
                type="number"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700">Delivery Address</label>
            <input
              required
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="e.g. Indiranagar, Bengaluru"
              className="mt-1 w-full rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full rounded-xl bg-orange-600 py-3 text-sm font-semibold text-white hover:bg-orange-700 disabled:opacity-60"
          >
            {saving ? "Saving..." : "Save & Open Genie Chat"}
          </button>
        </form>
      </div>
    </div>
  );
}
