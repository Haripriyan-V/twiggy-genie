import Link from "next/link";
import {
  ArrowRight,
  Clock,
  Lock,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Store,
  UtensilsCrossed,
} from "lucide-react";

const CATEGORIES = [
  { name: "South Indian", desc: "Crisp dosas, idlis & filter coffee", tag: "Fast Prep" },
  { name: "Biryani", desc: "Aromatic Hyderabadi & Lucknowi pots", tag: "Chef Special" },
  { name: "North Indian", desc: "Rich curries, tandoor & naans", tag: "Popular" },
  { name: "Healthy", desc: "Protein bowls, salads & millet meals", tag: "Low Calorie" },
  { name: "Street Food", desc: "Chaat, vada pav & spicy snacks", tag: "Under ₹200" },
  { name: "Chinese", desc: "Wok-tossed noodles & dim sum", tag: "Hot & Spicy" },
  { name: "Desserts", desc: "Warm gulab jamun & artisan sweets", tag: "Sweet Cravings" },
  { name: "Seafood", desc: "Coastal curries & grilled specials", tag: "Fresh Catch" },
];

export default function LandingPage() {
  return (
    <div className="pb-20">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-[#ece7e1] bg-gradient-to-b from-white via-[#fff9f4] to-[#faf8f5] py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="grid items-center gap-12 lg:grid-cols-2">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-orange-50 px-3.5 py-1 text-xs font-semibold text-orange-700">
                <Sparkles className="h-3.5 w-3.5" />
                Authenticated MCP Commerce + AI Ordering
              </div>
              <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-zinc-900 sm:text-5xl lg:text-6xl">
                Tell Genie what you crave.{" "}
                <span className="text-orange-600">Ordered safely in seconds.</span>
              </h1>
              <p className="mt-5 max-w-xl text-base leading-relaxed text-zinc-600 sm:text-lg">
                Twiggy Genie pairs conversational AI with a hardened Model Context Protocol (MCP)
                commerce backend across 120 restaurants and 3,000 dishes—automatically enforcing
                your diet, allergens, budget, and delivery ETA before you confirm.
              </p>

              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  href="/chat"
                  className="inline-flex items-center gap-2 rounded-2xl bg-orange-600 px-6 py-3.5 text-sm font-semibold text-white shadow-md shadow-orange-600/20 transition hover:bg-orange-700"
                >
                  <MessageSquareText className="h-4 w-4" />
                  Start Ordering with Genie
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/restaurants"
                  className="inline-flex items-center gap-2 rounded-2xl border border-[#e5dfd7] bg-white px-6 py-3.5 text-sm font-semibold text-zinc-800 transition hover:border-orange-300 hover:bg-orange-50/40"
                >
                  <Store className="h-4 w-4 text-orange-600" />
                  Explore Restaurants
                </Link>
              </div>

              <div className="mt-8 flex flex-wrap items-center gap-6 text-xs font-medium text-zinc-500">
                <span className="flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-emerald-600" />
                  Strict Allergen & Diet Guardrails
                </span>
                <span className="flex items-center gap-1.5">
                  <Lock className="h-4 w-4 text-orange-600" />
                  Cryptographic Order Confirmation
                </span>
                <span className="flex items-center gap-1.5">
                  <Clock className="h-4 w-4 text-sky-600" />
                  Haversine Live ETA
                </span>
              </div>
            </div>

            {/* Interactive Example Card */}
            <div className="rounded-3xl border border-[#ece7e1] bg-white p-6 shadow-xl shadow-orange-950/5">
              <div className="flex items-center justify-between border-b border-[#f1ece6] pb-4">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-orange-600 text-white">
                    <Sparkles className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-zinc-900">Twiggy Genie Live Preview</p>
                    <p className="text-xs text-zinc-500">Streaming MCP Tool Orchestration</p>
                  </div>
                </div>
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
                  /mcp Authenticated
                </span>
              </div>

              <div className="mt-4 space-y-3 text-sm">
                <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-sm bg-zinc-900 px-4 py-2.5 text-white">
                  &ldquo;Order something spicy under ₹300 that arrives within 30 minutes. No peanuts.
                  I&apos;m vegetarian.&rdquo;
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {[
                    "search_restaurants",
                    "get_menu",
                    "add_to_cart",
                    "preview_order",
                  ].map((tool) => (
                    <span
                      key={tool}
                      className="rounded-lg border border-orange-200 bg-orange-50 px-2.5 py-1 font-mono text-[11px] text-orange-700"
                    >
                      ✓ {tool}
                    </span>
                  ))}
                </div>
                <div className="rounded-2xl rounded-bl-sm border border-[#ece7e1] bg-[#faf8f5] p-4 text-zinc-800">
                  <p className="font-semibold text-zinc-900">
                    Order Preview Ready — Confirm before placing
                  </p>
                  <p className="mt-1 text-xs text-zinc-600">
                    1x Spicy Veg Special · Total ₹125.60 · ETA 22 mins · Verified Veg & Peanut-Free
                  </p>
                  <div className="mt-3 flex gap-2">
                    <span className="rounded-lg bg-orange-600 px-3 py-1 text-xs font-semibold text-white">
                      Explicit Confirmation Required
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto mt-16 max-w-7xl px-4 sm:px-6">
        <div className="text-center">
          <h2 className="text-2xl font-bold tracking-tight text-zinc-900 sm:text-3xl">
            How Twiggy Genie Works
          </h2>
          <p className="mt-2 text-sm text-zinc-600">
            The same authenticated MCP tools power both our web app and external assistants like Claude Desktop & Cursor.
          </p>
        </div>
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {[
            {
              step: "01",
              title: "Set Your Safety Profile",
              desc: "Define veg, jain, eggetarian, or non-veg preferences, forbidden allergens, delivery coordinates, and budget.",
              icon: ShieldCheck,
            },
            {
              step: "02",
              title: "Chat or Connect via MCP",
              desc: "Genie calls authenticated MCP tools (`search_restaurants`, `get_menu`, `add_to_cart`) with deterministic backend guardrails.",
              icon: MessageSquareText,
            },
            {
              step: "03",
              title: "Preview, Confirm & Track",
              desc: "Review a signed order preview with Haversine ETA, explicitly confirm, and watch live kitchen-to-doorstep updates.",
              icon: UtensilsCrossed,
            },
          ].map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.step}
                className="rounded-2xl border border-[#ece7e1] bg-white p-6 shadow-xs transition hover:-translate-y-0.5 hover:shadow-md"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-orange-600">
                    STEP {card.step}
                  </span>
                  <Icon className="h-5 w-5 text-orange-600" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-zinc-900">{card.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-zinc-600">{card.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Featured Categories */}
      <section className="mx-auto mt-16 max-w-7xl px-4 sm:px-6">
        <div className="flex items-end justify-between">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-zinc-900">
              Featured Food Categories
            </h2>
            <p className="mt-1 text-sm text-zinc-600">
              Across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai & Pune.
            </p>
          </div>
          <Link
            href="/restaurants"
            className="text-sm font-semibold text-orange-600 hover:text-orange-700"
          >
            View all 120 restaurants →
          </Link>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {CATEGORIES.map((cat) => (
            <Link
              key={cat.name}
              href={`/restaurants?cuisine=${encodeURIComponent(cat.name)}`}
              className="group rounded-2xl border border-[#ece7e1] bg-white p-5 shadow-xs transition hover:border-orange-300 hover:shadow-md"
            >
              <span className="inline-block rounded-full bg-orange-50 px-2.5 py-0.5 text-[11px] font-semibold text-orange-700">
                {cat.tag}
              </span>
              <h3 className="mt-3 text-base font-bold text-zinc-900 group-hover:text-orange-600">
                {cat.name}
              </h3>
              <p className="mt-1 text-xs text-zinc-500">{cat.desc}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
