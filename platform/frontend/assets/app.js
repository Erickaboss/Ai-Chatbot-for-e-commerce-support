/* ── Shared app logic ─────────────────────────────────────────────────────── */

// ── Cart (localStorage) ───────────────────────────────────────────────────
const Cart = {
  get() { return JSON.parse(localStorage.getItem("cart") || "[]"); },
  save(items) { localStorage.setItem("cart", JSON.stringify(items)); Cart.updateBadge(); },
  add(product) {
    const items = Cart.get();
    const idx = items.findIndex(i => i.id === product.id && i.size === product.size);
    if (idx >= 0) items[idx].qty += 1;
    else items.push({ ...product, qty: 1 });
    Cart.save(items);
    showToast(`Added "${product.name.slice(0,30)}..." to cart 🛒`);
  },
  remove(id, size) {
    Cart.save(Cart.get().filter(i => !(i.id === id && i.size === size)));
  },
  updateQty(id, size, qty) {
    const items = Cart.get();
    const idx = items.findIndex(i => i.id === id && i.size === size);
    if (idx >= 0) { if (qty < 1) items.splice(idx, 1); else items[idx].qty = qty; }
    Cart.save(items);
  },
  count() { return Cart.get().reduce((s, i) => s + i.qty, 0); },
  total() { return Cart.get().reduce((s, i) => s + i.price * i.qty, 0); },
  updateBadge() {
    const b = document.getElementById("cart-badge");
    if (b) { const c = Cart.count(); b.textContent = c; b.style.display = c ? "flex" : "none"; }
  }
};

// ── Wishlist (localStorage) ───────────────────────────────────────────────
const Wishlist = {
  get() { return JSON.parse(localStorage.getItem("wishlist") || "[]"); },
  toggle(id) {
    const w = Wishlist.get();
    const idx = w.indexOf(id);
    if (idx >= 0) w.splice(idx, 1); else w.push(id);
    localStorage.setItem("wishlist", JSON.stringify(w));
    return idx < 0;
  },
  has(id) { return Wishlist.get().includes(id); }
};

// ── Toast ─────────────────────────────────────────────────────────────────
function showToast(msg, duration = 2500) {
  let t = document.getElementById("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.className = "toast"; document.body.appendChild(t); }
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(t._tid);
  t._tid = setTimeout(() => t.classList.remove("show"), duration);
}

// ── Chatbot Widget ────────────────────────────────────────────────────────
function initChatbot() {
  let sessionId = null, busy = false;

  const fab = document.createElement("button");
  fab.className = "chat-fab";
  fab.innerHTML = `🤖<span class="notif"></span>`;
  fab.title = "Chat with ShopBot";

  const win = document.createElement("div");
  win.className = "chat-window";
  win.innerHTML = `
    <div style="background:linear-gradient(135deg,#667eea,#764ba2);color:white;padding:14px 18px;display:flex;align-items:center;gap:10px;flex-shrink:0;">
      <div style="width:38px;height:38px;background:rgba(255,255,255,.22);border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:20px;">🛍️</div>
      <div style="flex:1"><div style="font-weight:700;font-size:15px;">ShopBot</div><div style="font-size:11px;opacity:.85;"><span style="display:inline-block;width:7px;height:7px;background:#4ade80;border-radius:50%;margin-right:5px;"></span>Online · AI Assistant</div></div>
      <button id="chat-close" style="background:rgba(255,255,255,.15);border:none;color:white;width:30px;height:30px;border-radius:8px;font-size:18px;display:flex;align-items:center;justify-content:center;cursor:pointer;">×</button>
    </div>
    <div id="chat-msgs" style="flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:10px;"></div>
    <div id="chat-quick" style="display:flex;flex-wrap:wrap;gap:5px;padding:6px 12px 4px;border-top:1px solid #f0f0f0;flex-shrink:0;"></div>
    <div style="padding:10px 12px 14px;border-top:1px solid #e5e7eb;display:flex;gap:8px;flex-shrink:0;">
      <input id="chat-input" type="text" placeholder="Ask about products, orders..." style="flex:1;padding:9px 14px;border:1.5px solid #e5e7eb;border-radius:20px;font-size:13px;outline:none;font-family:inherit;" />
      <button id="chat-send" style="width:38px;height:38px;background:linear-gradient(135deg,#667eea,#764ba2);border:none;border-radius:50%;color:white;font-size:16px;display:flex;align-items:center;justify-content:center;flex-shrink:0;">➤</button>
    </div>`;

  document.body.appendChild(fab);
  document.body.appendChild(win);

  const msgsEl  = win.querySelector("#chat-msgs");
  const inputEl = win.querySelector("#chat-input");
  const quickEl = win.querySelector("#chat-quick");

  // Quick replies
  const QUICK = ["Find products", "Track my order", "Return policy", "Size guide"];
  QUICK.forEach(q => {
    const b = document.createElement("button");
    b.textContent = q;
    b.style.cssText = "padding:4px 10px;background:#f5f3ff;border:1px solid #c4b5fd;border-radius:12px;font-size:11px;color:#5b21b6;cursor:pointer;";
    b.onclick = () => sendMsg(q);
    quickEl.appendChild(b);
  });

  function addMsg(role, text, ms) {
    const d = document.createElement("div");
    d.style.cssText = `display:flex;gap:7px;max-width:88%;align-self:${role==="user"?"flex-end":"flex-start"};${role==="user"?"flex-direction:row-reverse":""}`;
    const icon = document.createElement("div");
    icon.style.cssText = "width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0;margin-top:2px;";
    icon.style.background = role === "bot" ? "linear-gradient(135deg,#667eea,#764ba2)" : "#e5e7eb";
    icon.textContent = role === "bot" ? "🤖" : "👤";
    const wrap = document.createElement("div");
    wrap.style.cssText = "display:flex;flex-direction:column;gap:2px;";
    const bubble = document.createElement("div");
    bubble.style.cssText = `padding:9px 13px;border-radius:16px;font-size:13px;line-height:1.6;word-break:break-word;${role==="user"?"background:linear-gradient(135deg,#667eea,#764ba2);color:white;border-bottom-right-radius:4px":"background:#f1f3f5;color:#1a1a1a;border-bottom-left-radius:4px"}`;
    bubble.innerHTML = renderMd(text);
    wrap.appendChild(bubble);
    if (role === "bot" && ms !== undefined) {
      const t = document.createElement("span");
      t.style.cssText = "font-size:10px;color:#bbb;padding-left:5px;";
      t.textContent = ms < 1000 ? `${ms}ms` : `${(ms/1000).toFixed(1)}s`;
      wrap.appendChild(t);
    }
    d.appendChild(icon); d.appendChild(wrap);
    msgsEl.appendChild(d);
    msgsEl.scrollTop = msgsEl.scrollHeight;
  }

  let typingEl = null;
  function showTyping() {
    const d = document.createElement("div");
    d.style.cssText = "display:flex;gap:7px;align-self:flex-start;";
    d.innerHTML = `<div style="width:28px;height:28px;border-radius:50%;background:linear-gradient(135deg,#667eea,#764ba2);display:flex;align-items:center;justify-content:center;font-size:14px;flex-shrink:0;">🤖</div><div style="padding:10px 14px;background:#f1f3f5;border-radius:16px;border-bottom-left-radius:4px;display:flex;gap:4px;align-items:center;"><span style="width:6px;height:6px;background:#bbb;border-radius:50%;animation:bounce 1.2s infinite;display:inline-block;"></span><span style="width:6px;height:6px;background:#bbb;border-radius:50%;animation:bounce 1.2s .2s infinite;display:inline-block;"></span><span style="width:6px;height:6px;background:#bbb;border-radius:50%;animation:bounce 1.2s .4s infinite;display:inline-block;"></span></div>`;
    msgsEl.appendChild(d); typingEl = d;
    msgsEl.scrollTop = msgsEl.scrollHeight;
  }
  function hideTyping() { if (typingEl) { typingEl.remove(); typingEl = null; } }

  async function sendMsg(text) {
    const msg = (text || inputEl.value).trim();
    if (!msg || busy) return;
    inputEl.value = "";
    addMsg("user", msg);
    busy = true;
    showTyping();
    try {
      const r = await fetch(`/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: msg })
      });
      const d = await r.json();
      sessionId = d.session_id;
      hideTyping();
      addMsg("bot", d.reply, d.ms);
      fab.querySelector(".notif").style.display = "none";
    } catch {
      hideTyping();
      addMsg("bot", "Can't reach the server. Make sure the backend is running.");
    }
    busy = false;
    inputEl.focus();
  }

  fab.onclick = () => { win.classList.toggle("open"); if (win.classList.contains("open")) { inputEl.focus(); fab.querySelector(".notif").style.display = "none"; } };
  win.querySelector("#chat-close").onclick = () => win.classList.remove("open");
  win.querySelector("#chat-send").onclick = () => sendMsg();
  inputEl.addEventListener("keydown", e => { if (e.key === "Enter") sendMsg(); });

  // Welcome message
  addMsg("bot", "Hi! 👋 I'm **ShopBot**. Ask me to find products, track orders, or help with returns.");
}

// ── Markdown renderer ─────────────────────────────────────────────────────
function renderMd(text) {
  return text
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/\*\*(.+?)\*\*/g,"<b>$1</b>")
    .replace(/\*(.+?)\*/g,"<em>$1</em>")
    .replace(/`(.+?)`/g,"<code style='background:rgba(0,0,0,.07);padding:1px 4px;border-radius:3px;font-size:12px;'>$1</code>")
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g,"<a href='$2' style='color:#667eea;text-decoration:underline;' target='_self'>$1</a>")
    .replace(/\n/g,"<br>");
}

// ── Product emoji by category ─────────────────────────────────────────────
function categoryEmoji(cat) {
  const map = {
    "westernwear":"👗","indianwear":"🥻","footwear":"👠","watches":"⌚",
    "jewellery":"💍","fragrance":"🌸","lingerie":"🩱","fashion":"👔",
    "electronic":"📱","home":"🏠","auto":"🚗","default":"🛍️"
  };
  const k = (cat||"").toLowerCase();
  for (const [key, val] of Object.entries(map)) if (k.includes(key)) return val;
  return map.default;
}

// ── Init on load ──────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  Cart.updateBadge();
  initChatbot();
  // Add bounce keyframe if not present
  if (!document.getElementById("bounce-style")) {
    const s = document.createElement("style");
    s.id = "bounce-style";
    s.textContent = "@keyframes bounce{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-4px)}}";
    document.head.appendChild(s);
  }
});
