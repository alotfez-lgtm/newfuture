# -*- coding: utf-8 -*-
"""
tools.py — أدوات التنفيذ الحقيقية ("يدان" الموظفين).
كل أداة تُنتج ملفاً أو معلومة قابلة للتحقق — لا مجرد كلام.
"""
from __future__ import annotations

import csv
import os
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path

from ooxml import write_docx, write_xlsx

# ------------------------------------------------------------------ قراءة --


def read_csv(path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [dict(r) for r in csv.DictReader(fh)]


def _num(value, default=0.0) -> float:
    try:
        return float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------- حساب الكميات ----


def compute_quantities(plan_rows: list[dict], daily_rows: list[dict]) -> list[dict]:
    """مقارنة الكمية المنفذة اليوم بالكمية المخططة لكل بند."""
    done: dict[str, float] = {}
    states: dict[str, list[str]] = {}
    for r in daily_rows:
        item = (r.get("البند") or "").strip()
        if not item:
            continue
        done[item] = done.get(item, 0.0) + _num(r.get("الكمية_المنفذة"))
        states.setdefault(item, []).append((r.get("الحالة") or "").strip())

    out = []
    for p in plan_rows:
        item = (p.get("البند") or "").strip()
        if not item:
            continue
        planned = _num(p.get("الكمية_المخططة"))
        executed = round(done.get(item, 0.0), 2)
        pct = round((executed / planned) * 100, 1) if planned else 0.0
        st = states.get(item, [])
        out.append({
            "البند": item,
            "الكمية_المخططة": planned,
            "الوحدة": (p.get("الوحدة") or "").strip(),
            "الكمية_المنفذة_اليوم": executed,
            "المتبقي": round(max(planned - executed, 0.0), 2),
            "نسبة_الإنجاز": pct,
            "الحالة": " / ".join(dict.fromkeys(st)) or "لم تبدأ",
            "المسؤول": (p.get("المسؤول") or "").strip(),
        })
    # بنود ظهرت في الإدخال اليومي لكنها غير مخططة
    planned_names = {o["البند"] for o in out}
    for r in daily_rows:
        item = (r.get("البند") or "").strip()
        if item and item not in planned_names:
            planned_names.add(item)
            out.append({
                "البند": item, "الكمية_المخططة": 0.0,
                "الوحدة": (r.get("الوحدة") or "").strip(),
                "الكمية_المنفذة_اليوم": round(_num(r.get("الكمية_المنفذة")), 2),
                "المتبقي": 0.0, "نسبة_الإنجاز": 0.0,
                "الحالة": (r.get("الحالة") or "").strip(),
                "المسؤول": "—",
            })
    return out


def overall_progress(quantities: list[dict]) -> dict:
    planned = sum(q["الكمية_المخططة"] for q in quantities)
    executed = sum(q["الكمية_المنفذة_اليوم"] for q in quantities)
    started = sum(1 for q in quantities if q["نسبة_الإنجاز"] > 0)
    return {
        "الكمية_المخططة": round(planned, 2),
        "الكمية_المنفذة": round(executed, 2),
        "المتبقي": round(max(planned - executed, 0.0), 2),
        "نسبة_الإنجاز": round((executed / planned) * 100, 1) if planned else 0.0,
        "عدد_البنود": len(quantities),
        "البنود_المبدوءة": started,
    }


# ------------------------------------------------------------ المخاطر -----

LEVELS = {"عالية": 3, "متوسطة": 2, "منخفضة": 1}


def detect_risks(quantities: list[dict], daily_rows: list[dict]) -> list[dict]:
    risks: list[dict] = []
    for q in quantities:
        state = q["الحالة"]
        pct = q["نسبة_الإنجاز"]
        item = q["البند"]
        if "متوقف" in state:
            risks.append({"البند": item, "المستوى": "عالية", "النوع": "توقف",
                          "الوصف": f"البند «{item}» متوقف اليوم.",
                          "الإجراء": "إصدار طلب استلام/توجيه + تحديد تاريخ استئناف."})
        elif "مؤخر" in state:
            risks.append({"البند": item, "المستوى": "متوسطة", "النوع": "تأخير",
                          "الوصف": f"تأخر تنفيذ البند «{item}» عن المستوى المطلوب.",
                          "الإجراء": "إعادة جدولة الوردية القادمة ومتابعة السبب."})
        if pct == 0 and q["الكمية_المخططة"] > 0:
            risks.append({"البند": item, "المستوى": "متوسطة", "النوع": "انعدام إنجاز",
                          "الوصف": f"لم يُنفّذ أي عمل على «{item}» اليوم.",
                          "الإجراء": "تحديد السبب وتوزيع فرق العمل على البند."})
        if pct > 100:
            risks.append({"البند": item, "المستوى": "منخفضة", "النوع": "تجاوز مخطط",
                          "الوصف": f"تنفيذ «{item}» تجاوز المخطط ({pct}%).",
                          "الإجراء": "مراجعة واعتماد الزيادة قبل الصرف."})
    for r in daily_rows:
        item = (r.get("البند") or "").strip()
        note = (r.get("ملاحظات") or "").strip()
        if not note:
            risks.append({"البند": item or "—", "المستوى": "منخفضة", "النوع": "نقص توثيق",
                          "الوصف": f"سجل «{item}» بدون ملاحظات أو مرفقات.",
                          "الإجراء": "استكمال الوصف قبل الاعتماد."})
    order = {"عالية": 0, "متوسطة": 1, "منخفضة": 2}
    risks.sort(key=lambda x: order.get(x["المستوى"], 3))
    return risks


def build_rfis(risks: list[dict], meta: dict) -> list[dict]:
    """تحويل المخاطر الجوهرية إلى طلبات استلام (RFI) جاهزة."""
    out = []
    n = 1
    for r in risks:
        if r["المستوى"] == "منخفضة":
            continue
        out.append({
            "الرقم": f"RFI-{meta['year']}-{n:03d}",
            "التاريخ": meta["date_ar"],
            "المشروع": meta["project"],
            "البند": r["البند"],
            "الموضوع": r["النوع"],
            "الوصف": r["الوصف"],
            "الطلب": r["الإجراء"],
            "الحالة": "مفتوح",
            "المطلوب_من": "الجهة المالكة / الاستشاري",
            "المرفقات": "—",
        })
        n += 1
    return out


# ------------------------------------------------------------- writers ---


def _fmt_rows(quantities):
    head = ["البند", "الكمية المخططة", "الوحدة", "المنفذة اليوم", "المتبقي", "نسبة الإنجاز %", "الحالة"]
    rows = [head]
    for q in quantities:
        rows.append([q["البند"], q["الكمية_المخططة"], q["الوحدة"], q["الكمية_المنفذة_اليوم"],
                     q["المتبقي"], q["نسبة_الإنجاز"], q["الحالة"]])
    return rows


def write_tracker_xlsx(path, quantities, risks, summary, meta):
    rows = _fmt_rows(quantities)
    risk_rows = [["البند", "المستوى", "النوع", "الوصف", "الإجراء"]]
    for r in risks:
        risk_rows.append([r["البند"], r["المستوى"], r["النوع"], r["الوصف"], r["الإجراء"]])
    kpi_rows = [
        ["المؤشر", "القيمة"],
        ["المشروع", meta["project"]],
        ["تاريخ التقرير", meta["date_ar"]],
        ["إجمالي المخطط", summary["الكمية_المخططة"]],
        ["منفذ اليوم", summary["الكمية_المنفذة"]],
        ["المتبقي", summary["المتبقي"]],
        ["نسبة الإنجاز %", summary["نسبة_الإنجاز"]],
        ["عدد البنود", summary["عدد_البنود"]],
        ["عدد المخاطر", len(risks)],
    ]
    write_xlsx(path, {
        "لوحة التتبع": {"rows": kpi_rows, "widths": [26, 30]},
        "الكميات": {"rows": rows, "widths": [24, 16, 10, 14, 12, 14, 18]},
        "سجل المخاطر": {"rows": risk_rows, "widths": [20, 10, 16, 46, 40]},
    })
    return path


def write_daily_report_html(path, quantities, risks, rfis, summary, meta, narrative=""):
    q_rows = "".join(
        f"<tr><td>{q['البند']}</td><td>{q['الكمية_المخططة']}</td><td>{q['الوحدة']}</td>"
        f"<td>{q['الكمية_المنفذة_اليوم']}</td><td>{q['نسبة_الإنجاز']}%</td><td>{q['الحالة']}</td></tr>"
        for q in quantities)
    r_rows = "".join(
        f"<tr><td class='{('high' if r['المستوى']=='عالية' else 'mid')}'>{r['المستوى']}</td>"
        f"<td>{r['البند']}</td><td>{r['النوع']}</td><td>{r['الوصف']}</td><td>{r['الإجراء']}</td></tr>"
        for r in risks) or "<tr><td colspan='5'>لا توجد مخاطر مسجّلة.</td></tr>"
    rfi_rows = "".join(
        f"<tr><td>{r['الرقم']}</td><td>{r['البند']}</td><td>{r['الوصف']}</td><td>{r['الطلب']}</td></tr>"
        for r in rfis) or "<tr><td colspan='4'>لا توجد طلبات استلام.</td></tr>"

    html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>التقرير اليومي — {meta['project']}</title>
<style>
 body{{font-family:"Cairo","Tajawal",Tahoma,sans-serif;margin:28px;color:#0b1a33;line-height:1.9}}
 h1{{color:#1f3864;border-bottom:3px solid #e5b842;padding-bottom:10px;margin-bottom:4px}}
 h2{{color:#2e5496;margin-top:26px;border-right:4px solid #00e5ff;padding-right:10px}}
 table{{border-collapse:collapse;width:100%;margin-top:10px;font-size:13px}}
 th{{background:#1f3864;color:#fff;padding:8px;text-align:right}}
 td{{border:1px solid #d6dce6;padding:7px}}
 tr:nth-child(even) td{{background:#f5f8fc}}
 .kpis{{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0}}
 .kpi{{border:1px solid #d6dce6;border-radius:12px;padding:12px 18px;min-width:150px;background:#f7fafd}}
 .kpi b{{display:block;font-size:24px;color:#1f3864}}
 .kpi span{{font-size:12px;color:#55627a}}
 .high{{color:#c00000;font-weight:700}} .mid{{color:#b26a00;font-weight:700}}
 .meta{{color:#55627a;font-size:13px}}
 .narrative{{background:#fdf8ec;border:1px solid #e5b842;border-radius:12px;padding:14px 16px;margin-top:14px}}
 footer{{margin-top:34px;border-top:1px solid #d6dce6;padding-top:10px;color:#7a869a;font-size:12px}}
 @media print{{body{{margin:12px}} h2{{page-break-after:avoid}}}}
</style></head><body>
<h1>التقرير اليومي الموقعي</h1>
<div class="meta">المشروع: <b>{meta['project']}</b> — التاريخ: <b>{meta['date_ar']}</b> — المشرف: {meta['supervisor']} — رقم التقرير: {meta['report_no']}</div>
<div class="kpis">
 <div class="kpi"><b>{summary['الكمية_المخططة']}</b><span>إجمالي المخطط</span></div>
 <div class="kpi"><b>{summary['الكمية_المنفذة']}</b><span>منفذ اليوم</span></div>
 <div class="kpi"><b>{summary['نسبة_الإنجاز']}%</b><span>نسبة الإنجاز</span></div>
 <div class="kpi"><b>{summary['عدد_البنود']}</b><span>عدد البنود</span></div>
 <div class="kpi"><b>{len(risks)}</b><span>مخاطر مسجّلة</span></div>
 <div class="kpi"><b>{len(rfis)}</b><span>طلبات استلام</span></div>
</div>
{f'<div class="narrative"><b>ملخص تنفيذي</b><br>{narrative}</div>' if narrative else ''}
<h2>1) جدول الكميات</h2>
<table><thead><tr><th>البند</th><th>المخطط</th><th>الوحدة</th><th>المنفذ اليوم</th><th>الإنجاز</th><th>الحالة</th></tr></thead><tbody>{q_rows}</tbody></table>
<h2>2) سجل المخاطر</h2>
<table><thead><tr><th>المستوى</th><th>البند</th><th>النوع</th><th>الوصف</th><th>الإجراء</th></tr></thead><tbody>{r_rows}</tbody></table>
<h2>3) طلبات الاستلام (RFI)</h2>
<table><thead><tr><th>الرقم</th><th>البند</th><th>الوصف</th><th>المطلوب</th></tr></thead><tbody>{rfi_rows}</tbody></table>
<footer>أُصدر آلياً بواسطة المكتب المرئي — نيو فيوتشر. الأرقام مستخرجة من الإدخال اليومي وخطة المشروع، والسرد مُراجَع قبل الاعتماد النهائي.</footer>
</body></html>"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(html, encoding="utf-8")
    return path


def write_risks_csv(path, risks):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["البند", "المستوى", "النوع", "الوصف", "الإجراء"])
        for r in risks:
            w.writerow([r["البند"], r["المستوى"], r["النوع"], r["الوصف"], r["الإجراء"]])
    return path


def write_rfi_docx(path, rfis, meta):
    blocks = []
    if rfis:
        rows = [["الرقم", "البند", "الموضوع", "الوصف", "المطلوب"]]
        for r in rfis:
            rows.append([r["الرقم"], r["البند"], r["الموضوع"], r["الوصف"], r["الطلب"]])
        blocks.append(("h2", "جدول طلبات الاستلام"))
        blocks.append(("table", rows))
        for r in rfis:
            blocks.append(("h2", f"{r['الرقم']} — {r['البند']}"))
            blocks.append(("p", f"المشروع: {r['المشروع']} — التاريخ: {r['التاريخ']} — الموضوع: {r['الموضوع']}"))
            blocks.append(("p", f"الوصف: {r['الوصف']}"))
            blocks.append(("p", f"المطلوب: {r['الطلب']}"))
            blocks.append(("p", "الرد المطلوب خلال 48 ساعة من تاريخ الطلب مع إرفاق المستندات والموافقات."))
    else:
        blocks.append(("p", "لا توجد طلبات استلام مسجّلة في هذه الوردية."))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    write_docx(path, f"طلبات الاستلام — {meta['project']} — {meta['date_ar']}", blocks)
    return path


def write_whatsapp(path, summary, risks, rfis, meta, next_actions=None):
    high = [r for r in risks if r["المستوى"] == "عالية"]
    lines = [
        f"📋 *تقرير الموقع اليومي* — {meta['project']}",
        f"🗓️ التاريخ: {meta['date_ar']}",
        "",
        f"✅ نسبة الإنجاز: {summary['نسبة_الإنجاز']}%",
        f"📦 المنفذ اليوم: {summary['الكمية_المنفذة']} — المتبقي: {summary['المتبقي']}",
        f"⚠️ المخاطر: {len(risks)} (عالية: {len(high)}) — طلبات الاستلام: {len(rfis)}",
        "",
    ]
    if high:
        lines.append("*مخاطر عاجلة:*")
        for r in high[:4]:
            lines.append(f"• {r['البند']}: {r['الوصف']}")
        lines.append("")
    if next_actions:
        lines.append("*الإجراءات القادمة:*")
        for a in next_actions[:4]:
            lines.append(f"• {a}")
        lines.append("")
    lines.append("📎 مرفق: التقرير اليومي + لوحة التتبع + سجل طلبات الاستلام.")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    return path


def write_client_summary(path, summary, risks, meta, narrative="", quantities=None):
    text = [
        f"# موجز المشروع — {meta['project']}",
        f"**التاريخ:** {meta['date_ar']}",
        "",
        f"- نسبة الإنجاز: **{summary['نسبة_الإنجاز']}%**",
        f"- المنفذ اليوم: **{summary['الكمية_المنفذة']}** والمتبقي: **{summary['المتبقي']}**",
        f"- عدد البنود: **{summary['عدد_البنود']}** — المخاطر المفتوحة: **{len(risks)}**",
        "",
    ]
    if narrative:
        text += ["> " + narrative.replace("\n", "\n> "), ""]
    if quantities:
        text += ["| البند | المخطط | الوحدة | المنفذ | الإنجاز % | الحالة |",
                 "|---|---:|---|---:|---:|---|"]
        for q in quantities:
            text.append(f"| {q['البند']} | {q['الكمية_المخططة']} | {q['الوحدة']} | "
                        f"{q['الكمية_المنفذة_اليوم']} | {q['نسبة_الإنجاز']} | {q['الحالة']} |")
        text.append("")
    if risks:
        text += ["**أبرز المخاطر:**", ""]
        for r in risks[:5]:
            text.append(f"- ({r['المستوى']}) {r['البند']}: {r['الوصف']} — {r['الإجراء']}")
        text.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(text), encoding="utf-8")
    return path


# ------------------------------------------------------- أرشفة الصور ------


TYPE_BY_EXT = {
    ".jpg": "صور", ".jpeg": "صور", ".png": "صور", ".webp": "صور", ".gif": "صور",
    ".pdf": "مستندات", ".docx": "مستندات", ".doc": "مستندات", ".xlsx": "مستندات",
    ".dwg": "رسومات", ".dxf": "رسومات", ".zip": "أرشيف",
}


def organize_photos(src_dir, dst_root, dry_run=False, copy=False) -> dict:
    """فرز ملفات الموقع حسب التاريخ والنوع داخل مجلد المخرجات.
    copy=True ينسخ بدل النقل (مناسب للعرض التجريبي المتكرر)."""
    src = Path(src_dir)
    dst = Path(dst_root)
    moved, skipped = [], []
    if not src.exists():
        return {"moved": 0, "skipped": 0, "files": [], "note": "مجلد الصور غير موجود."}
    for f in sorted(src.iterdir()):
        if not f.is_file() or f.name.startswith("."):
            continue
        m = re.match(r"(\d{4}-\d{2}-\d{2})[_\-\s]*(.*)", f.stem)
        day = m.group(1) if m else "غير_مؤرخ"
        label = (m.group(2) if m else f.stem)
        label = re.sub(r"[^\w؀-ۿ]+", "_", label).strip("_")[:48] or "عام"
        ext = f.suffix.lower()
        kind = TYPE_BY_EXT.get(ext, "أخرى")
        target_dir = dst / day / kind
        target = target_dir / f.name
        if target.exists():
            skipped.append(f.name)
            continue
        if dry_run:
            moved.append({"from": f.name, "to": str(target.relative_to(dst))})
            continue
        target_dir.mkdir(parents=True, exist_ok=True)
        if copy:
            shutil.copy2(str(f), str(target))
        else:
            shutil.move(str(f), str(target))
        moved.append({"from": f.name, "to": str(target.relative_to(dst))})
    return {"moved": len(moved), "skipped": len(skipped), "files": moved,
            "note": "تم الفرز حسب التاريخ ونوع الملف." if moved else "لا توجد ملفات جديدة للفرز."}


# ----------------------------------------------------------- تواريخ -------


AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR_DAYS = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def date_ar(dt: datetime) -> str:
    return f"{AR_DAYS[dt.weekday()]} {dt.day} {AR_MONTHS[dt.month - 1]} {dt.year}"


def meta_for(project: str, supervisor: str, dt: datetime | None = None) -> dict:
    dt = dt or datetime.now()
    return {
        "project": project,
        "supervisor": supervisor,
        "date_ar": date_ar(dt),
        "date_iso": dt.strftime("%Y-%m-%d"),
        "year": dt.strftime("%Y"),
        "report_no": f"DR-{dt.strftime('%Y%m%d')}-01",
        "week": f"الأسبوع {dt.isocalendar()[1]} — {dt.year}",
    }
