from urllib.parse import urlparse
from datetime import datetime, timezone
import re
import uuid

SUSPICIOUS_WORDS = {
    "login": 8, "verify": 8, "urgent": 10, "free": 5, "bonus": 5,
    "wallet": 4, "payment": 4, "claim": 5, "update": 4, "secure": 3,
    "bank": 4, "kyc": 8, "refund": 7, "prize": 7
}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "rb.gy"}

def extract_indicators(text):
    text = str(text or "")
    urls = re.findall(r'(?i)\b(?:https?://|www\.)[^\s<>"\']+', text)
    emails = re.findall(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b', text)
    phones = re.findall(r'(?<!\w)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\w)', text)
    # Candidate UPI IDs only; no account ownership inference.
    upis = re.findall(r'(?i)\b[a-z0-9._-]{2,}@[a-z][a-z0-9.-]{1,}\b', text)
    handles = re.findall(r'(?<!\w)@[A-Za-z0-9_]{3,}', text)
    return {
        "urls": sorted(set(x.rstrip(".,);]") for x in urls)),
        "emails": sorted(set(emails)),
        "phone_candidates": sorted(set(phones)),
        "upi_candidates": sorted(set(upis)),
        "social_handles": sorted(set(handles))
    }

def analyze_complaint(text):
    return extract_indicators(text)

def analyze_url(raw_url, context=""):
    raw_url = (raw_url or "").strip()
    if not raw_url:
        return {"error": "Please enter a URL."}
    candidate = raw_url if "://" in raw_url else "https://" + raw_url
    try:
        parsed = urlparse(candidate)
        host = parsed.hostname
        if not host or "." not in host:
            return {"error": "Please enter a valid hostname, such as https://example.com."}
        host = host.lower().strip(".")
    except Exception:
        return {"error": "URL could not be parsed."}

    flags = []
    def add(name, reason, points):
        flags.append({"name": name, "reason": reason, "points": points})

    if parsed.scheme != "https":
        add("HTTP instead of HTTPS", "The URL does not use HTTPS. This is a security weakness, not proof of fraud.", 8)
    if "@" in parsed.netloc:
        add("URL contains @ character", "The authority section contains @, which can be used to confuse readers about the actual host.", 15)
    if len(raw_url) > 100:
        add("Unusually long URL", "Long URLs can obscure the actual destination and deserve manual review.", 5)
    if host.count("-") >= 2:
        add("Multiple hyphens in hostname", "The hostname contains multiple hyphens; review brand identity and ownership.", 7)
    if re.search(r'\d{4,}', host):
        add("Long numeric sequence in hostname", "A long numeric sequence appears in the hostname.", 7)
    if host in SHORTENERS:
        add("URL shortener", "The destination is obscured by a URL-shortening service.", 10)
    if len(host.split(".")[0]) > 25:
        add("Long subdomain/host label", "The first hostname label is unusually long.", 5)
    words = set(re.findall(r"[a-z]+", (host + " " + parsed.path + " " + context).lower()))
    for word, pts in SUSPICIOUS_WORDS.items():
        if word in words:
            add(f"Sensitive keyword: {word}", f"The keyword '{word}' appears in the URL or supplied context. Context is required to interpret it.", pts)
    indicators = extract_indicators(context)
    indicators["domains"] = [host]
    # Keep score bounded; overlapping indicators are intentionally capped.
    score = min(100, sum(x["points"] for x in flags))
    level = "Low" if score < 20 else "Medium" if score < 45 else "High" if score < 70 else "Critical"
    return {
        "assessment_id": str(uuid.uuid4())[:8].upper(),
        "url": raw_url,
        "normalized_url": candidate,
        "domain": host,
        "scheme": parsed.scheme,
        "path": parsed.path,
        "risk_score": score,
        "risk_level": level,
        "flags": flags,
        "indicators": indicators,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "method": "Offline URL-structure rules; no network request"
    }
