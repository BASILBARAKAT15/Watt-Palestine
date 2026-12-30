import { icon } from "./icons.js";
export const $ = (id) => document.getElementById(id);
export const esc = (x) =>
  String(x ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
export const fmt = (x) =>
  x == null
    ? "—"
    : Number(x).toLocaleString("en-US", { maximumFractionDigits: 2 });
export const money = (x) => (x == null ? "—" : x + " ₪");
export const months =
  "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split(
    " ",
  );
export const modes = {
  direct: "الاستهلاك",
  readings: "فرق القراءتين",
  month: "نهاية الشهر",
  devices: "الأجهزة",
  ml: "الذكاء الاصطناعي",
};
const colors = [
  "#245cf2",
  "#17b495",
  "#ffae30",
  "#835bea",
  "#f46666",
  "#17a5d4",
  "#8595af",
];
const dot = (i) => `<i class="dot" style="background:${colors[i]}"></i>`;
const item = (k, v, i) =>
  `<div class="item"><span>${i != null ? dot(i) : ""}${k}</span><b dir="auto">${v}</b></div>`;
const empty = (msg) => `<div class="empty">${msg}</div>`;
const svg = (body, h = 170) =>
  `<svg class="graph" viewBox="0 0 460 ${h}">${body}</svg>`;
const season = (m) => Math.floor((m % 12) / 3);
function trends(q, r, history) {
  const values = Array(12).fill(null);
  for (const { inputs: x, result: y } of [...history].sort((a, b) =>
    a.saved.localeCompare(b.saved),
  )) {
    if (
      x.location_id === q.location_id &&
      x.year == q.year &&
      x.demo === q.demo
    )
      values[x.month - 1] = +y.kwh;
  }
  if (r) values[q.month - 1] = +r.kwh;
  const names = ["الشتاء", "الربيع", "الصيف", "الخريف"],
    icons = ["snow", "flower", "sun", "leaf"];
  const avg = names.map((_, s) => {
    const entries = values.filter((v, i) => v != null && season(i + 1) === s);
    return entries.length
      ? entries.reduce((a, b) => a + b) / entries.length
      : null;
  });
  const max = Math.max(...avg, 1);
  const bars = avg
    .map((v, i) => {
      const x = 402 - i * 115,
        h = (v / max) * 98;
      return `<g tabindex="0"><title>${names[i]} · ${fmt(v)} kWh</title>
    <rect x="${x - 41}" y="2" width="82" height="142" rx="12" fill="${season(+q.month) === i ? "#eef4ff" : "#f8fafd"}"/>
    <rect x="${x - 22}" y="${135 - h}" width="44" height="${h}" rx="7" fill="${colors[i]}"/>
    <text x="${x}" y="${125 - h}" text-anchor="middle" fill="#24385a">${fmt(v)}</text></g>`;
    })
    .join("");
  $("seasons").innerHTML =
    svg(bars, 150) +
    `<div class="row">${names.map((n, i) => `<span style="width:25%;text-align:center;color:${colors[i]}">${icon(icons[i])} ${n}</span>`).join("")}</div>`;
  const note = values.every((v) => v == null)
    ? "احفظ توقعًا لعرض البيانات."
    : "متوسط kWh للأشهر المتاحة فقط.";
  $("seasons").innerHTML += empty(note);
  const high = Math.max(...values, 1);
  let line = "",
    last = null;
  values.forEach((v, i) => {
    const x = 24 + i * 37,
      y = 125 - (v / high) * 91;
    line += `<text x="${x}" y="151" font-size="12" fill="#60708b" text-anchor="middle">${i + 1}</text>`;
    if (v != null) {
      if (last != null)
        line += `<path d="M${x - 37} ${last}L${x} ${y}" stroke="#235af1" stroke-width="3"/>`;
      line += `<circle tabindex="0" cx="${x}" cy="${y}" r="6" fill="${i + 1 == q.month ? "#ff9c23" : "#235af1"}"><title>${months[i]} · ${fmt(v)} kWh</title></circle>`;
    }
    last = v == null ? null : y;
  });
  $("line").innerHTML =
    svg(
      '<path d="M16 35H444M16 80H444M16 125H444" stroke="#dee6f3" stroke-dasharray="5 4"/>' +
        line,
    ) +
    empty(
      "آخر تقدير لكل شهر للموقع نفسه مع التقدير الحالي · " +
        esc(q.year) +
        " · kWh",
    );
}
function donut(groups) {
  const total = Object.values(groups).reduce((a, b) => a + Number(b), 0);
  let offset = 0,
    rings = "",
    legend = "";
  Object.entries(groups).forEach(([name, v], i) => {
    const pct = (v / total) * 100;
    rings += `<circle tabindex="0" cx="230" cy="84" r="62" pathLength="100" transform="rotate(-90 230 84)" fill="none" stroke-width="23" stroke="${colors[i]}" stroke-dasharray="${pct} ${100 - pct}" stroke-dashoffset="-${offset}"><title>${name} ${fmt(pct)}%</title></circle>`;
    legend += `<span>${dot(i)}${name} · ${fmt(v)}</span>`;
    offset += pct;
  });
  $("donut").innerHTML = total
    ? svg(
        rings +
          `<text x="230" y="88" fill="#122343" text-anchor="middle">${fmt(total)} kWh</text>`,
      ) + `<div class="legend">${legend}</div>`
    : empty(
        'أضف أجهزتك لمعرفة حصة كل فئة من الاستهلاك.<button data-action="devices">إضافة الأجهزة ←</button>',
      );
}
function billChart(r) {
  if (!r?.energy) return "";
  const parts = [
    ["الطاقة", r.energy],
    ["الضريبة المضافة", r.tariff.vat_included ? null : r.tax],
    ["الرسوم", r.fees],
  ];
  const total = parts.reduce((s, [, v]) => s + Number(v), 0);
  if (total <= 0) return "";
  let edge = 460;
  return svg(
    parts
      .map(([label, value], i) => {
        const width = (Number(value) * 460) / total;
        edge -= width;
        return width
          ? `<rect tabindex="0" x="${edge}" width="${width}" y="2" height="11" fill="${colors[i]}"><title>${label} · ${money(value)} · ${fmt(width / 4.6)}%</title></rect>`
          : "";
      })
      .join(""),
    16,
  );
}
export function render(q, r, history) {
  const t = r?.tariff || {},
    p = r?.location;
  $("headline").textContent =
    r?.total == null && r?.energy != null
      ? "تكلفة الطاقة فقط"
      : "الفاتورة الشهرية المتوقعة";
  $("amount").innerHTML = `${r?.total ?? r?.energy ?? "—"} <small>₪</small>`;
  $("where").innerHTML =
    icon("pin") +
    esc(p?.name || $("local").value || "الموقع") +
    " · " +
    icon("calendar") +
    months[q.month - 1] +
    " " +
    esc(q.year);
  $("method").textContent = modes[q.mode];
  $("consumption").textContent = fmt(r?.kwh) + " kWh";
  $("rate").textContent = t.tiers?.length ? "شرائح" : (r?.price ?? "—") + " ₪";
  $("notices").innerHTML = (r?.notices || [])
    .map((n) => `<div class="note">${esc(n)}</div>`)
    .join("");
  $("bill").innerHTML =
    billChart(r) +
    item("تكلفة الطاقة", money(r?.energy), 0) +
    item(
      t.vat_included ? "الضريبة (مشمولة)" : "ضريبة القيمة المضافة",
      money(r?.tax),
      1,
    ) +
    item("الرسوم الإضافية", money(r?.fees), 2) +
    (r?.solar.credit ? item("رصيد التصدير", money(r.solar.credit), 3) : "") +
    item("إجمالي الفاتورة", money(r?.total));
  const proj = r?.projection || {},
    solar = r?.solar || {};
  $("projection").innerHTML =
    (proj.daily != null
      ? item("الاستهلاك الحالي", fmt(proj.current) + " kWh") +
        item("المتوسط اليومي", fmt(proj.daily) + " kWh") +
        item("المتبقي", fmt(proj.remaining) + " kWh") +
        item("تكلفة الطاقة المتبقية", money(proj.remaining_cost))
      : "") +
    (solar.saved_kwh != null
      ? item("استهلاك المنزل", fmt(r.household_kwh) + " kWh") +
        item("التوفير الشمسي", fmt(solar.saved_kwh) + " kWh") +
        item("وفر الطاقة بالشيكل", money(solar.savings))
      : "") +
    (r
      ? `<p>${esc(t.source_name)} · ${esc(t.publication_date || t.effective_from || "دون تاريخ محدد")} · ${t.vat_included ? "شامل الضريبة" : "قبل الضريبة"}</p>`
      : "");
  $("tips").innerHTML = r?.tips.length
    ? r.tips
        .map(
          (x) =>
            `<p>تقليل تشغيل ${esc(x.name)} بمقدار ${fmt(x.hours)} ساعة في يوم التشغيل يوفر نحو <b>${fmt(x.kwh)} kWh ${x.amount ? " · " + money(x.amount) : ""}</b> شهريًا.</p>`,
        )
        .join("") +
      "<small>كل اقتراح مستقل بسعر الطاقة المدخل، قبل أي ضريبة إضافية.</small>"
    : empty("تظهر اقتراحات التوفير حسب ساعات تشغيل أجهزتك.");
  donut(r?.groups || {});
  trends(q, r, history);
  $("save").disabled = $("print").disabled = !r;
}
