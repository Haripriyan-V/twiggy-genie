"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Users } from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { groupApi } from "@/lib/api";

export default function GroupOrderHomePage() {
  const router = useRouter();
  const { user } = useApp();
  const [title, setTitle] = useState("Team Lunch Order");
  const [restaurantId, setRestaurantId] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      router.push("/login");
      return;
    }
    setError(null);
    try {
      const session = await groupApi.create(title, restaurantId || undefined);
      router.push(`/group/${session.share_code}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create group order");
    }
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      <div className="rounded-3xl border border-[#ece7e1] bg-white p-8 shadow-xs">
        <div className="flex items-center gap-2 text-orange-600">
          <Users className="h-5 w-5" />
          <span className="text-xs font-bold uppercase tracking-wider">Group Ordering</span>
        </div>
        <h1 className="mt-2 text-2xl font-bold text-zinc-900">Start or Join a Group Order</h1>
        <p className="mt-1 text-sm text-zinc-500">
          Share a link with teammates so everyone can add dishes before you import into checkout.
        </p>

        {error && (
          <div className="mt-4 rounded-xl bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleCreate} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-zinc-700">Group Name</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-zinc-700">
              Restaurant ID (optional, e.g. R001)
            </label>
            <input
              value={restaurantId}
              onChange={(e) => setRestaurantId(e.target.value)}
              placeholder="Auto-locks to first added dish if blank"
              className="mt-1 w-full rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm"
            />
          </div>
          <button
            type="submit"
            className="w-full rounded-xl bg-orange-600 py-3 text-sm font-semibold text-white hover:bg-orange-700"
          >
            Create Group Session
          </button>
        </form>

        <div className="mt-8 border-t border-[#ece7e1] pt-6">
          <label className="block text-xs font-semibold text-zinc-700">
            Already have a share code?
          </label>
          <div className="mt-2 flex gap-2">
            <input
              value={joinCode}
              onChange={(e) => setJoinCode(e.target.value)}
              placeholder="GRP-XXXXXX"
              className="flex-1 rounded-xl border border-[#e5dfd7] px-3.5 py-2 text-sm uppercase"
            />
            <button
              type="button"
              onClick={() => joinCode && router.push(`/group/${joinCode.trim()}`)}
              className="rounded-xl border border-[#e5dfd7] px-4 py-2 text-sm font-semibold hover:bg-zinc-50"
            >
              Join
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
