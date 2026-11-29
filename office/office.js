/* ============ واجهة المكتب المرئي ============ */
(function () {
  "use strict";

  var FALLBACK_AGENTS = [
    { id: "manager", name: "مدير المشروع", title: "تخطيط وتوزيع", color: "#E5B842", icon: "🧭" },
    { id: "surveyor", name: "مهندس المساحة", title: "كميات وتقدّم", color: "#00E5FF", icon: "📐" },
    { id: "qa", name: "مراجع الجودة", title: "مخاطر ونواقص", color: "#FF8C00", icon: "🛡️" },
    { id: "archive", name: "أمين الأرشيف", title: "فرز وتوثيق", color: "#10B981", icon: "🗂️" },
    { id: "rfi", name: "مسؤول طلبات الاستلام", title: "RFI", color: "#A78BFA", icon: "📮" },
    { id: "reporter", name: "كاتب التقرير", title: "تقارير ولوحات", color: "#F472B6", icon: "📝" },
    { id: "comms", name: "منسّق التواصل", title: "واتساب وإشعارات", color: "#38BDF8", icon: "📨" }
  ];

  var $ = function (id) { return document.getElementById(id); };
  var state = { agents: FALLBACK_AGENTS, tasks: [], files: [], memory: [], llm: null, running: false, phase: "وضع العرض" };
  var live = false;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ---------------- floor ---------------- */
  function renderFloor() {
    var busy = {}; // agent id -> current task
    state.tasks.forEach(function (t) { if (t.status === "قيد التنفيذ") busy[t.agent] = t.title; });
    $("floor").innerHTML = state.agents.map(function (a) {
      var cur = busy[a.id];
      return '<div class="desk' + (cur ? " working" : "") + '" style="--c:' + a.color + '">' +
        '<div class="avatar">' + (a.icon || "💼") + '</div>' +
        '<div class="nm">' + esc(a.name) + '</div>' +
        '<div class="rl">' + esc(a.title) + '</div>' +
        '<div class="st' + (cur ? " on" : "") + '">' + (cur ? esc(cur) : "في الانتظار") + '</div>' +
        '<div class="bar"><i></i></div></div>';
    }).join("");
  }

  /* ---------------- board ---------------- */
  function taskCard(t) {
    var ag = state.agents.filter(function (a) { return a.id === t.agent; })[0] || { color: "#64748b", name: t.agent };
    var tag = t.status === "بانتظار المراجعة" ? '<span class="tag review">بانتظار المراجعة</span>' :
      (t.status === "معتمد" ? '<span class="tag done">معتمد</span>' :
        (t.status === "مرفوض" ? '<span class="tag rejected">مرفوض</span>' : ""));
    var actions = (t.status === "بانتظار المراجعة") ?
      '<div class="row"><button class="btn tiny ok" data-approve="1" data-id="' + t.id + '">✓ اعتماد</button>' +
      '<button class="btn tiny no" data-approve="0" data-id="' + t.id + '">✕ رفض</button></div>' : "";
    return '<div class="task" style="--agent:' + ag.color + '">' +
      '<div class="t">' + esc(t.title) + '</div>' +
      (t.detail ? '<div class="d">' + esc(t.detail) + '</div>' : "") +
      '<div class="who"><span>' + (ag.icon || "") + " " + esc(ag.name) + '</span>' + tag + '</div>' + actions + '</div>';
  }

  function renderBoard() {
    var cols = { doing: [], review: [], done: [], rejected: [], other: [] };
    state.tasks.forEach(function (t) {
      if (t.status === "قيد التنفيذ") cols.doing.push(t);
      else if (t.status === "بانتظار المراجعة") cols.review.push(t);
      else if (t.status === "معتمد") cols.done.push(t);
      else if (t.status === "مرفوض") cols.rejected.push(t);
      else cols.other.push(t);
    });
    $("col-doing").innerHTML = cols.doing.map(taskCard).join("") || '<p class="muted">لا شيء.</p>';
    $("col-review").innerHTML = cols.review.map(taskCard).join("") || '<p class="muted">لا شيء.</p>';
    $("col-done").innerHTML = cols.done.map(taskCard).join("") || '<p class="muted">لا شيء.</p>';
  }

  /* ---------------- files / memory ---------------- */
  function renderFiles() {
    if (!state.files.length) { $("files").innerHTML = '<p class="muted">لم تُنتَج ملفات بعد — شغّل الوردية.</p>'; return; }
    $("files").innerHTML = state.files.map(function (f) {
      return '<div class="file"><div><div class="fn">' + esc(f.label) + '</div>' +
        '<div class="fk">' + esc(f.path) + '</div></div>' +
        '<a href="/files/' + encodeURIComponent(f.path) + '">⬇ تنزيل</a></div>';
    }).join("");
  }

  function renderMemory() {
    if (!state.memory.length) { $("memory").innerHTML = '<p class="muted">لا توجد ذاكرة بعد.</p>'; return; }
    $("memory").innerHTML = state.memory.map(function (m) {
      var v = typeof m.value === "object" ? JSON.stringify(m.value) : m.value;
      return '<div class="mem"><b>' + esc(m.key) + '</b><span>' + esc(v) + '</span></div>';
    }).join("");
  }

  function renderStats() {
    var done = state.tasks.filter(function (t) { return t.status === "معتمد" || t.status === "بانتظار المراجعة"; }).length;
    var risks = state.tasks.filter(function (t) { return t.agent === "qa"; }).length;
    $("s-tasks").textContent = done;
    $("s-files").textContent = state.files.length;
    $("s-risks").textContent = risks;
    $("s-rfi").textContent = state.tasks.filter(function (t) { return t.agent === "rfi"; }).length;
    $("s-phase").textContent = state.phase || "—";
    var cost = state.llm && state.llm.usage ? state.llm.usage.cost_usd : 0;
    $("s-cost").textContent = "$" + (cost || 0).toFixed(2);
  }

  function renderAll() { renderFloor(); renderBoard(); renderFiles(); renderMemory(); renderStats(); }

  /* ---------------- log ---------------- */
  function pushLog(row) {
    var el = $("log");
    var a = state.agents.filter(function (x) { return x.id === row.agent; })[0];
    var color = a ? a.color : "#3b82f6";
    var kind = (row.kind || "").replace(".", "-");
    el.insertAdjacentHTML("beforeend",
      '<div class="e ' + kind + '" style="--c:' + color + '"><span class="t">' + esc(row.ts) + '</span>' +
      '<span class="m">' + esc(row.message) + '</span></div>');
    while (el.children.length > 300) el.removeChild(el.firstChild);
    el.scrollTop = el.scrollHeight;
  }

  /* ---------------- api ---------------- */
  function api(path, body) {
    return fetch(path, {
      method: body ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined
    }).then(function (r) { return r.json(); });
  }

  function refresh() {
    return api("/api/state").then(function (s) {
      state = s; live = true;
      $("offline-banner").classList.add("hidden");
      renderAll();
    }).catch(function () { live = false; });
  }

  function connectEvents() {
    if (typeof EventSource === "undefined") return;
    var es = new EventSource("/api/events");
    es.onmessage = function (ev) {
      try { pushLog(JSON.parse(ev.data)); } catch (e) { /* ignore */ }
    };
    es.onerror = function () { /* المتصفح يعيد الاتصال تلقائياً */ };
  }

  /* ---------------- offline simulation ---------------- */
  var SIM = [
    ["manager", "started", "قراءة خطة المشروع وتوزيع الأعمال"],
    ["manager", "log", "تم تحميل الخطة: 5 بنود بإجمالي 5631 وحدة."],
    ["surveyor", "started", "احتساب الكميات ونسب الإنجاز"],
    ["surveyor", "log", "نسبة الإنجاز العامة: 22.9%"],
    ["qa", "started", "فحص السجلات ورصد المخاطر"],
    ["qa", "log", "[عالية] دهانات: البند «دهانات» متوقف اليوم."],
    ["archive", "started", "فرز صور ومستندات الموقع"],
    ["archive", "log", "تم فرز 5 ملفات إلى صور_الموقع."],
    ["rfi", "started", "إصدار طلبات الاستلام"],
    ["rfi", "done", "أُصدر 3 طلبات استلام."],
    ["reporter", "started", "إصدار التقرير اليومي ولوحة التتبع"],
    ["reporter", "done", "التقرير جاهز للمراجعة والاعتماد."],
    ["comms", "started", "تجهيز رسالة واتساب وموجز العميل"],
    ["comms", "done", "الرسائل جاهزة للاعتماد والإرسال."],
    ["manager", "done", "تم اعتماد البند العام للوردية."]
  ];
  var simIdx = 0;

  function simulate() {
    if (simIdx >= SIM.length) { setTimeout(simulate, 2500); return; }
    var s = SIM[simIdx++];
    var a = state.agents.filter(function (x) { return x.id === s[0]; })[0] || {};
    pushLog({ ts: new Date().toLocaleTimeString("en-GB"), agent: s[0], kind: s[1], message: s[2] });
    var d = document.querySelectorAll(".desk");
    state.agents.forEach(function (ag, i) {
      var el = d[i]; if (!el) return;
      el.classList.toggle("working", ag.id === s[0]);
    });
    setTimeout(simulate, 900);
  }

  /* ---------------- actions ---------------- */
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-approve]") : null;
    if (!b) return;
    api("/api/task/review", { id: parseInt(b.getAttribute("data-id"), 10), approve: b.getAttribute("data-approve") === "1" })
      .then(refresh);
  });

  $("btn-shift").addEventListener("click", function () {
    if (!live) { simulate(); return; }
    $("btn-shift").disabled = true;
    api("/api/shift", {}).then(function () {
      setTimeout(function () { $("btn-shift").disabled = false; refresh(); }, 2500);
    });
  });

  $("btn-reset").addEventListener("click", function () {
    if (!live) { location.reload(); return; }
    api("/api/reset", {}).then(refresh);
  });

  /* ---------------- init ---------------- */
  refresh().then(function () {
    if (!live) {
      $("offline-banner").classList.remove("hidden");
      $("engine-chip").textContent = "وضع العرض (بدون خادم)";
      $("engine-chip").className = "chip local";
      renderAll();
      simulate();
    } else {
      connectEvents();
      refresh();
    }
  });
})();
