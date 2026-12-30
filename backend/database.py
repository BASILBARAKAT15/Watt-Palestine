from contextlib import closing
import csv
from datetime import datetime
from io import BytesIO, StringIO
import json
import sqlite3

from fastapi import HTTPException
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from .config import DATA
from .services.consumption_service import calculate

DB = DATA / "history.sqlite3"


def execute(sql, params=()):
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        cur = db.execute(sql, params)
        return cur.fetchall(), cur.lastrowid, cur.rowcount


def init():
    execute(
        "CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY AUTOINCREMENT, saved TEXT, data TEXT)"
    )


def history(key=None):
    rows, _, _ = execute(
        "SELECT * FROM history ORDER BY id DESC"
        if key is None
        else "SELECT * FROM history WHERE id=?",
        () if key is None else (key,),
    )
    records = [
        dict(id=r["id"], saved=r["saved"], **json.loads(r["data"])) for r in rows
    ]
    if key is None:
        return records
    if not records:
        raise HTTPException(404, "التوقع غير موجود")
    return records[0]


def save(q, key=None):
    data = json.dumps(
        dict(
            inputs=q.model_dump(mode="json"),
            result=calculate(q).model_dump(mode="json"),
        ),
        ensure_ascii=False,
    )
    params = (datetime.now().astimezone().isoformat(timespec="seconds"), data)
    if key is None:
        _, key, _ = execute("INSERT INTO history(saved,data) VALUES(?,?)", params)
    else:
        execute("UPDATE history SET saved=?,data=? WHERE id=?", (*params, key))
    return history(key)


def delete(key):
    if not execute("DELETE FROM history WHERE id=?", (key,))[2]:
        raise HTTPException(404, "التوقع غير موجود")
    return {"deleted": key}


def safe(text):
    if isinstance(text, str) and text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def export(excel=False):
    rows = [
        [
            "رقم",
            "وقت الحفظ",
            "الفترة",
            "المحافظة",
            "التجمع",
            "المعرف",
            "الطريقة",
            "تعليمي",
            "استهلاك kWh",
            "سعر ₪",
            "الطاقة ₪",
            "الضريبة ₪",
            "الرسوم ₪",
            "الإجمالي ₪",
            "المصدر",
            "رابط",
            "التعرفة المحفوظة",
            "إصدار النموذج",
        ]
    ]
    for record in history():
        q, r = record["inputs"], record["result"]
        p, rate = r["location"] or {}, r["tariff"]
        rows.append(
            [
                safe(v)
                for v in [
                    record["id"],
                    record["saved"],
                    f"{q['year']}-{q['month']:02}",
                    p.get("governorate"),
                    p.get("name"),
                    q["location_id"],
                    q["mode"],
                    q["demo"],
                    *[
                        float(r[k]) if r[k] is not None else None
                        for k in ("kwh", "price", "energy", "tax", "fees", "total")
                    ],
                    rate["source_name"],
                    rate.get("source_url"),
                    json.dumps(rate, ensure_ascii=False),
                    r["model_version"],
                ]
            ]
        )
    if not excel:
        buf = StringIO()
        csv.writer(buf).writerows(rows)
        return buf.getvalue().encode("utf-8-sig")
    book = Workbook()
    sheet = book.active
    sheet.title = "واط فلسطين"
    sheet.sheet_view.rightToLeft = True
    sheet.freeze_panes = "B2"
    for row in rows:
        sheet.append(row)
    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = PatternFill("solid", fgColor="235AF1")
        sheet.column_dimensions[get_column_letter(cell.column)].width = (
            34 if cell.column in (2, 15, 16, 17) else 19
        )
    out = BytesIO()
    book.save(out)
    return out.getvalue()
