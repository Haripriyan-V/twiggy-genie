"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, Sparkles, Trash2, User as UserIcon } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { authApi } from "@/lib/api";
import type { DietType } from "@/types";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const ALLERGENS = ["peanut", "dairy", "gluten", "soy", "shellfish", "egg", "tree_nut"];

export default function ProfilePage() {
  const router = useRouter();
  const { user, setUser, loadingAuth } = useApp();
  const [fullName, setFullName] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [address, setAddress] = useState("");
  const [diet, setDiet] = useState<DietType>("veg");
  const [allergens, setAllergens] = useState<string[]>([]);
  const [budget, setBudget] = useState("500");
  const [prefs, setPrefs] = useState<{
    favorite_cuisines: Record<string, number>;
    favorite_restaurants: Record<string, number>;
    past_dish_ids: string[];
  } | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!loadingAuth && !user) {
      router.push("/login");
    } else if (user) {
      setFullName(user.full_name);
      setCity(user.city);
      setAddress(user.delivery_address || "");
      setDiet(user.diet);
      setAllergens(user.allergens || []);
      setBudget(String(user.default_budget || 500));
      authApi.preferences().then(setPrefs).catch(() => {});
    }
  }, [user, loadingAuth, router]);

  const toggleAllergen = (a: string) => {
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    const updated = await authApi.updateProfile({
      full_name: fullName,
      city,
      delivery_address: address,
      diet,
      allergens,
      default_budget: Number(budget) || 500,
    });
    setUser(updated);
    setSavedMsg("Profile updated and active across all MCP tools.");
  };

  const handleClearPrefs = async () => {
    await authApi.clearPreferences();
    setPrefs({ favorite_cuisines: {}, favorite_restaurants: {}, past_dish_ids: [] });
  };

  if (!user) return null;

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-3xl border border-[#ece7e1] bg-white p-7 shadow-xs">
          <div className="flex items-center gap-2 text-orange-600">
            <UserIcon className="h-5 w-5" />
            <span className="text-xs font-bold uppercase tracking-wider">Account & Safety Settings</span>
          </div>
          <h1 className="mt-1 text-2xl font-bold text-zinc-900">Your Profile</h1>

          {savedMsg && (
            <div className="mt-4 flex items-center gap-2 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
              {savedMsg}
            </div>
          )}

          <form onSubmit={handleSave} className="mt-6 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-zinc-700">Full Name</label>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
                />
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
                <label className="block text-xs font-semibold text-zinc-700">Diet</label>
                <select
                  value={diet}
                  onChange={(e) => setDiet(e.target.value as DietType)}
                  className="mt-1 w-full rounded-xl border border-[#e5dfd7] bg-white px-3.5 py-2.5 text-sm"
                >
                  <option value="veg">Veg</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="nonveg">Non-Veg</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Delivery Address</label>
              <input
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
              />
              {user.lat !== null && user.lng !== null && (
                <p className="mt-1 text-[11px] text-zinc-400">
                  Geocoded coordinates: {user.lat.toFixed(4)}, {user.lng.toFixed(4)}
                </p>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">Allergens</label>
              <div className="mt-2 flex flex-wrap gap-2">
                {ALLERGENS.map((a) => (
                  <button
                    key={a}
                    type="button"
                    onClick={() => toggleAllergen(a)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium capitalize ${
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

            <button
              type="submit"
              className="rounded-xl bg-orange-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-orange-700"
            >
              Save Changes
            </button>
          </form>
        </div>

        {/* Preference Memory */}
        <div className="rounded-3xl border border-[#ece7e1] bg-white p-6 shadow-xs h-fit">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-orange-600">
              <Sparkles className="h-4 w-4" />
              <h2 className="text-sm font-bold text-zinc-900">Genie Memory</h2>
            </div>
            <button
              onClick={handleClearPrefs}
              className="flex items-center gap-1 text-xs font-medium text-zinc-500 hover:text-rose-600"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear
            </button>
          </div>
          <p className="mt-1 text-xs text-zinc-500">
            Powers &ldquo;your usual&rdquo; requests while strictly honoring your latest diet & allergen settings.
          </p>

          <div className="mt-4 space-y-3 text-xs">
            <div>
              <p className="font-semibold text-zinc-700">Favorite Cuisines</p>
              {prefs && Object.keys(prefs.favorite_cuisines).length > 0 ? (
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {Object.entries(prefs.favorite_cuisines).map(([c, count]) => (
                    <span key={c} className="rounded-lg bg-orange-50 px-2.5 py-1 text-orange-700">
                      {c} ({count})
                    </span>
                  ))}
                </div>
              ) : (
                <p className="mt-1 text-zinc-400">No past orders yet.</p>
              )}
            </div>

            <div>
              <p className="font-semibold text-zinc-700">Past Ordered Dish IDs</p>
              {prefs && prefs.past_dish_ids.length > 0 ? (
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {prefs.past_dish_ids.map((id) => (
                    <span key={id} className="rounded-lg bg-zinc-100 px-2 py-0.5 font-mono text-zinc-700">
                      {id}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="mt-1 text-zinc-400">None recorded yet.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
