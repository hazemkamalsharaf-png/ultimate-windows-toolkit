# Ultimate — مكتبة سكربتات ويندوز

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-6.6%2B-41CD52?logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Tests](https://img.shields.io/badge/tests-44%20passing-brightgreen)
![License](https://img.shields.io/badge/license-GPL--3.0-blue)

المستودع: <https://github.com/hazemkamalsharaf-png/ultimate-windows-toolkit>

واجهة سطح مكتب عربية/إنجليزية فوق مكتبة **Ultimate PowerShell Scripts** (104 سكربت في 8 أقسام)
لتهيئة ويندوز وتحسين الأداء. الواجهة مبنية بـ PyQt6 بهوية بصرية داكنة وفاتحة، بحث فوري،
فلاتر خطورة، مفضلة، وعارض كود بتلوين PowerShell وأرقام أسطر — بدون أي تعديل على السكربتات الأصلية.

![الواجهة الرئيسية](screenshots/01-overview-dark-ar.png)

## المحتويات

| الملف | الوظيفة |
|---|---|
| `1 Check` | فحص العتاد والإعدادات الأساسية |
| `2 Refresh` | إعادة ضبط/تثبيت النظام |
| `3 Setup` | إعدادات أولية وتفعيل |
| `4 Installers` | تثبيت البرامج الأساسية |
| `5 Graphics` | سواقات وإعدادات كرت الشاشة |
| `6 Windows` | تخصيص النظام وإزالة التطبيقات المزعجة |
| `7 Hardware` | الماوس والكنترولر والشاشة والشبكة |
| `8 Advanced` | تعديلات عميقة وحساسة |

## لقطات

| عرض التفاصيل | الكود |
|---|---|
| ![تفاصيل](screenshots/02-detail-dark-ar.png) | ![كود](screenshots/03-code-dark-ar.png) |

| الوضع الفاتح | حالة فارغة |
|---|---|
| ![فاتح](screenshots/06-detail-light-ar.png) | ![فارغ](screenshots/07-favorites-empty.png) |

## المميزات

**التنقل والبحث**
- شريط جانبي بالأقسام وعدد سكربتات كل قسم، مع "كل السكربتات" و"المفضلة".
- بحث فوري (⌨ `Ctrl+F`) في العنوان والوصف العربي/الإنجليزي والوسوم والقسم، مع تطبيع النص العربي
  (يتجاهل الهمزات والتشكيل) وبحث بعدة كلمات.
- فلاتر خطورة متعددة الاختيار + فلتر المفضلة + أربعة أوامر ترتيب (الافتراضي/الاسم/الخطورة/الأحدث).
- شبكة بطاقات تتكيف مع عرض النافذة تلقائياً (2 إلى 6 أعمدة)، وحفظ آخر قسم وفلتر وترتيب.

**قراءة السكربت**
- لوحة تفاصيل جانبية: الوصف العربي، شارة الخطورة، الوسوم، بيانات الملف، وأهم ما يطبعه السكربت
  (مستخرج فعلياً من أوامر `Write-Host`).
- عارض كود PowerShell بتلوين كامل (تعليقات، نصوص، متغيرات، كلمات مفتاحية، أوامر، بارامترات)،
  وأرقام أسطر، وتكبير/تصغير بـ `Ctrl+عجلة الماوس`.
- تنبيه أمان تلقائي عند فتح سكربت عالي الخطورة.

**الإجراءات**
- **تشغيل** في نافذة PowerShell (تأكيد إجباري، ومربع موافقة إضافي للسكربتات عالية الخطورة).
- **نقطة استعادة** قبل أي سكربت عالي الخطورة (مفعّلة افتراضياً)، ولو فشل إنشاؤها يسألك قبل المتابعة.
- **تنبيه** قبل تشغيل أي سكربت ينزّل ملفات من الإنترنت.
- **نسخ الكود** إلى الحافظة، **حفظ نسخة** في أي مكان (الافتراضي `output/`)، و**إظهار الملف** في المستكشف.
- إشعارات (Toast) غير معطِّلة بدل صناديق الرسائل المزعجة.

**الواجهة**
- ثيم داكن وفاتح بتصميم موحّد (ألوان، حواف، أيقونات SVG مرسومة داخلياً — بلا إيموجي).
- عربية كاملة باتجاه RTL، وإنجليزية LTR، وتبديل لحظي بدون إعادة تشغيل.
- حفظ حجم النافذة والمكان والفلاتر بين الجلسات، وشريط عنوان داكن على ويندوز 10/11.
- اختصارات: `Ctrl+F` بحث، `Esc` إغلاق، `Ctrl+B` إخفاء الشريط الجانبي، `Ctrl+1…8` الأقسام،
  `Ctrl+Shift+F` المفضلة.

## التشغيل

المتطلبات: **Python 3.10+** على ويندوز.

```bat
pip install -r requirements.txt
python main.py
```

أو انقر نقراً مزدوجاً على `run.bat` (يشغّل التطبيق بدون نافذة كونسول إن توفّر `pythonw`).

خيارات إضافية:

```bat
python main.py --lang en --theme light
python main.py --data-dir "D:\Scripts" --debug
python main.py --reset-settings
```

| الخيار | المعنى |
|---|---|
| `--data-dir` | مجلد السكربتات بدلاً من `data/` الافتراضي |
| `--lang ar\|en` | لغة الواجهة |
| `--theme dark\|light` | المظهر |
| `--reset-settings` | مسح إعدادات النافذة والفلاتر |
| `--debug` | سجل مفصّل |

## بنية المشروع

```text
Ultimate-GUI/
├── main.py                  ← نقطة الدخول (تسجيل، معالج أخطاء، إعدادات)
├── metadata.json            ← فهرس v2: عنوان إنجليزي + وصف عربي/إنجليزي + وسوم + خطورة
├── requirements.txt
├── run.bat / build.bat / test.bat
├── data/                    ← السكربتات الأصلية (بدون تعديل)
├── assets/                  ← أيقونة التطبيق (PNG + ICO)
├── screenshots/             ← لقطات مولّدة بواسطة tools/capture_screens.py
├── src/
│   ├── main_window.py       ← تجميع الواجهة وربط الأحداث
│   ├── data.py              ← اكتشاف السكربتات، الفهرس، البحث والفلترة والترتيب
│   ├── theme.py             ← ألوان التصميم + توليد QSS للثيمين
│   ├── i18n.py              ← نصوص الواجهة عربي/إنجليزي وأسماء الأقسام
│   ├── icons.py             ← أيقونات SVG ملوّنة حسب الثيم
│   ├── highlighter.py       ← تلوين PowerShell (نصوص/تعليقات/متغيرات/أوامر)
│   ├── dialogs.py           ← تأكيد التشغيل ومعالج الأخطاء
│   ├── settings.py          ← حفظ التفضيلات (QSettings)
│   ├── actions.py           ← تشغيل السكربتات، نسخ الملفات، فتح المستكشف
│   └── widgets/             ← الهيدر، الشريط الجانبي، البطاقات، الشبكة، لوحة التفاصيل، الإشعارات
└── tools/
    ├── capture_screens.py   ← توليد لقطات الشاشة
    └── validate_metadata.py ← التحقق من اكتمال الفهرس
```

## إضافة سكربت جديد

1. ضع الملف داخل مجلد القسم بالأسماء نفسها (مثل `data\6 Windows\37 My Tweak.ps1`) — بدون بادئة رقم
   سيعمل أيضاً لكن الترتيب سيكون في النهاية.
2. أضف مدخلاً في `metadata.json` بمفتاح `"<اسم المجلد>/<اسم الملف>.ps1"`:

```json
{
  "6 Windows/37 My Tweak.ps1": {
    "title_en": "My Tweak",
    "description_ar": "عطّل ميزة كذا عبر مفاتيح التسجيل ثم أعد تشغيل Explorer.",
    "description_en": "Disables feature X through registry keys, then restarts Explorer.",
    "tags": ["registry", "debloat"],
    "risk": "Medium",
    "restart": false
  }
}
```

3. تحقّق من سلامة الفهرس:

```bat
python tools\validate_metadata.py
```

مستويات الخطورة: `Low` / `Medium` / `High`. السكربتات عالية الخطورة تُظهر تحذيراً قبل التشغيل.

## بناء ملف تنفيذي

```bat
build.bat
```

أو يدوياً:

```bat
pip install pyinstaller
python -m PyInstaller --noconfirm --clean --windowed --onefile --name "UltimateScripts" ^
  --icon "assets\icon.ico" --add-data "data;data" --add-data "assets;assets" --add-data "metadata.json;." main.py
```

الناتج: `dist\UltimateScripts.exe`. يُستخرج `data/` و`metadata.json` من الحزمة، بينما تُكتب
النسخ المحفوظة والسجلات في `%LOCALAPPDATA%\UltimateScripts`، لأن `Program Files` لا يسمح بالكتابة.

## الاختبارات

```bat
python -m unittest discover -s tests -v
```

أو `test.bat`. تغطي الاختبارات (44 اختباراً): اكتشاف 104 سكربت، البحث العربي والإنجليزي،
الفلاتر والترتيب، فتح لوحة التفاصيل لكل سكربت، تلوين الكود، الثيم واللغة، حفظ الإعدادات،
تخطيط الشبكة والهيدر، وخلوّ ملف الأنماط من أخطاء QSS.

تعمل هذه الاختبارات تلقائياً أيضاً عبر **GitHub Actions** على `windows-latest` عند كل push
أو pull request (`.github/workflows/tests.yml`).

توليد اللقطات من جديد:

```bat
python tools\capture_screens.py
```

## استكشاف الأخطاء

| المشكلة | الحل |
|---|---|
| «لم يتم العثور على مجلد السكربتات» | تأكد من وجود `data/` بجانب `main.py` أو استخدم `--data-dir` |
| التطبيق لا يفتح | راجع `logs\app.log` (وفي نسخة الـ exe: `%LOCALAPPDATA%\UltimateScripts\logs`) — يسجّل كل خطأ وكل تحذير من Qt |
| سكربت لا يعمل | السكربتات تطلب صلاحيات المسؤول بنفسها؛ وافق على نافذة UAC |
| الحروف العربية غير متصلة | تأكد من تثبيت خط Segoe UI (موجود افتراضياً في ويندوز 10/11) |
| نسيت الإعدادات القديمة | شغّل `python main.py --reset-settings` |

## ملاحظات أمان

- كل السكربتات تُنفَّذ بصلاحيات مسؤول ويمكنها تغيير إعدادات أمان حساسة.
- راجع الكود من تبويب **الكود** قبل تشغيل أي سكربت عالي الخطورة، واعمل نقطة استعادة أولاً
  (السكربت `6 Windows/36 Restore Point` يقوم بذلك).
- التطبيق لا يعدّل السكربتات الأصلية؛ "حفظ نسخة" ينسخ الملف فقط.

## الإسناد والترخيص

- **كود الواجهة (هذا المستودع):** © 2026 Hazem Kamal — رخصة
  [GNU GPL v3](LICENSE). الاختيار GPLv3 لأن PyQt6 نفسها مرخّصة GPLv3 (أو ترخيص تجاري من
  Riverbank).
- **مكتبة السكربتات Ultimate:** © [FR33THY](https://www.youtube.com/fr33thy) — رخصة **MIT**،
  المصدر <https://github.com/FR33THYFR33THY/Ultimate>. النصوص الأصلية للترخيص محفوظة داخل
  `data/LICENSE` و`data/README.md`، والسكربتات منقولة بدون تعديل.
- **PyQt6:** © Riverbank Computing — GPLv3 / ترخيص تجاري.
- تفاصيل بقية المكوّنات في [NOTICE.md](NOTICE.md).

إن كان لديك ترخيص تجاري لـ PyQt6 وترغب في إعادة ترخيص كود الواجهة تحت MIT، فهذا ممكن بتغيير
ملف `LICENSE` والإشارة في `NOTICE.md`.

