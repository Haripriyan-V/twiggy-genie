import React from "react";
import { Flame, Leaf } from "lucide-react";

export function DietBadge({
  vegType,
  jainFriendly,
}: {
  vegType: string;
  jainFriendly?: boolean;
}) {
  const color =
    vegType === "veg"
      ? "border-emerald-600 text-emerald-700 bg-emerald-50"
      : vegType === "egg"
        ? "border-amber-600 text-amber-700 bg-amber-50"
        : "border-rose-600 text-rose-700 bg-rose-50";

  return (
    <span className="inline-flex items-center gap-1.5">
      <span
        className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[10px] font-semibold uppercase ${color}`}
      >
        <span className="h-1.5 w-1.5 rounded-full bg-current" />
        {vegType}
      </span>
      {jainFriendly && (
        <span className="inline-flex items-center gap-0.5 rounded-md border border-teal-200 bg-teal-50 px-1.5 py-0.5 text-[10px] font-semibold text-teal-700">
          <Leaf className="h-2.5 w-2.5" />
          Jain
        </span>
      )}
    </span>
  );
}

export function SpiceIndicator({ level }: { level: number }) {
  if (level <= 0) return <span className="text-[11px] text-zinc-400">Mild</span>;
  return (
    <span className="inline-flex items-center gap-0.5 text-[11px] font-medium text-orange-600">
      <Flame className="h-3 w-3 fill-orange-500" />
      {level}/5
    </span>
  );
}
