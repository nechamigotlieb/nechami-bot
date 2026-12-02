# ===================================================================
#  agent.py  -  "איך הבוט חושב?"
#  כאן נמצאים: הכלים (פונקציות Python), והקריאה למודל עם הכלים.
#
#  שלב 2 - התכנון: כל כלי במשפט אחד
#  -----------------------------------
#  1. get_package   (מידע)  : מקבל שם חבילה   -> מחזיר מחיר, מה כלול ותוך כמה זמן מקבלים.
#  2. calc_price    (חישוב) : מקבל חבילה, שעות ותמונות נוספות -> מחזיר מחיר סופי מפורט.
#  3. get_today     (חישוב) : לא מקבל כלום    -> מחזיר את התאריך של היום.
#  4. days_until    (חישוב) : מקבל תאריך      -> מחזיר כמה ימים נשארו עד אליו.
#  5. add_booking   (משנה)  : מקבל שם, תאריך וחבילה -> שומר הזמנה בקובץ bookings.json.
#  6. list_bookings (מידע)  : לא מקבל כלום    -> מחזיר את כל ההזמנות מהקובץ.
#
#  הרצה בטרמינל:  python agent.py
# ===================================================================

import json                                  # לקריאה ושמירה של קובץ ההזמנות
from datetime import date, datetime          # לעבודה עם תאריכים
from pathlib import Path                     # לבניית נתיב לקובץ

from google import genai                     # הספרייה של גוגל
from google.genai import types               # בשביל GenerateContentConfig
from dotenv import load_dotenv               # קוראת את המפתח מ-.env

from my_bot import MODEL, FALLBACK_MODELS, SYSTEM, PACKAGES, ALIASES   # הכול מגיע מקובץ "מי הבוט"

load_dotenv()                                # המפתח רק ב-.env, לא בקוד!

# קובץ ההזמנות יישמר באותה תיקייה של הקוד
BOOKINGS_FILE = Path(__file__).parent / "bookings.json"

# כאן נרשמים הכלים שהופעלו בתשובה האחרונה (בשביל 🔧 במסך)
TOOLS_USED = []


# ===== עזר: רישום הפעלת כלי =====
def _log(tool_name, **args):
    """מדפיסה שורת [tool] בטרמינל ושומרת את הכלי ברשימה."""
    args_text = ", ".join(f"{k}={v!r}" for k, v in args.items())
    line = f"{tool_name}({args_text})"
    print(f"[tool] {line}")
    TOOLS_USED.append(line)


# ===== עזר: מציאת חבילה לפי שם (סלחני לניסוחים) =====
def _find_package(name):
    name = (name or "").strip()
    if name in PACKAGES:                     # השם המדויק
        return name
    if name in ALIASES:                      # שם נרדף
        return ALIASES[name]
    for official in PACKAGES:                # חלק מהשם, למשל "חבילת סטודיו"
        if official in name or name in official:
            return official
    for alias, official in ALIASES.items():
        if alias in name:
            return official
    return None


# ===== עזר: הפיכת טקסט לתאריך =====
def _parse_date(text):
    """מקבלת 2026-01-15 או 15/01/2026 או 15.01.2026 ומחזירה date (או None)."""
    text = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


# ===================================================================
#  הכלים - ה-docstring הוא מה שהמודל קורא כדי להחליט מתי להשתמש בכלי!
# ===================================================================

# ----- כלי 1: מידע -----
def get_package(name: str) -> dict:
    """מחזיר מידע על חבילת צילום: תיאור, מחיר בסיס, כמה שעות ותמונות כלולות,
    מחיר לשעה נוספת ולתמונה נוספת, ותוך כמה ימים מקבלים את החומר.
    להשתמש בכל שאלה על חבילה או על מחיר. החבילות: צילום חוץ, סטודיו, הסרטה.
    אם שואלים על כל החבילות - לשלוח name="הכול"."""
    _log("get_package", name=name)
    if (name or "").strip() in ("הכול", "הכל", "כל החבילות", "all"):
        return {"packages": PACKAGES}
    key = _find_package(name)
    if key is None:
        return {"error": f"אין חבילה בשם '{name}'. החבילות הקיימות: {', '.join(PACKAGES)}"}
    return {"name": key, **PACKAGES[key]}


# ----- כלי 2: חישוב -----
def calc_price(package: str, hours: int, extra_photos: int) -> dict:
    """מחשב מחיר סופי לצילום. package = שם החבילה, hours = כמה שעות צילום בסך הכול,
    extra_photos = כמה תמונות ערוכות נוספות מעבר לכלול (0 אם אין).
    להשתמש תמיד כשצריך לחשב מחיר - לא לחשב לבד."""
    _log("calc_price", package=package, hours=hours, extra_photos=extra_photos)
    key = _find_package(package)
    if key is None:
        return {"error": f"אין חבילה בשם '{package}'. החבילות הקיימות: {', '.join(PACKAGES)}"}
    try:
        hours = int(hours)
        extra_photos = int(extra_photos)
    except (TypeError, ValueError):
        return {"error": "מספר השעות והתמונות צריך להיות מספר שלם"}
    if hours <= 0 or extra_photos < 0:
        return {"error": "מספר השעות חייב להיות לפחות 1, ומספר התמונות לא יכול להיות שלילי"}

    p = PACKAGES[key]
    if extra_photos > 0 and p["extra_photo_price"] == 0:
        return {"error": f"בחבילת {key} אין אפשרות להוסיף תמונות"}

    extra_hours = max(0, hours - p["hours_included"])          # שעות מעבר לכלול
    hours_cost = extra_hours * p["extra_hour_price"]
    photos_cost = extra_photos * p["extra_photo_price"]
    total = p["base_price"] + hours_cost + photos_cost

    return {
        "package": key,
        "base_price": p["base_price"],
        "extra_hours": extra_hours,
        "extra_hours_cost": hours_cost,
        "extra_photos": extra_photos,
        "extra_photos_cost": photos_cost,
        "total": total,
        "currency": "₪",
    }


# ----- כלי 3: חישוב -----
def get_today() -> dict:
    """מחזיר את התאריך של היום ואת היום בשבוע. להשתמש כששואלים מה התאריך,
    או כשצריך לדעת את השנה הנוכחית."""
    _log("get_today")
    days = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
    today = date.today()
    return {"date": today.isoformat(), "weekday": days[today.weekday()]}


# ----- כלי 4: חישוב -----
def days_until(target_date: str) -> dict:
    """מחשב כמה ימים נשארו מהיום עד תאריך מסוים.
    target_date בפורמט YYYY-MM-DD (למשל 2027-01-15). להשתמש בכל שאלה של "כמה זמן נשאר"."""
    _log("days_until", target_date=target_date)
    target = _parse_date(target_date)
    if target is None:
        return {"error": f"לא הצלחתי להבין את התאריך '{target_date}'. צריך פורמט כמו 2027-01-15"}
    delta = (target - date.today()).days
    if delta < 0:
        return {"date": target.isoformat(), "days": delta, "note": "התאריך הזה כבר עבר"}
    return {"date": target.isoformat(), "days": delta}


# ----- בונוס - כלי 5: כלי שמשנה משהו -----
def add_booking(customer: str, booking_date: str, package: str) -> dict:
    """שומר הזמנה חדשה (שריון תאריך) בקובץ. customer = שם הלקוח/ה,
    booking_date בפורמט YYYY-MM-DD, package = שם החבילה.
    להשתמש רק אחרי שיש את כל שלושת הפרטים. אם התאריך תפוס - מחזיר שגיאה."""
    _log("add_booking", customer=customer, booking_date=booking_date, package=package)
    key = _find_package(package)
    if key is None:
        return {"error": f"אין חבילה בשם '{package}'"}
    d = _parse_date(booking_date)
    if d is None:
        return {"error": f"התאריך '{booking_date}' לא ברור. צריך פורמט כמו 2027-01-15"}
    if d < date.today():
        return {"error": "אי אפשר לשריין תאריך שכבר עבר"}
    if not (customer or "").strip():
        return {"error": "חסר שם של הלקוח/ה"}

    bookings = _load_bookings()
    if any(b["date"] == d.isoformat() for b in bookings):
        return {"error": f"התאריך {d.isoformat()} כבר תפוס"}

    new = {"customer": customer.strip(), "date": d.isoformat(), "package": key}
    bookings.append(new)
    bookings.sort(key=lambda b: b["date"])
    BOOKINGS_FILE.write_text(json.dumps(bookings, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"saved": new}


# ----- בונוס - כלי 6: קורא את מה שכלי 5 שמר -----
def list_bookings() -> dict:
    """מחזיר את כל ההזמנות השמורות (שם, תאריך, חבילה), ממוינות לפי תאריך.
    להשתמש כששואלים אילו תאריכים תפוסים או מה ההזמנות הקיימות."""
    _log("list_bookings")
    bookings = _load_bookings()
    if not bookings:
        return {"bookings": [], "note": "אין עדיין הזמנות"}
    return {"bookings": bookings}


def _load_bookings():
    """קוראת את קובץ ההזמנות. אם אין קובץ או שהוא פגום - מחזירה רשימה ריקה."""
    if not BOOKINGS_FILE.exists():
        return []
    try:
        return json.loads(BOOKINGS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


# כל הכלים ברשימה אחת - זו הרשימה שהמודל מקבל
TOOLS = [get_package, calc_price, get_today, days_until, add_booking, list_bookings]


# ===================================================================
#  הקריאה למודל - עמידה בפני עומס (503) ותקלות זמניות
#
#  איך זה עובד:
#  1. שולחים את השאלה למודל הראשי.
#  2. אם גוגל עמוסים (503/500) או שיש יותר מדי בקשות (429) -
#     מחכים קצת ומנסים שוב (1 שנייה, 2, 4...). זה נקרא "retry עם backoff".
#  3. אם אחרי כמה ניסיונות זה עדיין לא עובד - עוברים למודל גיבוי,
#     ומעבירים אליו את כל ההיסטוריה, כך שהשיחה ממשיכה בלי לשכוח כלום.
#  4. רק אם כל המודלים נכשלו - מציגים הודעה ידידותית (ולא קוד שגיאה מפחיד).
# ===================================================================
import time                                  # בשביל לחכות בין ניסיונות

RETRY_CODES = {429, 500, 502, 503, 504}      # תקלות זמניות - שווה לנסות שוב
SKIP_CODES = {404}                           # המודל לא קיים / לא זמין - עוברים לבא
MAX_TRIES = 3                                # כמה ניסיונות לכל מודל
FIRST_WAIT = 1                               # כמה שניות לחכות בפעם הראשונה

_client = None                               # החיבור לגוגל - נשמר כאן כדי שלא "ייסגר"


def _get_client():
    """יוצרת את החיבור לגוגל פעם אחת בלבד, ומחזירה אותו."""
    global _client
    if _client is None:
        _client = genai.Client()             # קורא את GEMINI_API_KEY מ-.env
    return _client


def _new_chat(model, history=None):
    """פותחת שיחה עם מודל מסוים. history = ההודעות הקודמות (כדי לא לשכוח)."""
    return _get_client().chats.create(
        model=model,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            tools=TOOLS,                     # המודל יכול לבקש להפעיל את הכלים האלה
        ),
        history=history or [],
    )


def _error_code(e):
    """מוציאה את קוד השגיאה (503, 429...) מתוך השגיאה של גוגל, אם יש."""
    code = getattr(e, "code", None)
    return code if isinstance(code, int) else None


class BotChat:
    """עוטפת את השיחה עם המודל, וזוכרת באיזה מודל משתמשים כרגע."""

    def __init__(self):
        self.models = [MODEL] + [m for m in FALLBACK_MODELS if m != MODEL]
        self.index = 0                       # מספר המודל הנוכחי ברשימה
        self.chat = _new_chat(self.models[0])

    @property
    def model(self):
        return self.models[self.index]

    def _switch_model(self):
        """עוברת למודל הבא ברשימה, ומעבירה אליו את ההיסטוריה. מחזירה False אם אין עוד."""
        if self.index + 1 >= len(self.models):
            return False
        history = self.chat.get_history()    # כל מה שנאמר עד עכשיו
        self.index += 1
        print(f"[model] עוברת למודל גיבוי: {self.model}")
        self.chat = _new_chat(self.model, history)
        return True

    def send(self, text):
        """שולחת הודעה עם ניסיונות חוזרים ומעבר למודל גיבוי. מחזירה טקסט."""
        while True:
            wait = FIRST_WAIT
            for attempt in range(1, MAX_TRIES + 1):
                try:
                    reply = self.chat.send_message(text)
                    return reply.text or "לא התקבלה תשובה, אפשר לנסות לנסח את השאלה אחרת."
                except Exception as e:
                    code = _error_code(e)
                    if code in SKIP_CODES:           # המודל לא זמין - ישר לבא
                        print(f"[model] {self.model} לא זמין ({code})")
                        break
                    if code not in RETRY_CODES:      # שגיאה אחרת - אין טעם לנסות שוב
                        return _friendly_error(e)
                    print(f"[retry] {self.model} החזיר {code}, ניסיון {attempt}/{MAX_TRIES}, מחכה {wait} שנ'")
                    if attempt < MAX_TRIES:
                        time.sleep(wait)
                        wait *= 2                    # כל פעם מחכים כפול
            if not self._switch_model():             # נגמרו המודלים
                return ("😓 השרתים של גוגל עמוסים כרגע ולא הצלחתי לקבל תשובה. "
                        "כדאי לחכות דקה ולנסות שוב.")


def _friendly_error(e):
    """הופכת שגיאה טכנית להודעה מובנת."""
    code = _error_code(e)
    msg = str(e)
    print(f"[error] {msg}")                          # הפרטים המלאים - רק בטרמינל
    if code in (400, 401, 403) and ("API key" in msg or "API_KEY" in msg or "PERMISSION" in msg):
        return "🔑 יש בעיה במפתח ה-API. כדאי לבדוק את הקובץ .env."
    if "client has been closed" in msg:
        return "🔌 החיבור נסגר. לחצי על 'שיחה חדשה' ונסי שוב."
    if "getaddrinfo" in msg or "ConnectError" in msg or "timed out" in msg.lower():
        return "🌐 אין חיבור לאינטרנט, או שהחיבור איטי. נסי שוב בעוד רגע."
    return "⚠️ משהו השתבש. נסי שוב, ואם זה חוזר - הפרטים מופיעים בטרמינל."


def create_chat():
    """יוצרת שיחה חדשה עם המודל, עם ה-SYSTEM והכלים."""
    return BotChat()


def ask(chat, text):
    """שולחת הודעה ומחזירה את התשובה (טקסט).
    הספרייה מפעילה את הכלים לבד כשהמודל מבקש, ומחזירה לו את התוצאה."""
    TOOLS_USED.clear()                       # מתחילים רשימה חדשה לכל שאלה
    try:
        return chat.send(text)
    except Exception as e:                   # רשת ביטחון אחרונה - הבוט לא קורס
        return _friendly_error(e)


# ===================================================================
#  הרצה בטרמינל (בלי Streamlit)
# ===================================================================
if __name__ == "__main__":
    try:                                     # תצוגת עברית תקינה בטרמינל, אם הספרייה מותקנת
        from bidi.algorithm import get_display
    except ImportError:
        def get_display(s):
            return s

    from my_bot import BOT_NAME, WELCOME

    chat = create_chat()
    print(get_display(BOT_NAME))
    print(get_display(WELCOME))
    print(get_display("כתבי 'יציאה' כדי לסיים"))
    while True:
        question = input(get_display("את: ")).strip()
        if question == "יציאה":
            break
        if not question:
            continue
        answer = ask(chat, question)
        print("🤖", get_display(answer))
        print()
