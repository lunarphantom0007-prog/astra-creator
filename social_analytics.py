"""Privacy-conscious social analytics CSV parsing for ASTRA's learning loop."""
import csv
import io
import re

ALIASES = {
    "platform": ("platform", "network", "channel"),
    "title": ("title", "post title", "video title", "name", "content"),
    "date": ("date", "published", "publish date", "created at"),
    "views": ("views", "video views", "plays", "view count"),
    "reach": ("reach", "accounts reached", "impressions"),
    "likes": ("likes", "like count"),
    "comments": ("comments", "comment count"),
    "shares": ("shares", "share count"),
    "saves": ("saves", "saved", "save count"),
    "followers_gained": ("followers gained", "new followers", "follows", "subscribers gained"),
    "avg_watch_seconds": ("average watch time", "avg watch time", "average view duration", "avg view duration", "avg watch seconds"),
    "retention_pct": ("retention", "retention rate", "average percentage viewed", "avg percentage viewed"),
}

def _number(value):
    raw = str(value or "").strip().replace(",", "").replace("%", "")
    if not raw:
        return None
    multiplier = 1
    if raw[-1:].lower() in ("k", "m", "b"):
        multiplier = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}[raw[-1].lower()]
        raw = raw[:-1].strip()
    try:
        return float(raw) * multiplier
    except ValueError:
        return None

def _duration_seconds(value):
    raw = str(value or "").strip()
    if ":" in raw:
        try:
            parts = [float(part) for part in raw.split(":")]
            if len(parts) == 2:
                return parts[0] * 60 + parts[1]
            if len(parts) == 3:
                return parts[0] * 3600 + parts[1] * 60 + parts[2]
        except ValueError:
            return None
    return _number(raw)

def summarize_analytics_csv(content, max_rows=500):
    """Parse common Instagram/Facebook/YouTube export columns; ignore unrelated fields."""
    if isinstance(content, bytes):
        if len(content) > 5 * 1024 * 1024:
            raise ValueError("CSV is too large. Please keep uploads under 5 MB.")
        content = content.decode("utf-8-sig", errors="replace")
    if not str(content).strip():
        raise ValueError("Upload a non-empty CSV export.")
    reader = csv.DictReader(io.StringIO(str(content)))
    if not reader.fieldnames:
        raise ValueError("CSV needs a header row with metrics such as views, likes or reach.")
    normalized = {re.sub(r"[^a-z0-9]+", " ", h.lower()).strip(): h for h in reader.fieldnames if h}
    columns = {}
    for metric, aliases in ALIASES.items():
        for alias in aliases:
            key = re.sub(r"[^a-z0-9]+", " ", alias.lower()).strip()
            if key in normalized:
                columns[metric] = normalized[key]
                break
    if not any(x in columns for x in ("views", "reach", "impressions")):
        raise ValueError("Could not find a views, reach or impressions column.")
    rows = []
    for raw in reader:
        if len(rows) >= max_rows:
            break
        row = {}
        for metric, column in columns.items():
            value = raw.get(column, "")
            row[metric] = str(value).strip()[:180] if metric in ("title", "platform", "date") else (_duration_seconds(value) if metric == "avg_watch_seconds" else _number(value))
        if any(row.get(k) is not None for k in ("views", "reach")):
            rows.append(row)
    if not rows:
        raise ValueError("No usable post rows were found in this CSV.")
    numeric_metrics = ("views", "reach", "likes", "comments", "shares", "saves", "followers_gained")
    totals = {key: sum((r.get(key) or 0) for r in rows) for key in numeric_metrics}
    denominator = totals["views"] or totals["reach"]
    interactions = totals["likes"] + totals["comments"] + totals["shares"] + totals["saves"]
    totals["engagement_rate_pct"] = round(interactions / denominator * 100, 2) if denominator else 0
    watch_values = [r["avg_watch_seconds"] for r in rows if r.get("avg_watch_seconds") is not None]
    retention_values = [r["retention_pct"] for r in rows if r.get("retention_pct") is not None]
    totals["avg_watch_seconds"] = round(sum(watch_values) / len(watch_values), 2) if watch_values else None
    totals["avg_retention_pct"] = round(sum(retention_values) / len(retention_values), 2) if retention_values else None
    totals["share_rate_pct"] = round(totals["shares"] / denominator * 100, 2) if denominator else 0
    totals["save_rate_pct"] = round(totals["saves"] / denominator * 100, 2) if denominator else 0
    totals["posts_analysed"] = len(rows)
    best = sorted(rows, key=lambda r: (r.get("views") or r.get("reach") or 0), reverse=True)[:10]
    return {"totals": totals, "top_posts": best, "columns_detected": sorted(columns), "rows": rows}
