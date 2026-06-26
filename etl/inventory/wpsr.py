from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pdfplumber

from etl import config
from etl.schema import utc_now


TOPIC_ORDER = {
    "refinery": 0,
    "crude_inventory": 1,
    "cushing": 2,
    "gasoline": 3,
    "distillate": 4,
    "demand": 5,
    "price": 6,
    "trade": 7,
}


def build_wpsr_snapshot(settings: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    pdf = _resolve_wpsr_pdf(settings)
    if not pdf:
        payload = {
            "status": "missing",
            "release_date": None,
            "week_ending": None,
            "source_pdf": None,
            "key_sentences": [],
            "error": "WPSR PDF not found. Set WPSR_PDF_PATH or place wpsrall*.pdf on the Desktop.",
        }
        return payload, _status(payload)
    try:
        payload = parse_wpsr_pdf(pdf)
        return payload, _status(payload)
    except Exception as exc:  # pragma: no cover - defensive status path
        payload = {
            "status": "error",
            "release_date": None,
            "week_ending": None,
            "source_pdf": str(pdf),
            "key_sentences": [],
            "error": str(exc),
        }
        return payload, _status(payload)


def parse_wpsr_pdf(path: str | Path) -> dict[str, Any]:
    pdf_path = Path(path)
    with pdfplumber.open(str(pdf_path)) as pdf:
        release_text = pdf.pages[1].extract_text(x_tolerance=1, y_tolerance=3) or ""
        release_date = _extract_date(release_text, r"Release Date:\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})")

        highlights = _extract_highlights(pdf)
        week_ending = _extract_date(highlights, r"week ending\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})")
        cushing_source = _extract_cushing_row(pdf)

    key_sentences = _extract_key_sentences(highlights)
    if cushing_source:
        key_sentences.append(
            {
                "topic": "cushing",
                "source_text": cushing_source,
                "interpretation": _interpret_cushing(cushing_source),
                "signal": _signal_from_change(cushing_source),
                "table_ref": "Table 4",
            }
        )
    key_sentences.sort(key=lambda item: TOPIC_ORDER.get(item["topic"], 99))
    return {
        "status": "ok" if key_sentences else "empty",
        "release_date": release_date,
        "week_ending": week_ending,
        "source_pdf": str(pdf_path),
        "key_sentences": key_sentences[:7],
        "error": None,
    }


def _resolve_wpsr_pdf(settings: Any) -> Path | None:
    configured = getattr(settings, "wpsr_pdf_path", "") or ""
    if configured:
        path = Path(configured).expanduser()
        return path if path.exists() else None

    candidates = list((Path.home() / "Desktop").glob("wpsrall*.pdf"))
    candidates += list((config.ROOT_DIR / "data" / "raw" / "eia").glob("wpsrall*.pdf"))
    if not candidates:
        return None

    parsed: list[tuple[str, Path]] = []
    for path in candidates:
        try:
            data = parse_wpsr_pdf(path)
        except Exception:
            continue
        parsed.append((data.get("week_ending") or data.get("release_date") or "", path))
    if parsed:
        return sorted(parsed, key=lambda item: item[0])[-1][1]
    return max(candidates, key=lambda path: path.stat().st_mtime)


def _extract_highlights(pdf: Any) -> str:
    page = pdf.pages[4]
    width, height = page.width, page.height
    left = page.crop((0, 0, width / 2, height)).extract_text(x_tolerance=1, y_tolerance=3) or ""
    right = page.crop((width / 2, 0, width, height)).extract_text(x_tolerance=1, y_tolerance=3) or ""
    left = left.split("Refinery Activity", 1)[0]
    right = right.split("Products Supplied", 1)[0]
    return _clean_text(f"{left} {right}")


def _extract_key_sentences(highlights: str) -> list[dict[str, Any]]:
    specs = [
        (
            "refinery",
            "Highlights",
            r"(U\.S\. crude oil refinery inputs averaged .*?Distillate fuel production .*?barrels per day\.)",
        ),
        (
            "trade",
            "Highlights",
            r"(U\.S\. crude oil imports averaged .*?distillate fuel imports averaged .*?barrels per day\.)",
        ),
        (
            "crude_inventory",
            "Highlights / Table 1",
            r"(U\.S\. commercial crude oil inventories .*?the five-year average for this time of year\.)",
        ),
        (
            "gasoline",
            "Highlights / Table 1",
            r"(Total motor gasoline inventories .*?this time of year\.)",
        ),
        (
            "distillate",
            "Highlights / Table 1",
            r"(Distillate fuel inventories .*?the five-year average for this time of year\.)",
        ),
        (
            "demand",
            "Highlights / Table 1",
            r"(Total products supplied over the last four-week period .*?compared with the same four-week period last year\.)",
        ),
        (
            "price",
            "Highlights / Tables 11-14",
            r"((?:The price for West Texas Intermediate crude oil .*?price last year\.|The national average retail price for regular gasoline .*?price one year ago\.))",
        ),
    ]
    rows: list[dict[str, Any]] = []
    for topic, table_ref, pattern in specs:
        match = re.search(pattern, highlights, flags=re.I)
        if not match:
            continue
        source = _clean_text(match.group(1))
        rows.append(
            {
                "topic": topic,
                "source_text": source,
                "interpretation": interpret_sentence(topic, source),
                "signal": _signal_for_topic(topic, source),
                "table_ref": table_ref,
            }
        )
    return rows


def interpret_sentence(topic: str, source_text: str) -> str:
    lower = source_text.lower()
    if topic == "refinery":
        utilization = _number_before(source_text, "% of their operable capacity")
        if utilization is not None and utilization >= 95:
            return "炼厂负荷处在高位，说明原油持续进入加工端；如果商业原油同步去库，这对 WTI 偏利多，也支撑炼厂对原油的实际需求。"
        return "炼厂负荷不是本周最强支撑项；原油库存变化需要结合进口、出口和产量判断。"
    if topic == "trade":
        if "increased" in lower:
            return "原油进口周环比增加，会补充美国库存；如果商业原油仍然去库，说明炼厂加工或出口拉动更强，去库质量更高。"
        return "原油进口下降会削弱库存补充；如果同时商业原油去库，通常强化美国本土原油偏紧的判断。"
    if topic == "crude_inventory":
        if "decreased" in lower:
            return "商业原油去库是本周最核心的偏利多信号，代表美国原油平衡偏紧；若库存低于五年均值，WTI 对该数据更敏感。"
        return "商业原油累库说明美国原油端供需转松，对 WTI 偏利空；若库存仍低于五年均值，利空强度会被削弱。"
    if topic == "cushing":
        return _interpret_cushing(source_text)
    if topic == "gasoline":
        if "increased" in lower:
            return "汽油累库说明炼厂产出没有被终端充分吸收，对汽油裂解价差偏利空；若库存仍低于五年均值，利空幅度会被部分缓冲。"
        return "汽油去库说明出行消费或出口吸收供应，对汽油裂解价差偏利多，是成品油端的正反馈。"
    if topic == "distillate":
        if "increased" in lower:
            return "馏分油累库说明柴油供应压力缓解或需求不够强，对柴油裂解价差偏利空；若库存仍偏低，利空不一定持续。"
        return "馏分油去库说明柴油、取暖油或工业货运需求仍有支撑，对柴油裂解价差偏利多。"
    if topic == "demand":
        gasoline_down = "motor gasoline" in lower and "down" in lower
        distillate_up = "distillate" in lower and "up" in lower
        if gasoline_down and distillate_up:
            return "需求结构分化：汽油需求偏弱、馏分油需求偏强。原油端利多需要打折看，成品油内部更偏向柴油强于汽油。"
        if "up" in lower:
            return "四周产品供应量同比增长，说明终端需求有支撑；若库存同时去化，实体需求对价格偏利多。"
        return "四周产品供应量偏弱，说明终端需求不足；即便库存去化，也需要降低利多权重。"
    if topic == "price":
        if "decreased" in lower or "less than a week ago" in lower:
            return "价格周环比回落说明市场没有完全交易库存利多，宏观、风险溢价或未来供需预期可能压过了本周库存信号。"
        return "价格上涨说明市场正在放大库存或供应偏紧信号，库存利多更容易传导到盘面。"
    return "本句为 WPSR 关键事实，需要结合库存、需求和价格共同判断。"


def _extract_cushing_row(pdf: Any) -> str | None:
    page_text = _clean_text(pdf.pages[8].extract_text(x_tolerance=1, y_tolerance=3) or "")
    match = re.search(r"(Cushing\d*\s+\.+\s+\d+\.\d\s+\d+\.\d\s+[-\d.]+\s+\d+\.\d\s+[-\d.]+\s+\d+\.\d\s+[-\d.]+)", page_text)
    if not match:
        return None
    row = match.group(1)
    values = re.findall(r"-?\d+\.\d", row)
    if len(values) < 3:
        return row
    return row


def _interpret_cushing(source_text: str) -> str:
    signal = _signal_from_change(source_text)
    if signal == "bullish":
        return "库欣库存下降会强化 WTI 交割地紧张感，支撑近月合约和月差，是比全国库存更贴近 WTI 定价结构的利多信号。"
    if signal == "bearish":
        return "库欣库存上升会削弱 WTI 交割地紧张感，容易压制近月合约和月差，是偏利空信号。"
    return "库欣库存变化不明显，对 WTI 交割地结构的方向指引有限。"


def _signal_for_topic(topic: str, source_text: str) -> str:
    lower = source_text.lower()
    if topic in {"crude_inventory", "cushing", "gasoline", "distillate"}:
        return _signal_from_change(source_text)
    if topic == "refinery":
        utilization = _number_before(source_text, "% of their operable capacity")
        return "bullish" if utilization is not None and utilization >= 95 else "neutral"
    if topic == "demand":
        if "gasoline product supplied" in lower and "down" in lower:
            return "mixed"
        return "bullish" if "up" in lower else "bearish"
    if topic == "price":
        return "bearish" if "decreased" in lower or "less than a week ago" in lower else "bullish"
    return "neutral"


def _signal_from_change(source_text: str) -> str:
    lower = source_text.lower()
    if "decreased" in lower or re.search(r"difference\s+-", lower):
        return "bullish"
    if "increased" in lower or re.search(r"difference\s+[+]?\d", lower):
        return "bearish"
    if lower.startswith("cushing"):
        values = re.findall(r"-?\d+\.\d", source_text)
        if len(values) >= 3:
            change = float(values[2])
            if change < 0:
                return "bullish"
            if change > 0:
                return "bearish"
    return "neutral"


def _number_before(text: str, suffix: str) -> float | None:
    pattern = rf"([0-9]+(?:\.[0-9]+)?)\s*{re.escape(suffix)}"
    match = re.search(pattern, text)
    return float(match.group(1)) if match else None


def _extract_date(text: str, pattern: str) -> str | None:
    match = re.search(pattern, text)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None


def _clean_text(value: str) -> str:
    value = value.replace("＊", "'").replace("§", "")
    value = re.sub(r"\s+", " ", value)
    value = value.replace("Highl ", "").replace("lights ", "")
    value = value.replace("five- year", "five-year")
    return value.strip()


def _status(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "source_id": "eia.wpsr_pdf",
        "name": "EIA Weekly Petroleum Status Report PDF",
        "status": payload.get("status", "unknown"),
        "requires_key": False,
        "access_cost": "free",
        "latest_observation": payload.get("week_ending"),
        "records": len(payload.get("key_sentences") or []),
        "error": payload.get("error"),
        "source_url": payload.get("source_pdf"),
        "tested_at": utc_now(),
    }
