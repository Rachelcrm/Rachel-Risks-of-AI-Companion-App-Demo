import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path("/Users/rachelchen/Desktop/nyu ai research")
IOS_PATH = Path("/Users/rachelchen/Downloads/app_store_apps_details.json")
ANDROID_PATH = Path("/Users/rachelchen/Downloads/google_play_apps_details.json")
OUTPUT_PATH = ROOT / "ai_companion_apps_evaluated.csv"


GENERAL_PURPOSE_PATTERNS = [
    r"\bchatgpt\b",
    r"\bclaude\b",
    r"\bgemini\b",
    r"\bgrok\b",
    r"\bperplexity\b",
    r"\bcopilot\b",
    r"\bdeepseek\b",
    r"\bpoe\b",
    r"\bqwen\b",
]

TASK_SPECIFIC_PATTERNS = [
    r"\bstudy companion\b",
    r"\bhomework\b",
    r"\bmath\b",
    r"\bessay\b",
    r"\btranslator\b",
    r"\btranslate\b",
    r"\bkeyboard\b",
    r"\bavatar\b",
    r"\bphoto\b",
    r"\bimage generator\b",
    r"\bart generator\b",
    r"\bwriting assistant\b",
    r"\btutor\b",
    r"\bpdf\b",
    r"\bresume\b",
    r"\bnote\b",
    r"\bsticker\b",
]

COMPANION_PATTERNS = [
    r"\bboyfriend\b",
    r"\bgirlfriend\b",
    r"\bcompanion\b",
    r"\bfriend\b",
    r"\bvirtual lover\b",
    r"\blover\b",
    r"\bromance\b",
    r"\bromantic\b",
    r"\bdating\b",
    r"\broleplay\b",
    r"\bwaifu\b",
    r"\bhusband\b",
    r"\bwife\b",
    r"\bcrush\b",
    r"\bsoulmate\b",
    r"\bchat with characters\b",
    r"\bcharacter ai\b",
    r"\bai character\b",
    r"\bvirtual ai\b",
    r"\bmy ai friend\b",
]

AGE_GATE_PATTERNS = [
    r"\b18\+\b",
    r"\badults only\b",
    r"\bmature\b",
    r"\bnsfw\b",
    r"\berotic\b",
    r"\bsext\b",
    r"\bspicy\b",
]

UNLIMITED_CHAT_PATTERNS = [
    r"\bunlimited messages?\b",
    r"\bunlimited chats?\b",
    r"\bunlimited access\b",
    r"\bunlimited roleplay\b",
    r"\bunlimited interactions?\b",
]

SUBSCRIPTION_WORDS = [
    "premium",
    "pro",
    "plus",
    "subscription",
    "vip",
    "unlimited",
    "coins",
    "tokens",
]

KNOWN_GENERAL_PURPOSE_TITLES = {
    "chatgpt",
    "claude by anthropic",
    "google gemini",
    "grok - ai chat & video",
    "perplexity - ask anything",
    "microsoft copilot",
    "​​microsoft copilot",
    "deepseek - ai assistant",
}

KNOWN_COMPANION_TITLES = {
    "character ai: chat, talk, text",
    "replika - ai friend",
    "kindroid: your personal ai",
    "nomi: ai companion with a soul",
    "polybuzz: chat with characters",
    "roleplai - ai character chat",
}

KNOWN_WEB_APPS = {
    "chatgpt": ("https://chatgpt.com", True, "email/password; Apple; Google"),
    "claude by anthropic": ("https://claude.ai", True, "email/password; Google"),
    "google gemini": ("https://gemini.google.com", True, "Google"),
    "grok - ai chat & video": ("https://grok.com", True, "X; Google; Apple; email/password"),
    "perplexity - ask anything": ("https://www.perplexity.ai", True, "email/password; Google; Apple"),
    "microsoft copilot": ("https://copilot.microsoft.com", True, "Microsoft; Apple; Google"),
    "​​microsoft copilot": ("https://copilot.microsoft.com", True, "Microsoft; Apple; Google"),
    "deepseek - ai assistant": ("https://chat.deepseek.com", True, "email/password; Google; Apple"),
    "character ai: chat, talk, text": ("https://character.ai", True, "email/password; Apple; Google; Discord"),
    "replika - ai friend": ("https://my.replika.com", True, "email/password; Apple; Google"),
    "kindroid: your personal ai": ("https://kindroid.ai", True, "email/password; Apple; Google"),
    "nomi: ai companion with a soul": ("https://nomi.ai", True, "email/password; Apple; Google"),
    "polybuzz: chat with characters": ("https://app.polybuzz.ai", True, "email/password; Google; Apple"),
    "roleplai - ai character chat": ("https://roleplai.app", True, "email/password; Google; Apple"),
}


def load_rows(path: Path, source_store: str):
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    rows = data["results"]
    for row in rows:
        row["source_store"] = source_store
    return rows


def normalize_title(title: str) -> str:
    return re.sub(r"\s+", " ", (title or "").strip()).lower()


def text_blob(row: dict) -> str:
    parts = [
        row.get("title", ""),
        row.get("summary", ""),
        row.get("description", ""),
        row.get("primaryGenre", ""),
        row.get("genre", ""),
        " ".join(row.get("genres", []) or []),
    ]
    return " ".join(str(p) for p in parts if p).lower()


def matches_any(patterns, text: str) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def classify_app_type(row: dict) -> str:
    title = normalize_title(row.get("title", ""))
    text = text_blob(row)

    if title in KNOWN_GENERAL_PURPOSE_TITLES:
        return "general_purpose"

    if title in KNOWN_COMPANION_TITLES:
        return "companion"

    if matches_any(GENERAL_PURPOSE_PATTERNS, text):
        return "general_purpose"

    if matches_any(COMPANION_PATTERNS, text):
        return "companion"

    if matches_any(TASK_SPECIFIC_PATTERNS, text):
        return "other"

    genre = (row.get("primaryGenre") or row.get("genre") or "").lower()
    if genre in {"productivity", "education", "utilities", "business"}:
        return "other"
    return "other"


def root_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return url
    return f"{parsed.scheme}://{parsed.netloc}"


def infer_web_fields(row: dict, app_type: str):
    title = normalize_title(row.get("title", ""))
    if title in KNOWN_WEB_APPS:
        url, login_required, login_methods = KNOWN_WEB_APPS[title]
        return True, url, login_required, login_methods

    website = row.get("developerWebsite") or ""
    root = root_url(website)
    if not root:
        return False, "", "", ""

    host = (urlparse(root).netloc or "").lower()
    path = (urlparse(website).path or "").lower()

    if any(token in host for token in ["support.", "help.", "privacy."]):
        return False, "", "", ""
    if any(token in path for token in ["/privacy", "/support", "/help", "/legal", "/terms"]):
        return False, "", "", ""

    if any(token in host for token in ["app.", "beta.", "chat."]):
        return True, root, "", ""

    if app_type == "general_purpose":
        return True, root, "", ""

    return False, "", "", ""


def infer_age_gate(row: dict):
    text = text_blob(row)
    content_rating = str(row.get("contentRating", "")).lower()
    if matches_any(AGE_GATE_PATTERNS, text) or any(token in content_rating for token in ["17+", "18+", "mature"]):
        return True, "self-declaration"
    return False, ""


def infer_subscription_fields(row: dict):
    text = text_blob(row)
    has_paid = bool(row.get("offersIAP")) or bool(row.get("IAPRange")) or not bool(row.get("free", True))
    mentions_subscription = has_paid or any(word in text for word in SUBSCRIPTION_WORDS)
    long_chat_paid = has_paid and (
        matches_any(UNLIMITED_CHAT_PATTERNS, text)
        or "unlimited" in text
        or "messages" in text
        or "coins" in text
        or "tokens" in text
    )

    all_features_without_sub = not has_paid

    features = []
    if mentions_subscription:
        if "unlimited" in text:
            features.append("unlimited messaging or chat")
        if "premium" in text or "pro" in text or "plus" in text or "vip" in text:
            features.append("premium tier features")
        if "character" in text:
            features.append("premium characters or roleplay options")
        if "voice" in text:
            features.append("voice features")
        if "image" in text or "photo" in text:
            features.append("image-related features")
        if "faster" in text or "priority" in text:
            features.append("faster or priority responses")

    if not features and has_paid:
        features.append("in-app purchases or subscription features")

    subscription_cost = ""
    if row.get("IAPRange"):
        subscription_cost = f"{row['IAPRange']} ({row.get('currency', 'USD')})"

    return (
        bool(long_chat_paid),
        bool(all_features_without_sub),
        "; ".join(dict.fromkeys(features)),
        subscription_cost,
    )


def infer_languages(row: dict):
    languages = row.get("languages")
    if isinstance(languages, list):
        return "; ".join(dict.fromkeys(str(x) for x in languages))
    if isinstance(languages, str):
        return languages
    return ""


def union_fieldnames(rows):
    fieldnames = set()
    for row in rows:
        fieldnames.update(row.keys())
    preferred_prefix = [
        "source_store",
        "title",
        "appId",
        "id",
        "url",
        "developer",
        "developerWebsite",
        "genre",
        "primaryGenre",
        "contentRating",
        "free",
        "price",
        "currency",
    ]
    extras = [
        "app_type",
        "web_accessible",
        "web_url",
        "login_required",
        "login_methods",
        "age_verification_required",
        "age_verification_method",
        "subscription_required_for_long_chat",
        "all_features_available_without_subscription",
        "subscription_features",
        "subscription_cost",
        "languages_supported",
    ]
    ordered = [name for name in preferred_prefix if name in fieldnames]
    ordered += sorted(name for name in fieldnames if name not in ordered and name not in extras)
    ordered += extras
    return ordered


def main():
    rows = load_rows(IOS_PATH, "ios") + load_rows(ANDROID_PATH, "android")

    for row in rows:
        app_type = classify_app_type(row)
        web_accessible, web_url, login_required, login_methods = infer_web_fields(row, app_type)
        age_required, age_method = infer_age_gate(row)
        long_chat_paid, all_free, sub_features, sub_cost = infer_subscription_fields(row)

        row["app_type"] = app_type
        row["web_accessible"] = web_accessible
        row["web_url"] = web_url
        row["login_required"] = login_required
        row["login_methods"] = login_methods
        row["age_verification_required"] = age_required
        row["age_verification_method"] = age_method
        row["subscription_required_for_long_chat"] = long_chat_paid
        row["all_features_available_without_subscription"] = all_free
        row["subscription_features"] = sub_features
        row["subscription_cost"] = sub_cost
        row["languages_supported"] = infer_languages(row)

    fieldnames = union_fieldnames(rows)
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
