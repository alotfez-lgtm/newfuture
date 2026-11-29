# -*- coding: utf-8 -*-
"""
core.py — محرك المكتب المرئي: قاعدة الذاكرة، لوحة المهام، تنسيق الموظفين.
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path

import tools
from llm import LLM

BASE = Path(__file__).resolve().parent
SAMPLE = BASE / "sample"
DATA = BASE / "data"
OUTPUT = DATA / "output"
DB_PATH = DATA / "office.db"
CONFIG_PATH = BASE / "config.json"

AGENTS = [
    {"id": "manager", "name": "مدير المشروع", "title": "تخطيط وتوزيع", "color": "#E5B842",
     "icon": "🧭", "desk": 1, "mission": "يقرأ الخطة، يوزّع المهام، ويصدر ملخص الوردية."},
    {"id": "surveyor", "name": "مهندس المساحة", "title": "كميات وتقدّم", "color": "#00E5FF",
     "icon": "📐", "desk": 2, "mission": "يقارن المنفّذ بالمخطط ويحسب نسب الإنجاز."},
    {"id": "qa", "name": "مراجع الجودة", "title": "مخاطر ونواقص", "color": "#FF8C00",
     "icon": "🛡️", "desk": 3, "mission": "يفحص سجلات اليوم ويرصد المخاطر والنواقص."},
    {"id": "archive", "name": "أمين الأرشيف", "title": "فرز وتوثيق", "color": "#10B981",
     "icon": "🗂️", "desk": 4, "mission": "يرتّب صور ومستندات الموقع حسب التاريخ والنوع."},
    {"id": "rfi", "name": "مسؤول طلبات الاستلام", "title": "RFI", "color": "#A78BFA",
     "icon": "📮", "desk": 5, "mission": "يحوّل المخاطر الجوهرية إلى طلبات استلام جاهزة."},
    {"id": "reporter", "name": "كاتب التقرير", "title": "تقارير ولوحات", "color": "#F472B6",
     "icon": "📝", "desk": 6, "mission": "يُصدر التقرير اليومي ولوحة التتبع وملفات Excel."},
    {"id": "comms", "name": "منسّق التواصل", "title": "واتساب وإشعارات", "color": "#38BDF8",
     "icon": "📨", "desk": 7, "mission": "يجهّز رسالة واتساب اليومية وموجز العميل."},
]
AGENT_BY_ID = {a["id"]: a for a in AGENTS}

STATUS_NEW = "جديد"
STATUS_DOING = "قيد التنفيذ"
STATUS_REVIEW = "بانتظار المراجعة"
STATUS_DONE = "معتمد"
STATUS_REJECTED = "مرفوض"
STATUS_BLOCKED = "متعثر"


def now() -> str:
    return datetime.now().strftime("%H:%M:%S")


class Office:
    def __init__(self, base: Path | None = None):
        self.base = Path(base or BASE)
        self.data = self.base / "data"
        self.outputs = self.data / "output"
        self.sample = self.base / "sample"
        self.llm = LLM()
        self.lock = threading.RLock()
        self.subscribers: list[queue.Queue] = []
        self.running = False
        self.phase = "في انتظار الأمر"
        self._init_dirs()
        self._init_db()

    # ------------------------------------------------------------- infra
    def _init_dirs(self):
        self.data.mkdir(parents=True, exist_ok=True)
        self.outputs.mkdir(parents=True, exist_ok=True)

    def _conn(self):
        c = sqlite3.connect(DB_PATH, timeout=15)
        c.row_factory = sqlite3.Row
        return c

    def _init_db(self):
        with self._conn() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS tasks(
              id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT, title TEXT, detail TEXT,
              status TEXT, created TEXT, updated TEXT, result TEXT, shift TEXT);
            CREATE TABLE IF NOT EXISTS events(
              id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, agent TEXT, kind TEXT, message TEXT);
            CREATE TABLE IF NOT EXISTS memory(
              id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT, key TEXT, value TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS files(
              id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT, label TEXT, kind TEXT, ts TEXT);
            CREATE TABLE IF NOT EXISTS shifts(
              id INTEGER PRIMARY KEY AUTOINCREMENT, started TEXT, ended TEXT, mode TEXT, stats TEXT);
            """)

    def config(self) -> dict:
        cfg = {"project": "مشروع كهرباء — التغذية الرئيسية",
               "supervisor": "م. لطفي علي مؤمن",
               "archive_mode": "copy"}  # copy للعرض المتكرر | move للفرز الحقيقي
        if CONFIG_PATH.exists():
            try:
                cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
            except Exception:
                pass
        return cfg

    # ----------------------------------------------------------- events
    def publish(self, kind: str, message: str, agent: str = "system"):
        row = {"ts": now(), "agent": agent, "kind": kind, "message": message}
        with self._conn() as c:
            c.execute("INSERT INTO events(ts,agent,kind,message) VALUES(?,?,?,?)",
                      (row["ts"], agent, kind, message))
        with self.lock:
            for q in list(self.subscribers):
                try:
                    q.put_nowait(row)
                except queue.Full:
                    pass
        return row

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=500)
        with self.lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue):
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    # ----------------------------------------------------------- memory
    def remember(self, agent: str, key: str, value):
        with self._conn() as c:
            c.execute("INSERT INTO memory(agent,key,value,ts) VALUES(?,?,?,?)",
                      (agent, key, json.dumps(value, ensure_ascii=False), now()))

    def recall(self, agent: str | None = None) -> list[dict]:
        q = "SELECT * FROM memory"
        args: tuple = ()
        if agent:
            q += " WHERE agent=?"
            args = (agent,)
        q += " ORDER BY id DESC LIMIT 60"
        with self._conn() as c:
            rows = c.execute(q, args).fetchall()
        out = []
        for r in rows:
            try:
                val = json.loads(r["value"])
            except Exception:
                val = r["value"]
            out.append({"agent": r["agent"], "key": r["key"], "value": val, "ts": r["ts"]})
        return out

    # ------------------------------------------------------------ tasks
    def add_task(self, agent: str, title: str, detail: str = "", status: str = STATUS_NEW,
                 shift: str = "") -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO tasks(agent,title,detail,status,created,updated,shift) VALUES(?,?,?,?,?,?,?)",
                (agent, title, detail, status, now(), now(), shift))
            return cur.lastrowid

    def update_task(self, task_id: int, status: str | None = None, result=None, detail: str | None = None):
        sets, args = [], []
        if status:
            sets.append("status=?"); args.append(status)
        if detail is not None:
            sets.append("detail=?"); args.append(detail)
        if result is not None:
            sets.append("result=?"); args.append(json.dumps(result, ensure_ascii=False))
        sets.append("updated=?"); args.append(now())
        args.append(task_id)
        with self._conn() as c:
            c.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id=?", args)

    def tasks(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT 120").fetchall()
        return [dict(r) for r in rows]

    def approve(self, task_id: int, approve: bool):
        self.update_task(task_id, STATUS_DONE if approve else STATUS_REJECTED)
        self.publish("task.review", "تم اعتماد المخرجات واعتمادها للعميل." if approve
                     else "تم رفض المخرجات وإعادتها للموظف المسؤول.", "manager")

    # ------------------------------------------------------------ files
    def register_file(self, path: Path, label: str, kind: str):
        rel = str(Path(path).relative_to(self.outputs)) if str(path).startswith(str(self.outputs)) else str(path)
        with self._conn() as c:
            c.execute("INSERT INTO files(path,label,kind,ts) VALUES(?,?,?,?)",
                      (rel, label, kind, now()))
        self.publish("file.ready", f"أُنشئ الملف: {label}", "system")
        return rel

    def files(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM files ORDER BY id DESC LIMIT 60").fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------- llm
    def llm_text(self, system: str, user: str, fallback: str) -> str:
        out = self.llm.chat(system, user, timeout=35)
        if out:
            return out.strip()
        return fallback

    # ================================================================
    #                         الوردية
    # ================================================================
    def start_shift(self) -> bool:
        with self.lock:
            if self.running:
                return False
            self.running = True
        t = threading.Thread(target=self._run_shift, daemon=True)
        t.start()
        return True

    def _run_shift(self):
        cfg = self.config()
        meta = tools.meta_for(cfg["project"], cfg["supervisor"])
        shift_id = f"{meta['date_iso']}-{datetime.now().strftime('%H%M%S')}"
        with self._conn() as c:
            c.execute("INSERT INTO shifts(started,mode,stats) VALUES(?,?,?)",
                      (now(), "local" if not self.llm.online else self.llm.provider, "{}"))
        self.phase = "بدء الوردية"
        self.publish("shift.start", f"بدأت الوردية — {meta['date_ar']} — الوضع: "
                     f"{'محرك محلي بدون إنترنت' if not self.llm.online else self.llm.label}")

        plan_rows = tools.read_csv(self.sample / "plan.csv")
        daily_rows = tools.read_csv(self.sample / "daily_input.csv")
        out_dir = self.outputs / meta["date_iso"]
        out_dir.mkdir(parents=True, exist_ok=True)
        stats = {"tasks": 0, "files": 0, "risks": 0, "rfis": 0}

        try:
            # ---------------- 1) مدير المشروع: الخطة والتوزيع -----------
            self._agent_start("manager", "قراءة خطة المشروع وتوزيع الأعمال")
            t1 = self.add_task("manager", "قراءة الخطة وتوزيع المهام",
                               f"خطة المشروع: {meta['project']}", STATUS_DOING, shift_id)
            planned_total = sum(tools._num(r.get("الكمية_المخططة")) for r in plan_rows)
            self.publish("agent.log",
                         f"تم تحميل الخطة: {len(plan_rows)} بند بإجمالي {planned_total:g}.", "manager")
            self.remember("manager", "إجمالي_المخطط", planned_total)
            self.remember("manager", "عدد_البنود", len(plan_rows))
            self.update_task(t1, STATUS_DONE, result={"بنود": len(plan_rows), "إجمالي": planned_total})
            self._agent_done("manager", "تم توزيع المهام على الفريق.")

            # ---------------- 2) مهندس المساحة: الكميات -----------------
            self._agent_start("surveyor", "احتساب الكميات ونسب الإنجاز")
            t2 = self.add_task("surveyor", "احتساب الكميات ونسب الإنجاز", "مقارنة الإدخال اليومي بالخطة",
                               STATUS_DOING, shift_id)
            quantities = tools.compute_quantities(plan_rows, daily_rows)
            summary = tools.overall_progress(quantities)
            for q in quantities[:4]:
                self.publish("agent.log",
                             f"{q['البند']}: منفّذ {q['الكمية_المنفذة_اليوم']} {q['الوحدة']} "
                             f"({q['نسبة_الإنجاز']}%) — {q['الحالة']}", "surveyor")
            self.publish("agent.log", f"نسبة الإنجاز العامة: {summary['نسبة_الإنجاز']}%", "surveyor")
            self.remember("surveyor", "نسبة_الإنجاز", summary["نسبة_الإنجاز"])
            self.update_task(t2, STATUS_DONE, result=summary)
            self._agent_done("surveyor", "اكتمل كشف الكميات.")
            stats["tasks"] += 2

            # ---------------- 3) مراجع الجودة: المخاطر ------------------
            self._agent_start("qa", "فحص السجلات ورصد المخاطر")
            t3 = self.add_task("qa", "فحص سجلات اليوم ورصد المخاطر", "فحص الحالة والملاحظات",
                               STATUS_DOING, shift_id)
            risks = tools.detect_risks(quantities, daily_rows)
            stats["risks"] = len(risks)
            for r in risks[:5]:
                self.publish("agent.log", f"[{r['المستوى']}] {r['البند']}: {r['الوصف']}", "qa")
            self.remember("qa", "عدد_المخاطر", len(risks))
            self.update_task(t3, STATUS_DONE, result={"مخاطر": len(risks)})
            self._agent_done("qa", f"سُجّلت {len(risks)} ملاحظة/مخاطرة.")
            stats["tasks"] += 1

            # ---------------- 4) أمين الأرشيف: الفرز ---------------------
            self._agent_start("archive", "فرز صور ومستندات الموقع")
            t4 = self.add_task("archive", "أرشفة صور الموقع", "نقل الملفات حسب التاريخ والنوع",
                               STATUS_DOING, shift_id)
            photos_src = self.sample / "photos"
            photos_dst = out_dir / "صور_الموقع"
            copy_mode = cfg.get("archive_mode", "copy") == "copy"
            res = tools.organize_photos(photos_src, photos_dst, copy=copy_mode)
            self.publish("agent.log",
                         f"تم فرز {res['moved']} ملفاً إلى {photos_dst.name}"
                         + (" (نسخ تجريبي)" if copy_mode else "")
                         + (f" (متخطّى {res['skipped']})" if res["skipped"] else ""), "archive")
            if res["moved"]:
                self.register_file(photos_dst, "مجلد صور الموقع (منسّق)", "مجلد")
            self.update_task(t4, STATUS_DONE, result={"منقول": res["moved"], "متخطى": res["skipped"]})
            self._agent_done("archive", "اكتمل الفرز.")
            stats["tasks"] += 1

            # ---------------- 5) مسؤول RFI -------------------------------
            self._agent_start("rfi", "إصدار طلبات الاستلام")
            t5 = self.add_task("rfi", "إصدار طلبات الاستلام (RFI)", "تحويل المخاطر إلى طلبات رسمية",
                               STATUS_DOING, shift_id)
            rfis = tools.build_rfis(risks, meta)
            stats["rfis"] = len(rfis)
            rfi_docx = out_dir / "طلبات_الاستلام.docx"
            tools.write_rfi_docx(rfi_docx, rfis, meta)
            self.register_file(rfi_docx, "طلبات الاستلام (Word)", "docx")
            rfi_md = out_dir / "طلبات_الاستلام.md"
            with open(rfi_md, "w", encoding="utf-8") as fh:
                fh.write(f"# طلبات الاستلام — {meta['project']} — {meta['date_ar']}\n\n")
                for r in rfis:
                    fh.write(f"## {r['الرقم']} — {r['البند']}\n\n"
                             f"- الموضوع: {r['الموضوع']}\n- الوصف: {r['الوصف']}\n"
                             f"- المطلوب: {r['الطلب']}\n- الحالة: {r['الحالة']}\n\n")
            self.register_file(rfi_md, "طلبات الاستلام (Markdown)", "md")
            self.publish("agent.log", f"أُصدر {len(rfis)} طلب استلام.", "rfi")
            self.update_task(t5, STATUS_REVIEW, result={"عدد": len(rfis)})
            self._agent_done("rfi", "طلبات الاستلام جاهزة للمراجعة.")
            stats["tasks"] += 1
            stats["files"] += 2

            # ---------------- 6) كاتب التقرير ----------------------------
            self._agent_start("reporter", "إصدار التقرير اليومي ولوحة التتبع")
            t6 = self.add_task("reporter", "إصدار التقرير اليومي ولوحة التتبع", "HTML + Excel + CSV",
                               STATUS_DOING, shift_id)
            fallback = (f"تم تنفيذ {summary['الكمية_المنفذة']} وحدة من أصل {summary['الكمية_المخططة']} "
                        f"({summary['نسبة_الإنجاز']}% من الخطة)، وسُجّلت {len(risks)} ملاحظة "
                        f"وصدرت {len(rfis)} طلب استلام تحتاج متابعة.")
            narrative = self.llm_text(
                system="أنت مهندس موقع محترف تكتب ملخصاً يومياً موجزاً بالعربية (3-4 جمل) لمهندس إشراف. "
                       "لا تبالغ ولا تختلق أرقاماً. استخدم الأرقام المعطاة فقط.",
                user=(f"المشروع: {meta['project']}\nالتاريخ: {meta['date_ar']}\n"
                      f"المخطط: {summary['الكمية_المخططة']} — المنفذ: {summary['الكمية_المنفذة']} — "
                      f"نسبة الإنجاز {summary['نسبة_الإنجاز']}%\nالمخاطر: {len(risks)} "
                      f"(عالية: {len([r for r in risks if r['المستوى']=='عالية'])})\n"
                      f"طلبات الاستلام: {len(rfis)}\nالبنود: "
                      + "; ".join(f"{q['البند']} {q['نسبة_الإنجاز']}%" for q in quantities)),
                fallback=fallback)
            report_html = out_dir / "التقرير_اليومي.html"
            tools.write_daily_report_html(report_html, quantities, risks, rfis, summary, meta, narrative)
            self.register_file(report_html, "التقرير اليومي (HTML للطباعة)", "html")
            xlsx = out_dir / "لوحة_التتبع.xlsx"
            tools.write_tracker_xlsx(xlsx, quantities, risks, summary, meta)
            self.register_file(xlsx, "لوحة التتبع (Excel)", "xlsx")
            csv_path = out_dir / "سجل_المخاطر.csv"
            tools.write_risks_csv(csv_path, risks)
            self.register_file(csv_path, "سجل المخاطر (CSV)", "csv")
            self.publish("agent.log", "أُصدر التقرير ولوحة التتبع وسجل المخاطر.", "reporter")
            self.update_task(t6, STATUS_REVIEW, result={"ملفات": 3})
            self._agent_done("reporter", "التقرير جاهز للمراجعة والاعتماد.")
            stats["tasks"] += 1
            stats["files"] += 3

            # ---------------- 7) منسّق التواصل ---------------------------
            self._agent_start("comms", "تجهيز رسالة واتساب وموجز العميل")
            t7 = self.add_task("comms", "تجهيز رسالة واتساب وموجز العميل", "رسالة يومية + موجز",
                               STATUS_DOING, shift_id)
            actions = [r["الإجراء"] for r in risks[:4]] or ["متابعة التنفيذ حسب الخطة"]
            wa = out_dir / "رسالة_واتساب.txt"
            tools.write_whatsapp(wa, summary, risks, rfis, meta, actions)
            self.register_file(wa, "رسالة واتساب اليومية", "txt")
            cs = out_dir / "موجز_العميل.md"
            tools.write_client_summary(cs, summary, risks, meta, narrative, quantities)
            self.register_file(cs, "موجز العميل (Markdown)", "md")
            self.publish("agent.log", "تم تجهيز رسالة واتساب وموجز العميل.", "comms")
            self.update_task(t7, STATUS_REVIEW, result={"ملفات": 2})
            self._agent_done("comms", "الرسائل جاهزة للاعتماد والإرسال.")
            stats["tasks"] += 1
            stats["files"] += 2

            # ---------------- 8) ملخص المدير ----------------------------
            self._agent_start("manager", "إصدار ملخص الوردية")
            self.remember("manager", "آخر_وردية", meta["date_ar"])
            self.publish("agent.log",
                         f"الوردية منتهية: {stats['tasks']} مهمة، {stats['files']} ملف، "
                         f"{stats['risks']} مخاطرة، {stats['rfis']} طلب استلام.", "manager")
            self._agent_done("manager", "تم اعتماد البند العام للوردية.")
            self.phase = "الوردية منتهية — بانتظار المراجعة"

            with self._conn() as c:
                c.execute("UPDATE shifts SET ended=?, stats=? WHERE id=(SELECT MAX(id) FROM shifts)",
                          (now(), json.dumps(stats, ensure_ascii=False)))
            self.publish("shift.done",
                         f"انتهت الوردية — {stats['files']} ملف جديد بانتظار الاعتماد.", "system")

        except Exception as e:  # noqa: BLE001
            self.publish("shift.error", f"تعذّر إكمال الوردية: {type(e).__name__}: {e}", "system")
            self.phase = "خطأ في الوردية"
        finally:
            with self.lock:
                self.running = False

    # --------------------------------------------------------- helpers
    def _agent_start(self, agent_id: str, what: str):
        a = AGENT_BY_ID[agent_id]
        self.publish("agent.start", f"{a['name']} بدأ: {what}", agent_id)

    def _agent_done(self, agent_id: str, what: str):
        a = AGENT_BY_ID[agent_id]
        self.publish("agent.done", f"{a['name']} انتهى: {what}", agent_id)

    # ----------------------------------------------------------- state
    def state(self) -> dict:
        with self._conn() as c:
            ev = c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 120").fetchall()
        agents = []
        for a in AGENTS:
            agents.append({
                **a,
                "status": "نشط" if self._phase_agent(a["id"]) else "في الانتظار",
                "current": self._phase_agent(a["id"]) or "",
            })
        return {
            "agents": agents,
            "tasks": self.tasks(),
            "files": self.files(),
            "memory": self.recall()[:20],
            "llm": self.llm.describe(),
            "running": self.running,
            "phase": self.phase,
            "events": [dict(r) for r in reversed(ev)],
            "config": self.config(),
        }

    def _phase_agent(self, agent_id: str) -> str | None:
        with self._conn() as c:
            r = c.execute(
                "SELECT title, status FROM tasks WHERE agent=? ORDER BY id DESC LIMIT 1", (agent_id,)
            ).fetchone()
        if r and r["status"] == STATUS_DOING:
            return r["title"]
        return None

    def reset(self):
        with self._conn() as c:
            for t in ("tasks", "events", "memory", "files", "shifts"):
                c.execute(f"DELETE FROM {t}")
        if self.outputs.exists():
            shutil.rmtree(self.outputs, ignore_errors=True)
        self.outputs.mkdir(parents=True, exist_ok=True)
        self.publish("system", "تم تصفير المكتب: لا توجد مهام أو سجلات.", "system")
