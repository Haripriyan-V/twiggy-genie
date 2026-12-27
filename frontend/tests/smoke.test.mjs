import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";

const SRC_APP = path.resolve(process.cwd(), "src", "app");

const REQUIRED_PAGES = [
  "page.tsx",
  "signup/page.tsx",
  "login/page.tsx",
  "onboarding/page.tsx",
  "profile/page.tsx",
  "chat/page.tsx",
  "restaurants/page.tsx",
  "restaurants/[id]/page.tsx",
  "checkout/page.tsx",
  "orders/page.tsx",
  "orders/[id]/page.tsx",
  "group/page.tsx",
  "group/[code]/page.tsx",
];

for (const rel of REQUIRED_PAGES) {
  const full = path.join(SRC_APP, rel);
  assert.ok(fs.existsSync(full), `Missing required page: ${rel}`);
}

const apiLib = fs.readFileSync(path.resolve(process.cwd(), "src", "lib", "api.ts"), "utf-8");
assert.ok(!apiLib.includes("ANTHROPIC_API_KEY"), "No server secrets in frontend");
assert.ok(apiLib.includes("/agent/chat/stream"), "SSE streaming endpoint wired");
assert.ok(apiLib.includes("/orders/preview"), "Preview confirmation flow wired");

console.log(`Frontend smoke test PASSED (${REQUIRED_PAGES.length} pages verified).`);
