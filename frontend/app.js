import { $, esc, render, months, fmt, money, modes } from "./charts.js";
const all = (s) => [...document.querySelectorAll(s)];
const show = (id, on) => ($(id).hidden = !on);
const num = (x) =>
  x
    .trim()
    .replace(/[٠-٩۰-۹]/g, (c) => c.charCodeAt(0) % 16)
    .replace("٫", ".") || null;
const val = (id) => num($(id).value);
const checked = (id) => $(id).checked;
const norm = (x) =>
  x
    .toLowerCase()
    .normalize("NFKC")
    .replace(/[\sـً-ْٰ]/g, "")
    .replace(/[أإآٱ]/g, "ا");
const opt = (v, t = v) => `<option value="${esc(v)}">${esc(t)}</option>`;
const button = (action, label) =>
  `<button type="button" data-action="${action}">${label}</button>`;
const choice = (id, title, items) =>
  `<label>${title}<select id="${id}">${opt("", "غير محدد") + items.map((x) => opt(x)).join("")}</select></label>`;
const field = (id, title, step = false) =>
  `<label>${title}<div class="${step ? "step" : ""}">${step ? button("plus", "＋") : ""}<input id="${id}" inputmode="decimal" placeholder="—">${step ? button("minus", "−") : ""}</div></label>`;
const extras = {
  area_m2: "مساحة المنزل (م²)",
  rooms: "عدد الغرف",
  household_size: "أفراد الأسرة",
  ac_units: "عدد المكيفات",
  appliances: "عدد الأجهزة",
};
const solar = {
  capacity: "القدرة المثبتة (kW)",
  generated: "الإنتاج (kWh)",
  used: "استهلاك ذاتي (kWh)",
  exported: "التصدير (kWh)",
  imported: "الاستيراد (kWh)",
  agreement_price: "تعويض متفق عليه (₪/kWh)",
};
$("extra").innerHTML =
  choice("home_type", "نوع السكن", [
    "شقة",
    "منزل مستقل",
    "فيلا",
    "منزل ريفي",
    "أخرى",
  ]) +
  Object.entries(extras)
    .map(([k, v]) => field(k, v, k !== "area_m2"))
    .join("") +
  choice("heating_type", "نوع التدفئة", [
    "كهرباء",
    "غاز",
    "ديزل",
    "مكيف",
    "حطب",
    "تدفئة مركزية",
    "بدون تدفئة",
  ]) +
  choice("water_heater", "سخان مياه كهربائي", ["نعم", "لا"]) +
  choice("solar_panels", "ألواح شمسية", ["نعم", "لا"]);
$("sunFields").innerHTML = Object.entries(solar)
  .map(([k, v]) => field(k, v))
  .join("");
$("month").innerHTML = months.map((m, i) => opt(i + 1, m)).join("");
const titles = {
  direct: "حساب الفاتورة من الاستهلاك",
  month: "توقع فاتورة نهاية الشهر",
  devices: "التوقع حسب الأجهزة المنزلية",
  ml: "التوقع باستخدام الذكاء الاصطناعي",
};
let places = [],
  catalog = [],
  rates = [],
  models = [],
  history = [],
  mode = "direct",
  place = null,
  revision = 0,
  timer,
  toastTimer,
  editing = null,
  governors = [];
const english = [
  "Jenin",
  "Tubas Northern Jordan Valley",
  "Tulkarm",
  "Nablus",
  "Qalqilya",
  "Salfit",
  "Ramallah Al Bireh",
  "Jericho Jordan Valley",
  "Jerusalem",
  "Bethlehem",
  "Hebron",
  "North Gaza",
  "Gaza",
  "Deir al Balah",
  "Khan Yunis",
  "Rafah",
];
const aliases = Object.fromEntries(
  "جنين|طوباس والأغوار الشمالية|طولكرم|نابلس|قلقيلية|سلفيت|رام الله والبيرة|أريحا والأغوار|القدس|بيت لحم|الخليل|شمال غزة|غزة|دير البلح|خان يونس|رفح"
    .split("|")
    .map((x, i) => [x, english[i]]),
);
async function api(path, data, method = data ? "POST" : "GET") {
  const res = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : null,
  });
  const result = await res.json();
  if (!res.ok) throw Error(result.detail || "تعذّر تنفيذ الطلب");
  return result;
}
function toast(msg) {
  $("toast").textContent = msg;
  show("toast", true);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => show("toast", false), 3000);
}
function combo(id) {
  const el = $(id),
    menu = el.nextElementSibling,
    gov = id === "gov";
  function draw(term) {
    const list = gov
      ? governors.map((name) => ({ name, english: aliases[name] }))
      : places.filter((p) => p.governorate === $("gov").value);
    const rows = list.filter((p) =>
      norm(p.name + p.english + (p.id || "")).includes(norm(term)),
    );
    menu.innerHTML =
      rows
        .map(
          (p) =>
            `<button type="button">${esc(p.name)}${gov ? "" : `<small>${esc(p.english)} · ${esc(p.id)} · ${esc(p.name_status)}</small>`}</button>`,
        )
        .join("") || "<p>لا توجد نتائج</p>";
    [...menu.querySelectorAll("button")].forEach((b, i) => {
      b.onmousedown = (e) => e.preventDefault();
      b.onclick = (e) => {
        e.preventDefault();
        if (gov) {
          $("local").value = "";
          place = null;
        } else place = rows[i];
        el.value = rows[i].name;
        menu.innerHTML = "";
        el.blur();
        $("tariff").value = "manual";
        sync();
        schedule();
      };
    });
  }
  el.onfocus = () => {
    el.select();
    draw("");
  };
  el.onclick = () => draw("");
  el.oninput = () => {
    place = null;
    if (gov) $("local").value = "";
    $("tariff").value = "manual";
    draw(el.value);
  };
  el.onkeydown = (e) => {
    if (["Enter", "ArrowDown"].includes(e.key)) {
      e.preventDefault();
      const b = menu.querySelector("button");
      if (e.key === "Enter") b?.click();
      else b?.focus();
    }
  };
  el.parentElement.onfocusout = (e) => {
    if (!el.parentElement.contains(e.relatedTarget)) menu.innerHTML = "";
  };
}
function device(d) {
  const box = document.createElement("div");
  box.className = "device";
  box.dataset.category = d.category;
  const fields = {
    name: "اسم الجهاز",
    power: "القدرة (واط)",
    quantity: "العدد",
    hours: "ساعة يوميًا",
    days: "أيام الشهر",
    duty: "نسبة التشغيل (%)",
  };
  const data = { quantity: 1, days: val("period_days"), duty: 100, ...d };
  box.innerHTML =
    `<div class="row full"><label class="switch"><input type="checkbox" ${d.enabled === false ? "" : "checked"}>مفعّل</label>${button("copy", "تكرار") + button("remove", "إزالة")}</div>` +
    Object.entries(fields)
      .map(
        ([k, label]) =>
          `<label>${label}<input data-key="${k}" value="${esc(data[k])}" inputmode="${k === "name" ? "text" : "decimal"}"></label>`,
      )
      .join("");
  $("devices").append(box);
}
function readRow(row) {
  return Object.fromEntries(
    [...row.querySelectorAll("[data-key]")].map((input) => [
      input.dataset.key,
      input.dataset.key === "name" ? input.value : num(input.value),
    ]),
  );
}
function readDevice(row) {
  return {
    ...readRow(row),
    category: row.dataset.category,
    enabled: row.querySelector("input").checked,
  };
}
function tier(t) {
  $("tiers").insertAdjacentHTML(
    "beforeend",
    `<div class="tier">${["من", "إلى", "سعر ₪"]
      .map((x, i) => {
        const k = ["start", "end", "price"][i];
        return `<label>${x}<input data-key="${k}" inputmode="decimal" value="${esc(t[k])}"></label>`;
      })
      .join("")}${button("remove", "حذف")}</div>`,
  );
}
function sync() {
  const post = val("meter") === "postpaid",
    ref =
      place &&
      place.code !== "CHECK" &&
      ((post && place.code === "GEN25") ||
        (val("meter") === "prepaid" && place.reference));
  const opts = $("tariff").options;
  opts[0].hidden = post;
  opts[1].hidden = !post;
  opts[2].hidden = !ref;
  opts[3].hidden = !rates.some((x) => x.verification_status === "verified");
  if (opts[$("tariff").selectedIndex]?.hidden)
    $("tariff").value = post ? "tiers" : "manual";
  const manual = val("tariff") === "manual",
    historic = val("tariff") === "reference";
  $("local").disabled = !governors.includes($("gov").value);
  $("placeNote").textContent =
    place?.name_status === "تعريب تقريبي"
      ? place.english + " · تعريب تقريبي · " + place.id
      : "";
  show("priceRow", !post && val("tariff") !== "verified");
  show("tierBox", post && !historic && val("tariff") === "tiers");
  if (historic && !post) {
    $("price").value = place.reference;
    $("unit").value = "ILS";
  } else if ($("price").disabled) $("price").value = "";
  $("unit").disabled = $("price").disabled = !manual;
  $("inclusive").disabled = historic || val("tariff") === "verified";
  if ($("inclusive").disabled) $("inclusive").checked = false;
  let notes = [];
  if (post && val("tariff") === "tiers" && !all(".tier").length)
    notes.push("يعرض التقدير الاستهلاك فقط إلى أن تضيف جميع شرائح المزوّد.");
  if (place?.governorate.startsWith("طوباس"))
    notes.push("تحقق من إمكانية تطبيق تعرفة الأغوار الخاصة.");
  if (place?.code === "CHECK")
    notes.push("لا توجد تعرفة مؤكدة لهذه المنطقة. أدخل التعرفة الفعلية.");
  if (historic)
    notes.push(
      "هذه تعرفة مرجعية منشورة عام 2025. يرجى التحقق من السعر الحالي لدى مزوّد الكهرباء. " +
        (post ? "شرائح ماس، جدول 1" : "وفا · 10 آذار 2025"),
    );
  $("tariffNote").innerHTML = notes
    .map((n) => `<div class="note">${n}</div>`)
    .join("");
  all("[data-mode]").forEach((b) =>
    b.classList.toggle("selected", b.dataset.mode === mode),
  );
  $("modeTitle").textContent = titles[mode];
  const direct = mode === "direct",
    read = direct && checked("readings");
  show("readSwitch", direct);
  show("usage", direct || mode === "month");
  show("quantity", !read);
  show("elapsedRow", mode === "month");
  all(".reading").forEach((x) => (x.hidden = !read));
  $("quantity").firstElementChild.textContent = direct
    ? "الاستهلاك الشهري (kWh)"
    : "الاستهلاك حتى اليوم (kWh)";
  show("deviceBox", mode === "devices");
  show("ai", mode === "ml");
  const status = models[+checked("demo")];
  $("aiNote").innerHTML =
    `<p>${esc(status?.message || "أدخل خصائص الأسرة في تفاصيل السكن.")} · ${status?.records || 0} سجل</p>` +
    (status?.ready ? "" : button("devices", "التقدير حسب الأجهزة"));
  show("solarBox", checked("solar"));
  show("gridFlag", direct && !read);
}
function inputs() {
  const q = {
    mode: mode === "direct" && checked("readings") ? "readings" : mode,
    location_id: place?.id || null,
    demo: mode === "ml" && checked("demo"),
    inclusive: checked("inclusive"),
    grid_input: mode === "direct" && checked("grid_input"),
  };
  for (const k of [
    "month",
    "year",
    "period_days",
    "meter",
    "provider",
    "tariff",
    "fees",
    "vat",
    "home_type",
    "heating_type",
    ...Object.keys(extras),
  ])
    q[k] = val(k);
  for (const k of ["water_heater", "solar_panels"])
    q[k] = val(k) == null ? null : val(k) === "نعم";
  if (q.tariff === "manual") {
    q.price = val("price");
    q.unit = val("unit");
  }
  if (q.tariff === "tiers") q.tiers = all(".tier").map(readRow);
  if (q.mode === "devices") q.devices = all(".device").map(readDevice);
  if (q.mode === "month") q.elapsed = val("elapsed");
  if (q.mode === "readings") {
    q.previous = val("previous");
    q.current = val("current");
  }
  if (["direct", "month"].includes(q.mode)) q.kwh = val("kwh");
  if (checked("solar")) {
    q.solar = Object.fromEntries(Object.keys(solar).map((k) => [k, val(k)]));
    q.solar.used ??= 0;
  }
  return q;
}
function validate(q) {
  if (governors.length && !governors.includes($("gov").value))
    throw Error("يرجى اختيار المحافظة");
  if (governors.length && !place) throw Error("يرجى اختيار المدينة أو القرية");
  if (!q.tiers?.length && q.tariff === "tiers") q.tariff = "manual";
  return q;
}
function schedule() {
  clearTimeout(timer);
  revision++;
  $("error").textContent = "";
  $("save").disabled = true;
  $("print").disabled = true;
  timer = setTimeout(() => calculate(false), 330);
}
async function calculate(explicit) {
  clearTimeout(timer);
  const id = ++revision,
    q = inputs();
  try {
    if (
      !explicit &&
      ((["direct", "month"].includes(q.mode) && q.kwh == null) ||
        (!place && governors.length))
    ) {
      render(q, null, history);
      return;
    }
    const r = await api("calculate", validate(q));
    if (id !== revision) return;
    render(q, r, history);
    $("error").textContent = "";
    if (explicit) {
      document.querySelector(".hero").scrollIntoView({ behavior: "smooth" });
      toast("تم تحديث التقدير");
    }
  } catch (e) {
    if (id !== revision) return;
    render(q, null, history);
    $("error").textContent = e.message;
    if (explicit) $("error").scrollIntoView({ block: "center" });
  }
}
function load(q = {}, result = null) {
  clearTimeout(timer);
  revision++;
  editing = null;
  $("form").reset();
  $("save").lastChild.textContent = "حفظ التوقع";
  $("devices").innerHTML = $("tiers").innerHTML = $("error").textContent = "";
  $("price").disabled = false;
  const date = new Date();
  $("year").value = q.year || date.getFullYear();
  $("month").value = q.month || date.getMonth() + 1;
  place = places.find((p) => p.id === q.location_id) || null;
  $("gov").value = place?.governorate || "";
  $("local").value = place?.name || "";
  mode = q.mode === "readings" ? "direct" : q.mode || "direct";
  $("readings").checked = q.mode === "readings";
  for (const [k, v] of Object.entries({ ...q, ...q.solar })) {
    if (v == null || !$(k) || ["devices", "tiers", "solar", "mode"].includes(k))
      continue;
    if ($(k).type === "checkbox") $(k).checked = v;
    else if (typeof v === "boolean") $(k).value = v ? "نعم" : "لا";
    else $(k).value = v;
  }
  $("solar").checked = !!q.solar;
  (q.tiers || []).forEach(tier);
  (q.devices || []).forEach(device);
  sync();
  render(inputs(), result, history);
}
function modal(title, html) {
  $("dialogTitle").textContent = title;
  $("content").innerHTML = html;
  if (!$("dialog").open) $("dialog").showModal();
}
function showHistory() {
  modal(
    "المحفوظات",
    `<div class="links"><a href="/api/export/csv">تصدير CSV</a><a href="/api/export/excel">تصدير Excel</a>${button("compare", "مقارنة اختيارين")}</div><div id="compare"></div>` +
      (history
        .map(
          ({
            id,
            inputs: q,
            result: r,
            saved,
          }) => `<div class="entry" data-id="${id}"><label><input type="checkbox">${esc(r.location?.name || "دون موقع")} · ${months[q.month - 1]} ${q.year} · ${modes[q.mode]} ${q.demo ? "(محاكاة)" : ""}</label>
 <p>${fmt(r.kwh)} kWh · ${r.total ? money(r.total) : "الطاقة " + money(r.energy)} · ${esc(saved.slice(0, 16).replace("T", " "))}</p>
 <div class="links">${button("open", "فتح") + button("edit", "تعديل") + button("delete", "حذف")}</div></div>`,
        )
        .join("") || "<p>لا توجد تقديرات محفوظة بعد.</p>"),
  );
}
function compare() {
  const records = all(".entry input:checked").map((c) =>
    history.find((x) => x.id == c.closest(".entry").dataset.id),
  );
  if (records.length !== 2) {
    $("compare").textContent = "اختر توقعين للمقارنة";
    return;
  }
  const rows = [
    ["الموقع", (x) => x.result.location?.name],
    ["الفترة", (x) => months[x.inputs.month - 1] + " " + x.inputs.year],
    ["الطريقة", (x) => modes[x.inputs.mode]],
    ["kWh", (x) => fmt(x.result.kwh)],
    ["السعر", (x) => x.result.price || "—"],
    ["المصدر", (x) => x.result.tariff.source_name],
    ["الطاقة", (x) => money(x.result.energy)],
    ["الإجمالي", (x) => money(x.result.total)],
  ];
  $("compare").innerHTML =
    "<table>" +
    rows
      .map(
        ([k, f]) =>
          `<tr><th>${k}</th>${records.map((x) => "<td>" + esc(f(x)) + "</td>").join("")}</tr>`,
      )
      .join("") +
    "</table>";
}
function performance() {
  modal(
    "أداء النموذج",
    models
      .map(
        (s, i) =>
          `<h3>${i ? "وضع تجريبي باستخدام بيانات محاكاة" : "الفواتير الفلسطينية الفعلية"}</h3><p>${s.records} سجل · ${esc(s.message || s.limitations)}</p>` +
          (s.ready
            ? `<p>الأقل خطأً وفق MAE هو ${s.model} · تدريب ${s.train_records} · تحقق ${s.test_records}</p><table dir="ltr"><tr><th>Model</th><th>MAE</th><th>MSE</th><th>RMSE</th><th>R²</th></tr>${Object.entries(
                s.metrics,
              )
                .map(
                  ([n, x]) =>
                    `<tr><td>${n}</td>${["MAE", "MSE", "RMSE", "R2"].map((k) => "<td>" + fmt(x[k]) + "</td>").join("")}</tr>`,
                )
                .join(
                  "",
                )}</table><p>MAE وRMSE بالكيلوواط ساعة، MSE بمربع الوحدة، وR² بلا وحدة.</p>`
            : ""),
      )
      .join(""),
  );
}
function showRates() {
  modal(
    "التعرفة الكهربائية",
    rates
      .map(
        (
          t,
        ) => `<div class="entry"><h3>${esc(t.tariff_id)} · ${esc(t.governorate || "عام ضمن النطاق المحدد")}</h3>
 <p>${t.meter_type === "postpaid" ? "فاتورة شهرية" : "مسبق الدفع"} · ${t.vat_included ? "شامل للضريبة" : "قبل الضريبة"} · ${esc(t.publication_date || "تاريخ النشر غير محدد")}</p>
 ${t.tiers?.length ? t.tiers.map((x) => `<p>من ${x.start} حتى ${x.end ?? "ما فوق"} kWh · ${x.price} ₪</p>`).join("") : t.price_per_kwh_ils + " ₪ / kWh"}
 <p>${esc(t.notes)}</p><a target="_blank" rel="noopener noreferrer" href="${esc(t.source_url)}">${esc(t.source_name)} ↗</a></div>`,
      )
      .join(""),
  );
}
async function act(b) {
  const action = b.dataset.action,
    row = b.closest(".entry"),
    rec = history.find((r) => r.id == row?.dataset.id);
  if (b.dataset.mode || action === "devices") {
    mode = b.dataset.mode || "devices";
    if (action === "devices")
      $("modeTitle").scrollIntoView({ block: "center" });
    if (mode === "ml") $("house").open = true;
  } else
    switch (action) {
      case "close":
        $("dialog").close();
        return;
      case "calc":
        window.scrollTo({ top: 0, behavior: "smooth" });
        return;
      case "help":
        modal(
          "كيف يعمل التوقع؟",
          "<h3>١. اختر مكانك وفترة الحساب</h3><p>ابحث بالعربية أو الإنجليزية. استخدم سعر المزوّد أو اختر المرجع التاريخي المتاح صراحةً. التكلفة الكاملة تتطلب معرفة الضريبة والرسوم.</p><h3>٢. حدّد طريقة واحدة</h3><p>أدخل استهلاكًا أو فرق قراءتين، أو اضرب المتوسط اليومي في أيام الفترة، أو اجمع طاقة الأجهزة. النموذج الحقيقي يحتاج فواتير فعلية. بيانات الأسرة لا تغيّر الحساب اليدوي.</p><h3>٣. احفظ وقارن</h3><p>تظهر النتائج تلقائيًا. احفظ سيناريوهين ثم اخترهما في المحفوظات. تُخزن البيانات محليًا فقط. لإضافة موسم اختر شهرًا منه واحفظ تقديرك.</p>",
        );
        return;
      case "rates":
        showRates();
        return;
      case "model":
        performance();
        return;
      case "history":
        history = await api("history");
        showHistory();
        return;
      case "compare":
        compare();
        return;
      case "save": {
        b.disabled = true;
        try {
          const q = validate(inputs());
          await api(
            editing ? "history/" + editing : "history",
            q,
            editing ? "PUT" : "POST",
          );
          history = await api("history");
          editing = null;
          b.lastChild.textContent = "حفظ التوقع";
          toast("تم حفظ التوقع محليًا");
          await calculate(false);
        } finally {
          b.disabled = false;
        }
        return;
      }
      case "delete":
        if (!confirm("حذف التوقع من المحفوظات؟")) return;
        await api("history/" + rec.id, null, "DELETE");
        history = await api("history");
        showHistory();
        if (editing === rec.id) {
          editing = null;
          $("save").lastChild.textContent = "حفظ التوقع";
        }
        schedule();
        return;
      case "open":
      case "edit":
        $("dialog").close();
        load(rec.inputs, rec.result);
        if (action === "edit") {
          editing = rec.id;
          $("save").lastChild.textContent = "تحديث التوقع";
          toast("تعديل المحفوظ · راجع التعرفة قبل التحديث");
          schedule();
        } else {
          $("save").disabled = true;
          $("notices").insertAdjacentHTML(
            "afterbegin",
            '<div class="note">نتيجة محفوظة بالتعرفة الأصلية. أي تعديل يحسب تقديرًا جديدًا.</div>',
          );
          document.querySelector(".hero").scrollIntoView();
        }
        return;
      case "print":
        window.print();
        return;
      case "example":
        load({
          location_id: places.find(
            (p) => p.name === "نابلس" && p.governorate === "نابلس",
          )?.id,
          tariff: "reference",
          kwh: 300,
          vat: 0,
          fees: 0,
        });
        $("costs").open = true;
        toast("مثال توضيحي بضريبة ورسوم صفرية");
        await calculate(false);
        document.querySelector(".hero").scrollIntoView({ block: "nearest" });
        return;
      case "reset":
        load();
        return;
      case "plus":
      case "minus": {
        const el = b.parentElement.querySelector("input");
        el.value = Math.max(
          0,
          Number(num(el.value) || 0) + (action === "plus" ? 1 : -1),
        );
        break;
      }
      case "add":
        device(catalog[val("catalog")]);
        break;
      case "copy":
        device(readDevice(b.closest(".device")));
        break;
      case "remove":
        b.closest(".tier,.device").remove();
        break;
      case "tier":
        tier({
          start: all(".tier").length ? readRow(all(".tier").at(-1)).end : 0,
        });
        break;
      default:
        return;
    }
  sync();
  schedule();
}
async function init() {
  let health;
  [health, governors, places, catalog, rates, history, ...models] =
    await Promise.all(
      [
        "health",
        "governorates",
        "localities",
        "appliances",
        "tariffs",
        "history",
        "model/status",
        "model/status?demo=true",
      ].map((s) => api(s)),
    );
  $("warnings").textContent = health.warnings.join(" · ");
  document.querySelector('[data-action="example"]').hidden = !places.some(
    (p) => p.name === "نابلس" && p.governorate === "نابلس" && p.reference,
  );
  $("catalog").innerHTML = catalog.map((d, i) => opt(i, d.name)).join("");
  combo("gov");
  combo("local");
  load();
  $("form").oninput = (e) => {
    if (e.target.id === "meter") $("tariff").value = "manual";
    sync();
    schedule();
  };
  $("form").onsubmit = (e) => {
    e.preventDefault();
    calculate(true);
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-action],[data-mode]");
    if (b)
      act(b).catch((err) => {
        $("error").textContent = err.message;
        toast(err.message);
      });
  });
}
init().catch(
  (e) => ($("warnings").textContent = "تعذّر تحميل البيانات. " + e.message),
);
