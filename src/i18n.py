"""Bilingual UI strings (Arabic / English).

Every visible label goes through :func:`t`.  The active language is a module
level setting because the app has exactly one window; widgets re-read the
strings in their ``retranslate()`` method when the language changes.
"""

from __future__ import annotations

from typing import Any

DEFAULT_LANGUAGE = "ar"
LANGUAGES = ("ar", "en")

_LANG = DEFAULT_LANGUAGE


def set_language(code: str) -> None:
    global _LANG
    _LANG = code if code in LANGUAGES else DEFAULT_LANGUAGE


def current_language() -> str:
    return _LANG


def is_rtl() -> bool:
    return _LANG == "ar"


def t(key: str, **kwargs: Any) -> str:
    """Translate *key* into the active language, formatting placeholders."""
    table = _STRINGS.get(key)
    if table is None:
        return key
    text = table.get(_LANG) or table.get("en") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text


# ─────────────────────────────────────────────────────────────────────
#  Sections
# ─────────────────────────────────────────────────────────────────────

SECTIONS: dict[str, dict[str, str]] = {
    "Check": {
        "icon": "search",
        "ar": "الفحص",
        "en": "Checks",
        "desc_ar": "افحص العتاد والإعدادات الأساسية قبل أي تعديل.",
        "desc_en": "Inspect hardware and baseline settings before changing anything.",
    },
    "Refresh": {
        "icon": "refresh",
        "ar": "إعادة الضبط",
        "en": "Refresh",
        "desc_ar": "أعد تثبيت النظام أو أعد ضبطه على حالة نظيفة.",
        "desc_en": "Reinstall Windows or return the machine to a clean state.",
    },
    "Setup": {
        "icon": "sliders",
        "ar": "الإعداد",
        "en": "Setup",
        "desc_ar": "إعدادات أولية: التفعيل، اللغة، تطبيقات الإقلاع.",
        "desc_en": "First-run setup: activation, region, startup apps.",
    },
    "Installers": {
        "icon": "package",
        "ar": "المثبتات",
        "en": "Installers",
        "desc_ar": "ثبّت البرامج والأدوات الأساسية بسرعة.",
        "desc_en": "Install essential programs and tools in one go.",
    },
    "Graphics": {
        "icon": "monitor",
        "ar": "الرسوميات",
        "en": "Graphics",
        "desc_ar": "سواقات كرت الشاشة، الإعدادات، والدقة.",
        "desc_en": "GPU drivers, tuning, and display settings.",
    },
    "Windows": {
        "icon": "windows",
        "ar": "ويندوز",
        "en": "Windows",
        "desc_ar": "تخصيص النظام وإزالة التطبيقات غير المرغوبة.",
        "desc_en": "Tune the OS and remove unwanted apps.",
    },
    "Hardware": {
        "icon": "cpu",
        "ar": "العتاد",
        "en": "Hardware",
        "desc_ar": "الماوس، الكنترولر، الشاشة، والشبكة.",
        "desc_en": "Mouse, controller, monitor, and network tuning.",
    },
    "Advanced": {
        "icon": "shield",
        "ar": "متقدم",
        "en": "Advanced",
        "desc_ar": "تعديلات عميقة — استخدمها بحذر شديد.",
        "desc_en": "Deep system tweaks — use with care.",
    },
}

SECTION_ORDER = list(SECTIONS.keys())


def section_label(key: str) -> str:
    data = SECTIONS.get(key)
    if not data:
        return key
    return data[_LANG]


def section_description(key: str) -> str:
    data = SECTIONS.get(key)
    if not data:
        return ""
    return data.get(f"desc_{_LANG}", "")


def section_icon(key: str) -> str:
    return SECTIONS.get(key, {}).get("icon", "file-text")


# ─────────────────────────────────────────────────────────────────────
#  Strings
# ─────────────────────────────────────────────────────────────────────

_STRINGS: dict[str, dict[str, str]] = {
    # App / shell
    "app.name": {"ar": "Ultimate", "en": "Ultimate"},
    "app.tagline": {"ar": "تحسين ويندوز", "en": "Windows tweaks"},
    "app.title": {
        "ar": "Ultimate — مكتبة سكربتات ويندوز",
        "en": "Ultimate — Windows Scripts Toolkit",
    },
    "app.subtitle_counts": {
        "ar": "{scripts} سكربت في {sections} أقسام",
        "en": "{scripts} scripts across {sections} sections",
    },
    # Search
    "search.placeholder": {
        "ar": "ابحث بالاسم أو الوصف أو الوسم…",
        "en": "Search by name, description or tag…",
    },
    "search.clear": {"ar": "مسح البحث", "en": "Clear search"},
    "search.results": {"ar": "{n} نتيجة", "en": "{n} results"},
    # Navigation
    "nav.library": {"ar": "المكتبة", "en": "LIBRARY"},
    "nav.all": {"ar": "كل السكربتات", "en": "All scripts"},
    "nav.favorites": {"ar": "المفضلة", "en": "Favorites"},
    "nav.sections": {"ar": "الأقسام", "en": "SECTIONS"},
    "nav.toggle": {"ar": "إظهار/إخفاء الشريط", "en": "Toggle sidebar"},
    # Filters
    "filter.risk": {"ar": "الخطورة", "en": "Risk"},
    "risk.all": {"ar": "الكل", "en": "All"},
    "risk.high": {"ar": "عالية", "en": "High"},
    "risk.medium": {"ar": "متوسطة", "en": "Medium"},
    "risk.low": {"ar": "منخفضة", "en": "Low"},
    "filter.favorites": {"ar": "المفضلة", "en": "Favorites"},
    "filter.sort": {"ar": "ترتيب", "en": "Sort"},
    "sort.default": {"ar": "الافتراضي", "en": "Default"},
    "sort.name": {"ar": "الاسم", "en": "Name"},
    "sort.risk": {"ar": "الخطورة", "en": "Risk level"},
    "sort.recent": {"ar": "الأحدث تعديلاً", "en": "Recently modified"},
    "filter.clear": {"ar": "مسح الفلاتر", "en": "Clear filters"},
    "filter.active": {"ar": "فلاتر مفعّلة", "en": "Filters active"},
    # Counts
    "count.showing": {"ar": "عرض {n} من {total}", "en": "Showing {n} of {total}"},
    "count.scripts": {"ar": "{n} سكربت", "en": "{n} scripts"},
    # Cards
    "card.view": {"ar": "عرض", "en": "View"},
    "card.favorite.add": {"ar": "أضف إلى المفضلة", "en": "Add to favorites"},
    "card.favorite.remove": {"ar": "إزالة من المفضلة", "en": "Remove from favorites"},
    "card.restart": {"ar": "إعادة تشغيل", "en": "Restart"},
    "card.admin": {"ar": "مسؤول", "en": "Admin"},
    "card.internet": {"ar": "إنترنت", "en": "Internet"},
    # Empty state
    "empty.title": {"ar": "لا توجد سكربتات مطابقة", "en": "No matching scripts"},
    "empty.body": {
        "ar": "جرّب كلمة بحث مختلفة أو أزل الفلاتر.",
        "en": "Try a different search term or clear the filters.",
    },
    "empty.favorites.title": {"ar": "المفضلة فاضية", "en": "No favorites yet"},
    "empty.favorites.body": {
        "ar": "اضغط على النجمة في أي سكربت لإضافته هنا.",
        "en": "Click the star on any script to keep it here.",
    },
    # Detail panel
    "detail.tab.overview": {"ar": "نظرة عامة", "en": "Overview"},
    "detail.tab.code": {"ar": "الكود", "en": "Code"},
    "detail.close": {"ar": "إغلاق (Esc)", "en": "Close (Esc)"},
    "detail.action.run": {"ar": "تشغيل السكربت", "en": "Run script"},
    "detail.action.copy": {"ar": "نسخ", "en": "Copy"},
    "detail.action.save": {"ar": "حفظ نسخة", "en": "Save copy"},
    "detail.action.folder": {"ar": "فتح المجلد", "en": "Show in folder"},
    "detail.details": {"ar": "تفاصيل", "en": "Details"},
    "detail.section": {"ar": "القسم", "en": "Section"},
    "detail.file": {"ar": "الملف", "en": "File"},
    "detail.size": {"ar": "الحجم", "en": "Size"},
    "detail.lines": {"ar": "الأسطر", "en": "Lines"},
    "detail.lines_count": {"ar": "{n} سطر", "en": "{n} lines"},
    "detail.modified": {"ar": "آخر تعديل", "en": "Modified"},
    "detail.restart": {"ar": "إعادة تشغيل", "en": "Restart"},
    "detail.tags": {"ar": "الوسوم", "en": "Tags"},
    "detail.outputs": {"ar": "ماذا يفعل السكربت", "en": "What this script does"},
    "detail.outputs.more": {"ar": "+{n} سطر آخر", "en": "+{n} more lines"},
    "detail.admin_note": {
        "ar": "يطلب صلاحيات المسؤول عند التشغيل.",
        "en": "Requests administrator rights when launched.",
    },
    "detail.no_description": {
        "ar": "لا يوجد وصف لهذا السكربت بعد.",
        "en": "No description available for this script yet.",
    },
    "detail.risk.high": {
        "ar": "خطورة عالية: يعدّل إعدادات أمان أو نظام حساسة. اعمل نقطة استعادة قبل التشغيل.",
        "en": "High risk: changes security or core system settings. Create a restore point first.",
    },
    "detail.risk.medium": {
        "ar": "خطورة متوسطة: راجع الكود قبل التشغيل.",
        "en": "Medium risk: review the code before running.",
    },
    "detail.risk.low": {
        "ar": "خطورة منخفضة: تعديل محدود الأثر.",
        "en": "Low risk: limited impact.",
    },
    "detail.yes": {"ar": "نعم", "en": "Yes"},
    "detail.no": {"ar": "لا", "en": "No"},
    "detail.empty": {
        "ar": "اختر سكربتاً لعرض الكود والتفاصيل.",
        "en": "Select a script to see its code and details.",
    },
    # Actions / toasts
    "toast.copied": {"ar": "تم نسخ الكود إلى الحافظة", "en": "Code copied to clipboard"},
    "toast.saved": {"ar": "تم الحفظ في {path}", "en": "Saved to {path}"},
    "toast.favorite.added": {"ar": "تمت الإضافة للمفضلة", "en": "Added to favorites"},
    "toast.favorite.removed": {"ar": "تمت الإزالة من المفضلة", "en": "Removed from favorites"},
    "toast.run": {"ar": "جارٍ تشغيل السكربت…", "en": "Launching script…"},
    "toast.run_failed": {"ar": "تعذّر تشغيل السكربت", "en": "Could not launch the script"},
    "toast.open_failed": {"ar": "تعذّر فتح المجلد", "en": "Could not open the folder"},
    "toast.copy_failed": {"ar": "تعذّر النسخ", "en": "Could not copy the code"},
    "toast.settings_saved": {"ar": "تم تحديث الإعدادات", "en": "Settings updated"},
    # Dialog: run
    "dialog.run.title": {"ar": "تشغيل السكربت", "en": "Run script"},
    "dialog.run.body": {
        "ar": "سيتم تشغيل «{title}» بصلاحيات المسؤول في نافذة PowerShell منفصلة.",
        "en": "“{title}” will run with administrator rights in a separate PowerShell window.",
    },
    "dialog.run.high": {
        "ar": "هذا السكربت عالي الخطورة ويمكن أن يغيّر إعدادات أمان أو نظام أساسية.",
        "en": "This script is high risk and can change core security or system settings.",
    },
    "dialog.run.restore": {
        "ar": "أنشئ نقطة استعادة قبل التشغيل (موصى به)",
        "en": "Create a restore point first (recommended)",
    },
    "dialog.run.downloads": {
        "ar": "هذا السكربت ينزّل ملفات من الإنترنت ويشغّلها بصلاحيات المسؤول، ومعظم السكربتات لا تتحقق من سلامة الملفات.",
        "en": "This script downloads files from the internet and runs with administrator rights; most scripts do not verify what they download.",
    },
    "dialog.run.ack": {
        "ar": "أفهم المخاطر وأتحمّل المسؤولية",
        "en": "I understand the risk and take responsibility",
    },
    "dialog.run.confirm": {"ar": "تشغيل", "en": "Run"},
    "dialog.run.cancel": {"ar": "إلغاء", "en": "Cancel"},
    "dialog.run.review": {"ar": "راجع الكود أولاً", "en": "Review the code first"},
    # Dialog: save
    "dialog.save.title": {"ar": "حفظ نسخة من السكربت", "en": "Save a copy of the script"},
    "dialog.save.filter": {"ar": "سكربت PowerShell (*.ps1)", "en": "PowerShell script (*.ps1)"},
    # Dialog: error
    "dialog.error.title": {"ar": "خطأ غير متوقع", "en": "Unexpected error"},
    "dialog.error.body": {
        "ar": "حدث خطأ غير متوقع. التفاصيل محفوظة في ملف السجل.",
        "en": "Something went wrong. Details were written to the log file.",
    },
    "dialog.error.log": {"ar": "ملف السجل", "en": "Log file"},
    "dialog.error.copy": {"ar": "نسخ التفاصيل", "en": "Copy details"},
    "dialog.ok": {"ar": "موافق", "en": "OK"},
    # Footer
    "footer.ready": {"ar": "جاهز", "en": "Ready"},
    "footer.source": {"ar": "المصدر: {dir}", "en": "Source: {dir}"},
    "footer.shortcuts": {
        "ar": "Ctrl+F بحث · Esc إغلاق · Ctrl+1…8 أقسام",
        "en": "Ctrl+F search · Esc close · Ctrl+1…8 sections",
    },
    "footer.version": {"ar": "الإصدار {v}", "en": "v{v}"},
    # Theme / language tooltips
    "theme.to_light": {"ar": "الوضع الفاتح", "en": "Light mode"},
    "theme.to_dark": {"ar": "الوضع الداكن", "en": "Dark mode"},
    "lang.switch": {"ar": "English", "en": "العربية"},
    "lang.tooltip": {"ar": "تبديل اللغة", "en": "Switch language"},
    # Shortcut section titles
    "shortcut.search": {"ar": "بحث", "en": "Search"},
    "shortcut.close": {"ar": "إغلاق", "en": "Close"},
}

RISK_LABELS = {
    "High": {"ar": "عالية", "en": "High"},
    "Medium": {"ar": "متوسطة", "en": "Medium"},
    "Low": {"ar": "منخفضة", "en": "Low"},
}


def risk_label(risk: str) -> str:
    return RISK_LABELS.get(risk, RISK_LABELS["Medium"])[_LANG]
