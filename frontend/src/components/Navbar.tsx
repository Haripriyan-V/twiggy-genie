"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ChefHat,
  LogOut,
  Menu,
  MessageSquareText,
  PackageCheck,
  ShoppingBag,
  Sparkles,
  Store,
  User as UserIcon,
  Users,
  X,
} from "lucide-react";
import { useApp } from "@/components/AppProvider";

export function Navbar() {
  const { user, cart, logout } = useApp();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { href: "/chat", label: "Genie AI", icon: MessageSquareText },
    { href: "/restaurants", label: "Restaurants", icon: Store },
    { href: "/orders", label: "Orders", icon: PackageCheck },
    { href: "/group", label: "Group Order", icon: Users },
  ];

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  return (
    <header className="sticky top-0 z-40 border-b border-[#ece7e1] bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-orange-500 to-rose-500 text-white shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight text-zinc-900">
              Twiggy <span className="text-orange-600">Genie</span>
            </span>
            <span className="ml-2 hidden rounded-full bg-orange-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-orange-700 sm:inline-block">
              MCP Powered
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-orange-50 text-orange-700"
                    : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          {user ? (
            <>
              <Link
                href="/checkout"
                className="relative flex items-center gap-1.5 rounded-xl border border-[#ece7e1] bg-white px-3 py-2 text-sm font-medium text-zinc-800 shadow-xs transition hover:border-orange-300"
              >
                <ShoppingBag className="h-4 w-4 text-orange-600" />
                <span>Cart</span>
                {cart && cart.item_count > 0 && (
                  <span className="rounded-full bg-orange-600 px-1.5 py-0.5 text-[11px] font-bold text-white">
                    {cart.item_count}
                  </span>
                )}
              </Link>
              <Link
                href="/profile"
                className="flex items-center gap-2 rounded-xl border border-[#ece7e1] bg-[#faf8f5] px-3 py-1.5 text-sm font-medium text-zinc-800 hover:border-orange-300"
              >
                <UserIcon className="h-4 w-4 text-zinc-500" />
                <span className="max-w-[110px] truncate">{user.full_name}</span>
                <span className="rounded-md bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-emerald-700">
                  {user.diet}
                </span>
              </Link>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="rounded-xl p-2 text-zinc-500 transition hover:bg-zinc-100 hover:text-zinc-900"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="rounded-xl px-4 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-100"
              >
                Log in
              </Link>
              <Link
                href="/signup"
                className="rounded-xl bg-orange-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-orange-700"
              >
                Get Started
              </Link>
            </>
          )}
        </div>

        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="rounded-xl p-2 text-zinc-700 md:hidden"
          aria-label="Toggle menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-[#ece7e1] bg-white px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-zinc-700 hover:bg-orange-50"
                >
                  <Icon className="h-4 w-4 text-orange-600" />
                  {item.label}
                </Link>
              );
            })}
            <hr className="my-2 border-[#ece7e1]" />
            {user ? (
              <>
                <Link
                  href="/checkout"
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center justify-between rounded-xl px-3 py-2 text-sm font-medium text-zinc-800 hover:bg-orange-50"
                >
                  <span className="flex items-center gap-2">
                    <ShoppingBag className="h-4 w-4 text-orange-600" />
                    Cart
                  </span>
                  <span className="rounded-full bg-orange-600 px-2 py-0.5 text-xs text-white">
                    {cart?.item_count ?? 0}
                  </span>
                </Link>
                <Link
                  href="/profile"
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-zinc-800 hover:bg-orange-50"
                >
                  <ChefHat className="h-4 w-4 text-orange-600" />
                  Profile ({user.diet})
                </Link>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 rounded-xl px-3 py-2 text-left text-sm font-medium text-rose-600 hover:bg-rose-50"
                >
                  <LogOut className="h-4 w-4" />
                  Log out
                </button>
              </>
            ) : (
              <div className="flex gap-2 pt-1">
                <Link
                  href="/login"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 rounded-xl border border-[#ece7e1] py-2 text-center text-sm font-medium"
                >
                  Log in
                </Link>
                <Link
                  href="/signup"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 rounded-xl bg-orange-600 py-2 text-center text-sm font-semibold text-white"
                >
                  Sign up
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
