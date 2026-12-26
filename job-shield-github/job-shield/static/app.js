"use strict";
const $ = id => document.getElementById(id);
const SAMPLES = {
  scam: { company: "Global Data Solutions", email: "hr.globaldata@gmail.com", url: "",
    text: "Work from home data entry internship. Earn Rs 15000 per week with simple typing work, no experience required. Pay a refundable registration fee of 999 to confirm your seat. Directly selected without interview. Contact us on WhatsApp now!!!" },
  legit: { company: "Example Technologies", email: "", url: "",
    text: "We are hiring a Software Engineer to join our platform team. You will design and build backend services in Python and Go, review code, and collaborate with product and design. Requirements include a bachelor's degree in computer science and two years of experience. Interviews include a technical round and a team round. Apply through our careers page." },
};
function fill(s) { $("text").value = s.text; $("company").value = s.company; $("email").value = s.email; $("url").value = s.url; }
$("sample-scam").onclick = () => fill(SAMPLES.scam);
$("sample-legit").onclick = () => fill(SAMPLES.legit);

// Always build the page with textContent so text from users or the AI can never inject HTML.
function el(tag, text, parent) { const e = document.createElement(tag); if (text) e.textContent = text; if (parent) parent.appendChild(e); return e; }
function list(title, items, parent) {
  if (!items || !items.length) return;
  el("h3", title, parent);
  const ul = el("ul", "", parent);
  items.forEach(i => el("li", String(i), ul));
}

$("go").onclick = async () => {
  const btn = $("go");
  btn.disabled = true;
  $("status").textContent = "Researching… this can take up to a minute when AI research is on.";
  const box = $("result");
  try {
    const res = await fetch("/api/check", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("text").value, company: $("company").value, email: $("email").value, url: $("url").value }) });
    const d = await res.json();
    box.hidden = false; box.replaceChildren();
    if (!res.ok) { el("p", d.error || "Something went wrong.", box); return; }
    const color = d.score >= 60 ? "var(--bad)" : d.score >= 30 ? "var(--warn)" : "var(--ok)";
    const icon = d.score >= 60 ? "🚨 " : d.score >= 30 ? "⚠️ " : "✅ ";
    el("div", icon + d.verdict, box).className = "verdict";
    const bar = el("div", "", box); bar.className = "bar";
    const fill = el("div", "", bar); fill.style.width = d.score + "%"; fill.style.background = color;
    el("p", "Risk score: " + d.score + " / 100", box);
    if (d.ai) {
      el("h3", "AI research (" + d.ai.verdict + ", confidence " + d.ai.confidence + "%)", box);
      el("p", d.ai.summary || "", box);
      list("Red flags", d.ai.red_flags, box);
      list("Green flags", d.ai.green_flags, box);
      const srcs = (d.ai.sources || []).filter(s => /^https?:\/\//.test(s));
      if (srcs.length) {
        el("h3", "Sources", box);
        const ul = el("ul", "", box);
        srcs.forEach(s => { const a = el("a", s, el("li", "", ul)); a.href = s; a.target = "_blank"; a.rel = "noopener noreferrer"; });
      }
    } else if (d.ai_note) { el("p", d.ai_note, box).className = "muted"; }
    list("Red flags from automated checks", d.flags, box);
    if (!d.flags.length) el("p", "No obvious red flags were found, but always verify the company independently.", box);
  } catch (e) {
    box.hidden = false; box.textContent = "Network error. Is the server running?";
  } finally { btn.disabled = false; $("status").textContent = ""; }
};
