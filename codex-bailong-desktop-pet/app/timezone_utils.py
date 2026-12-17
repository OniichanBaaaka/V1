"""Timezone management for desktop pet display."""
from datetime import datetime, timezone, timedelta, tzinfo
import re
from i18n import get_language, LANG_VI, LANG_EN, LANG_ZH

TIMEZONE_CHOICES = [
    ("system", "系统时间（自动）", "System Time (Auto)", "Giờ hệ thống (tự động)"),
    ("UTC+7", "UTC+7（越南、泰国、雅加达）", "UTC+7 (Vietnam, Thailand, Jakarta)", "UTC+7 (Việt Nam, Thái Lan, Jakarta)"),
    ("UTC+8", "UTC+8（北京、新加坡、中国台湾）", "UTC+8 (Beijing, Singapore, Taiwan)", "UTC+8 (Bắc Kinh, Singapore, Đài Loan)"),
    ("UTC+9", "UTC+9（东京、首尔）", "UTC+9 (Tokyo, Seoul)", "UTC+9 (Tokyo, Seoul)"),
    ("UTC+0", "UTC+0（伦敦、国际标准时间）", "UTC+0 (London, UTC)", "UTC+0 (London, Giờ quốc tế UTC)"),
    ("UTC+1", "UTC+1（巴黎、柏林、罗马）", "UTC+1 (Paris, Berlin, Rome)", "UTC+1 (Paris, Berlin, Rome)"),
    ("UTC+2", "UTC+2（开罗、雅典、基辅）", "UTC+2 (Cairo, Athens, Kyiv)", "UTC+2 (Cairo, Athens, Kyiv)"),
    ("UTC+3", "UTC+3（莫斯科、利雅得、伊斯坦布尔）", "UTC+3 (Moscow, Riyadh, Istanbul)", "UTC+3 (Moscow, Riyadh, Istanbul)"),
    ("UTC+5:30", "UTC+5:30（新德里、孟买）", "UTC+5:30 (New Delhi, Mumbai)", "UTC+5:30 (New Delhi, Mumbai)"),
    ("UTC+10", "UTC+10（悉尼、墨尔本）", "UTC+10 (Sydney, Melbourne)", "UTC+10 (Sydney, Melbourne)"),
    ("UTC-4", "UTC-4（圣地亚哥、马瑙斯）", "UTC-4 (Santiago, Manaus)", "UTC-4 (Santiago, Manaus)"),
    ("UTC-5", "UTC-5（纽约、多伦多、迈阿密）", "UTC-5 (New York, Toronto, Miami)", "UTC-5 (New York, Toronto, Miami)"),
    ("UTC-6", "UTC-6（芝加哥、墨西哥城）", "UTC-6 (Chicago, Mexico City)", "UTC-6 (Chicago, Mexico City)"),
    ("UTC-7", "UTC-7（丹佛、菲尼克斯）", "UTC-7 (Denver, Phoenix)", "UTC-7 (Denver, Phoenix)"),
    ("UTC-8", "UTC-8（洛杉矶、旧金山、温哥华）", "UTC-8 (Los Angeles, San Francisco, Vancouver)", "UTC-8 (Los Angeles, San Francisco, Vancouver)"),
    ("UTC-9", "UTC-9（安克雷奇）", "UTC-9 (Anchorage)", "UTC-9 (Anchorage)"),
    ("UTC-10", "UTC-10（檀香山）", "UTC-10 (Honolulu)", "UTC-10 (Honolulu)"),
]

_ACTIVE_KEY = "UTC+8"
_ACTIVE_TZ: tzinfo = timezone(timedelta(hours=8))


def resolve_timezone(tz_key: str = "system") -> tzinfo:
    """Resolve a timezone key into a datetime.timezone object."""
    if not tz_key or tz_key in ("system", "auto"):
        tz = datetime.now().astimezone().tzinfo
        return tz if tz is not None else timezone.utc
    m = re.match(r"^UTC([+-])(\d+)(?::(\d+))?$", tz_key)
    if m:
        sign = 1 if m.group(1) == "+" else -1
        hours = int(m.group(2))
        mins = int(m.group(3) or 0)
        return timezone(timedelta(minutes=sign * (hours * 60 + mins)))
    return timezone(timedelta(hours=8))


def set_active_timezone(tz_key: str) -> None:
    """Set active display timezone."""
    global _ACTIVE_KEY, _ACTIVE_TZ
    _ACTIVE_KEY = tz_key or "system"
    _ACTIVE_TZ = resolve_timezone(_ACTIVE_KEY)


def get_active_timezone() -> tzinfo:
    """Get active datetime.timezone."""
    return _ACTIVE_TZ


def get_active_timezone_key() -> str:
    """Get current active timezone key."""
    return _ACTIVE_KEY


def get_timezone_display(tz_key: str | None = None) -> str:
    """Get formatted timezone suffix string for display."""
    key = tz_key or _ACTIVE_KEY
    lang = get_language()
    tz = resolve_timezone(key)
    now = datetime.now(tz)
    offset = now.utcoffset() or timedelta(0)
    total_mins = int(offset.total_seconds() // 60)
    sign = "+" if total_mins >= 0 else "-"
    abs_mins = abs(total_mins)
    h, m = divmod(abs_mins, 60)
    offset_str = f"UTC{sign}{h}" if m == 0 else f"UTC{sign}{h}:{m:02d}"

    if key == "system":
        if lang == LANG_VI:
            return f" (Hệ thống {offset_str})"
        elif lang == LANG_EN:
            return f" (System {offset_str})"
        return f"（系统 {offset_str}）"

    if offset_str == "UTC+8":
        if lang == LANG_VI:
            return " (Giờ Bắc Kinh)"
        elif lang == LANG_EN:
            return " (Beijing Time)"
        return "（北京时间）"

    if offset_str == "UTC+7":
        if lang == LANG_VI:
            return " (Giờ Việt Nam UTC+7)"
        elif lang == LANG_EN:
            return " (Vietnam Time UTC+7)"
        return "（UTC+7 越南时间）"

    if lang == LANG_ZH:
        return f"（{offset_str}）"
    return f" ({offset_str})"
