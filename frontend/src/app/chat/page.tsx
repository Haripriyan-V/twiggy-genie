"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  History,
  Mic,
  MicOff,
  Plus,
  Send,
  ShieldCheck,
  Sparkles,
  Volume2,
  VolumeX,
  Wrench,
} from "lucide-react";
import { useApp } from "@/components/AppProvider";
import { CartPanel } from "@/components/CartPanel";
import { agentApi } from "@/lib/api";
import type { ChatMessageItem, ToolCallTrace } from "@/types";

const QUICK_PROMPTS = [
  "Order something spicy under ₹300 that arrives in 30 minutes",
  "Mujhe ₹300 ke andar spicy veg food chahiye",
  "Show my cart",
  "My usual order",
];

function ToolTraceAccordion({ tools }: { tools: ToolCallTrace[] }) {
  const [open, setOpen] = useState(false);
  if (!tools || tools.length === 0) return null;

  return (
    <div className="mt-2.5 rounded-xl border border-[#ece7e1] bg-white/80 text-xs">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between px-3 py-2 font-medium text-zinc-700 hover:text-orange-600"
      >
        <span className="flex items-center gap-1.5">
          <Wrench className="h-3.5 w-3.5 text-orange-600" />
          {tools.length} MCP Tool Call{tools.length > 1 ? "s" : ""} Executed
          <span className="flex gap-1">
            {tools.map((t, i) => (
              <span
                key={i}
                className="rounded bg-orange-50 px-1.5 py-0.5 font-mono text-[10px] text-orange-700"
              >
                {t.tool_name}
              </span>
            ))}
          </span>
        </span>
        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
      </button>
      {open && (
        <div className="space-y-2 border-t border-[#ece7e1] p-3">
          {tools.map((t, i) => (
            <div key={i} className="rounded-lg bg-[#faf8f5] p-2.5 font-mono text-[11px]">
              <div className="flex items-center justify-between font-semibold text-zinc-800">
                <span>{t.tool_name}</span>
                <span className={t.success ? "text-emerald-600" : "text-rose-600"}>
                  {t.success ? "OK" : "REJECTED"}
                </span>
              </div>
              <div className="mt-1 text-zinc-500">
                args: {JSON.stringify(t.arguments)}
              </div>
              <div className="mt-0.5 text-zinc-600">
                result: {JSON.stringify(t.result_summary)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ChatPage() {
  const router = useRouter();
  const { user, setCart, loadingAuth } = useApp();
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [conversations, setConversations] = useState<
    Array<{ id: string; title: string; updated_at: string }>
  >([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [stageText, setStageText] = useState<string | null>(null);
  const [liveTools, setLiveTools] = useState<ToolCallTrace[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [listening, setListening] = useState(false);
  const [ttsEnabled, setTtsEnabled] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!loadingAuth && !user) {
      router.push("/login");
    } else if (user) {
      agentApi.conversations().then(setConversations).catch(() => {});
    }
  }, [user, loadingAuth, router]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, liveTools, streaming]);

  const loadConversation = async (id: string) => {
    setError(null);
    try {
      const data = await agentApi.getConversation(id);
      setConversationId(data.id);
      setMessages(
        data.messages.map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          tool_calls: m.tool_calls,
        }))
      );
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load conversation");
    }
  };

  const sendMessage = async (textToSend?: string) => {
    const msg = (textToSend ?? input).trim();
    if (!msg || streaming) return;
    setError(null);
    if (!textToSend) setInput("");

    const userItem: ChatMessageItem = {
      id: `u_${Date.now()}`,
      role: "user",
      content: msg,
    };
    const assistantId = `a_${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      userItem,
      { id: assistantId, role: "assistant", content: "" },
    ]);
    setStreaming(true);
    setLiveTools([]);
    setStageText("Thinking...");

    try {
      let accText = "";
      await agentApi.streamChat(msg, conversationId, {
        onStatus: (s) => setStageText(s),
        onToolCall: (tc) => setLiveTools((prev) => [...prev, tc]),
        onToken: (chunk) => {
          accText += chunk;
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantId ? { ...m, content: accText } : m))
          );
        },
        onDone: (res) => {
          setConversationId(res.conversation_id);
          if (res.cart) setCart(res.cart);
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId
                ? {
                    ...m,
                    content: res.reply,
                    tool_calls: res.tool_calls,
                    preview: res.pending_preview,
                    order: res.order,
                    requires_high_value_confirmation:
                      res.requires_high_value_confirmation,
                  }
                : m
            )
          );
          agentApi.conversations().then(setConversations).catch(() => {});
          if (ttsEnabled && typeof window !== "undefined" && "speechSynthesis" in window) {
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(new SpeechSynthesisUtterance(res.reply.replace(/\*\*/g, "")));
          }
        },
      });
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to reach Genie");
      setMessages((prev) => prev.filter((m) => m.id !== assistantId));
    } finally {
      setStreaming(false);
      setStageText(null);
      setLiveTools([]);
    }
  };

  const toggleVoice = () => {
    if (typeof window === "undefined") return;
    const SpeechRec =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setError("Voice input requires a browser supporting Web Speech API (Chrome/Edge).");
      return;
    }
    if (listening) {
      setListening(false);
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "en-IN";
    rec.interimResults = false;
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    rec.onresult = (event: any) => {
      const transcript = event.results?.[0]?.[0]?.transcript;
      if (transcript) {
        setInput(transcript);
      }
    };
    rec.start();
  };

  if (!user) return null;

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Conversation History Sidebar */}
        <aside className="hidden lg:col-span-3 lg:block">
          <div className="rounded-2xl border border-[#ece7e1] bg-white p-4 shadow-xs">
            <button
              onClick={() => {
                setConversationId(null);
                setMessages([]);
              }}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-orange-600 px-3 py-2.5 text-sm font-semibold text-white hover:bg-orange-700"
            >
              <Plus className="h-4 w-4" />
              New Genie Chat
            </button>

            <div className="mt-4 rounded-xl bg-[#faf8f5] p-3 text-xs">
              <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
                <ShieldCheck className="h-4 w-4" />
                Active Guardrails
              </div>
              <p className="mt-1 text-zinc-600">
                City: <strong>{user.city}</strong> · Diet:{" "}
                <strong className="uppercase">{user.diet}</strong>
              </p>
              <p className="text-zinc-600">
                Excluded: {user.allergens.length ? user.allergens.join(", ") : "None"}
              </p>
            </div>

            <div className="mt-4">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                <History className="h-3.5 w-3.5" />
                Recent Chats
              </div>
              <div className="mt-2 space-y-1 max-h-80 overflow-y-auto">
                {conversations.length === 0 ? (
                  <p className="text-xs text-zinc-400 py-2">No saved conversations yet.</p>
                ) : (
                  conversations.map((c) => (
                    <button
                      key={c.id}
                      onClick={() => loadConversation(c.id)}
                      className={`w-full truncate rounded-xl px-3 py-2 text-left text-xs transition ${
                        conversationId === c.id
                          ? "bg-orange-50 font-semibold text-orange-700"
                          : "text-zinc-600 hover:bg-zinc-100"
                      }`}
                    >
                      {c.title}
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>
        </aside>

        {/* Main Chat Area */}
        <section className="lg:col-span-5 xl:col-span-6 flex flex-col rounded-2xl border border-[#ece7e1] bg-white shadow-xs h-[calc(100vh-120px)] min-h-[540px]">
          <div className="flex items-center justify-between border-b border-[#ece7e1] px-5 py-3.5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-orange-600 text-white">
                <Sparkles className="h-4 w-4" />
              </div>
              <div>
                <h1 className="text-sm font-bold text-zinc-900">Twiggy Genie Assistant</h1>
                <p className="text-[11px] text-zinc-500">
                  Connected via Authenticated Streamable HTTP `/mcp`
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setTtsEnabled(!ttsEnabled)}
              title="Toggle voice readback"
              className={`rounded-xl p-2 text-xs transition ${
                ttsEnabled ? "bg-orange-50 text-orange-600" : "text-zinc-400 hover:bg-zinc-100"
              }`}
            >
              {ttsEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 && (
              <div className="rounded-2xl border border-dashed border-[#ece7e1] bg-[#faf8f5] p-6 text-center">
                <Bot className="mx-auto h-8 w-8 text-orange-600" />
                <h2 className="mt-2 text-base font-bold text-zinc-900">
                  Hi {user.full_name.split(" ")[0]}, what can I order for you?
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  Try natural language or Hinglish—every step runs real MCP tools and waits for your confirmation.
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  {QUICK_PROMPTS.map((qp) => (
                    <button
                      key={qp}
                      onClick={() => sendMessage(qp)}
                      className="rounded-full border border-[#e5dfd7] bg-white px-3 py-1.5 text-xs font-medium text-zinc-700 hover:border-orange-400 hover:text-orange-700"
                    >
                      {qp}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[90%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                    m.role === "user"
                      ? "rounded-br-sm bg-zinc-900 text-white"
                      : "rounded-bl-sm border border-[#ece7e1] bg-[#faf8f5] text-zinc-800"
                  }`}
                >
                  {m.content || (streaming ? "..." : "")}
                </div>

                {m.role === "assistant" && m.tool_calls && (
                  <div className="max-w-[90%] w-full">
                    <ToolTraceAccordion tools={m.tool_calls} />
                  </div>
                )}

                {m.preview && (
                  <div className="mt-2.5 w-full max-w-[90%] rounded-2xl border border-orange-200 bg-orange-50/60 p-4 text-xs">
                    <div className="flex items-center justify-between font-bold text-zinc-900">
                      <span>Order Preview Ready</span>
                      <span className="font-mono text-[10px] text-orange-700">
                        {m.preview.confirmation_id}
                      </span>
                    </div>
                    <p className="mt-1 text-zinc-600">
                      {m.preview.restaurant_name} · Total ₹{m.preview.total_amount.toFixed(2)} · ETA{" "}
                      {m.preview.eta_minutes} mins
                    </p>
                    {m.requires_high_value_confirmation && (
                      <div className="mt-2 flex items-center gap-1.5 rounded-lg bg-amber-100 px-2.5 py-1.5 text-amber-900">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                        Total exceeds ₹2,000. Explicit confirmation required.
                      </div>
                    )}
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        disabled={streaming}
                        onClick={() =>
                          sendMessage(
                            m.requires_high_value_confirmation
                              ? "Yes, I confirm placing this order above ₹2,000."
                              : "Yes, place my order."
                          )
                        }
                        className="rounded-xl bg-orange-600 px-3.5 py-2 font-semibold text-white hover:bg-orange-700"
                      >
                        {m.requires_high_value_confirmation
                          ? "Confirm ₹2,000+ Order"
                          : "Confirm & Place Order"}
                      </button>
                      <Link
                        href="/checkout"
                        className="rounded-xl border border-[#e5dfd7] bg-white px-3.5 py-2 font-semibold text-zinc-700 hover:bg-zinc-50"
                      >
                        Full Checkout Page
                      </Link>
                    </div>
                  </div>
                )}

                {m.order && (
                  <div className="mt-2.5 w-full max-w-[90%] rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-xs">
                    <div className="flex items-center gap-1.5 font-bold text-emerald-800">
                      <CheckCircle2 className="h-4 w-4" />
                      Order Placed: {m.order.id} ({m.order.status})
                    </div>
                    <Link
                      href={`/orders/${m.order.id}`}
                      className="mt-2 inline-block font-semibold text-emerald-700 underline"
                    >
                      Track live order status →
                    </Link>
                  </div>
                )}
              </div>
            ))}

            {streaming && (
              <div className="rounded-xl border border-orange-100 bg-orange-50/50 px-3.5 py-2.5 text-xs text-orange-800">
                <p className="font-medium">{stageText || "Calling MCP tools..."}</p>
                {liveTools.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {liveTools.map((lt, idx) => (
                      <span
                        key={idx}
                        className="rounded bg-white px-2 py-0.5 font-mono text-[10px] text-orange-700 shadow-2xs"
                      >
                        ✓ {lt.tool_name}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}

            {error && (
              <div className="rounded-xl bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
                {error}
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="border-t border-[#ece7e1] p-3.5 flex items-center gap-2"
          >
            <button
              type="button"
              onClick={toggleVoice}
              title="Voice input"
              className={`rounded-xl border p-2.5 transition ${
                listening
                  ? "border-rose-500 bg-rose-50 text-rose-600"
                  : "border-[#e5dfd7] text-zinc-600 hover:bg-zinc-50"
              }`}
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask Genie (e.g., spicy veg under ₹300 in 30 mins)..."
              className="flex-1 rounded-xl border border-[#e5dfd7] px-3.5 py-2.5 text-sm focus:border-orange-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={streaming || !input.trim()}
              className="flex items-center gap-1.5 rounded-xl bg-orange-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-orange-700 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </section>

        {/* Live Cart Panel */}
        <aside className="lg:col-span-4 xl:col-span-3">
          <CartPanel compact />
        </aside>
      </div>
    </div>
  );
}
