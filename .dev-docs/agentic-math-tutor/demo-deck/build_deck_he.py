"""Hebrew teachers' deck (RTL). Run with the scratch venv (python-pptx, Pillow)."""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
SHOTS = HERE / "shots_he"
NAVY = RGBColor(0x1F, 0x2D, 0x4D)
BLUE = RGBColor(0x1E, 0x4F, 0xA3)
GREY = RGBColor(0x5F, 0x67, 0x73)
LIGHT = RGBColor(0xEE, 0xF2, 0xF8)
WARM = RGBColor(0xFD, 0xF0, 0xE1)
AMBER = RGBColor(0xB4, 0x5F, 0x06)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"
LRM = "‎"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, paras, size=17, color=NAVY, bold=False, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.TOP, gap=8):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras if isinstance(paras, list) else [paras]):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        pPr = para._p.get_or_add_pPr()
        pPr.set("rtl", "1")
        bullet = p.startswith("- ")
        s = p[2:] if bullet else p
        run = para.add_run()
        run.text = ("•  " if bullet else "") + s
        f = run.font
        f.name, f.size, f.bold, f.color.rgb = FONT, Pt(size), bold, color
        run._r.get_or_add_rPr().set("lang", "he-IL")
        para.space_after = Pt(gap)
    return tb


def header(slide, title, kicker=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    bar.fill.solid(); bar.fill.fore_color.rgb = BLUE; bar.line.fill.background()
    if kicker:
        text(slide, 0.5, 0.28, 12.3, 0.35, kicker, size=13, color=BLUE, bold=True)
    text(slide, 0.5, 0.55 if kicker else 0.35, 12.3, 0.7, title, size=30, bold=True)


def image(slide, name, x, y, w, h, caption=None):
    path = SHOTS / f"{name}.png"
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx, dy = x + (w - dw) / 2, y + (h - dh) / 2
    pic = slide.shapes.add_picture(str(path), Inches(dx), Inches(dy), Inches(dw), Inches(dh))
    pic.line.color.rgb = RGBColor(0xC9, 0xD1, 0xDC)
    pic.line.width = Pt(0.75)
    if caption:
        text(slide, x, dy + dh + 0.05, w, 0.4, caption, size=12, color=GREY, align=PP_ALIGN.CENTER)


def text_image(title, bullets, img, caption=None, kicker=None):
    s = prs.slides.add_slide(BLANK)
    header(s, title, kicker)
    text(s, 8.55, 1.5, 4.3, 5.6, bullets, size=18)  # text on the right (RTL)
    image(s, img, 0.5, 1.4, 7.8, 5.4, caption)
    return s


def two_images(title, bullets, right, left, kicker=None):
    """right = first in reading order (RTL)."""
    s = prs.slides.add_slide(BLANK)
    header(s, title, kicker)
    text(s, 0.5, 1.35, 12.3, 1.4, bullets, size=17)
    image(s, right[0], 6.78, 2.8, 6.05, 3.9, right[1])
    image(s, left[0], 0.5, 2.8, 6.05, 3.9, left[1])
    return s


def columns(title, cols, kicker=None, size=18, box_h=5.4):
    s = prs.slides.add_slide(BLANK)
    header(s, title, kicker)
    n = len(cols)
    w = (12.3 - 0.4 * (n - 1)) / n
    for i, (head, body) in enumerate(cols):
        x = 12.8 - (i + 1) * w - i * 0.4  # first column on the right
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.45), Inches(w), Inches(box_h))
        box.adjustments[0] = 0.04
        box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.fill.background()
        text(s, x + 0.3, 1.65, w - 0.6, 0.5, head, size=21, bold=True, color=BLUE)
        text(s, x + 0.3, 2.3, w - 0.6, 4.5, body, size=size)
    return s


# 1. Title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.13), 0, Inches(5.2), prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, 8.5, 1.9, 4.4, 1.2, "מורה וירטואלי למתמטיקה", size=36, bold=True, color=WHITE)
text(s, 8.5, 3.25, 4.4, 1.6, "הדגמה לצוות המתמטיקה: מה כבר יש, איך זה יכול לעזור לתלמידים, וכמה זה פשוט", size=19, color=WHITE)
text(s, 8.5, 5.7, 4.4, 1.2, ["כיתות ז'-ט', לפי תכנית הלימודים של משרד החינוך", "דצמבר 2026 · גרסת הדגמה, תלמידים מדומים"], size=13, color=RGBColor(0xC9, 0xD6, 0xEE))
image(s, "12_p01_correct_check", 0.45, 1.0, 7.3, 5.5, "תלמידה בכיתה ז' אחרי תשובה נכונה, ומיד שאלת תרגול נוספת")

# 2. The idea
columns("הרעיון בקצרה", [
    ("מה זה", ["- מורה וירטואלי בצ'אט שמלווה תלמיד בפתרון תרגיל, צעד אחר צעד", "- בעברית, מימין לשמאל, עם כתיב מתמטי תקין", "- לפי תכנית הלימודים של כיתה ח', וגם ז' ו-ט'"]),
    ("מה הוא לא עושה", ["- לא נותן את התשובה מיד", "- לא אומר לתלמיד שהוא חלש או מתקשה", "- לא מבקש שם או פרטים אישיים"]),
    ("למי זה מתאים", ["- תלמיד שנתקע בשיעורי הבית", "- תרגול נוסף לפני מבחן", "- תלמיד שלומד טוב יותר מדוגמאות פתורות"]),
], kicker="סקירה", size=19, box_h=4.6)

# 3. Simple
text_image("פשוט להפעלה: שלושה צעדים", [
    "1. בוחרים תלמיד לדוגמה, או כיתה, רמה ונושא לתרגול",
    "2. כותבים תשובה בתיבת הטקסט",
    "3. מקבלים הכוונה: שאלה מכוונת, צעד הבא או דוגמה פתורה",
    "בלי הרשמה ובלי סיסמה, בדפדפן",
    "מעבר בין עברית לאנגלית בלחיצה",
], "01_picker_he", "מסך הפתיחה: בחירת תלמיד לדוגמה", kicker="איך זה עובד")

# 4. Ladder
s = prs.slides.add_slide(BLANK)
header(s, "סולם העזרה: כמה עזרה, ומתי", "הפדגוגיה")
steps = [("1", "שאלות מכוונות", "שאלות שמכוונות לרעיון, בלי לתת תשובה"),
         ("2", "הדרכה צעד אחר צעד", "צעד אחד בכל פעם, עדיין בלי התשובה הסופית"),
         ("3", "שאלה קלה יותר", "שאלת ביניים על אותו עיקרון, ואז חוזרים לתרגיל"),
         ("4", "פתרון מלא", "פתרון מנומק, ואחריו שאלת תרגול")]
for i, (n, head, body) in enumerate(steps):
    x = 12.83 - (i + 1) * 2.8 - i * 0.35
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.6), Inches(2.8), Inches(2.1))
    b.adjustments[0] = 0.08
    b.fill.solid(); b.fill.fore_color.rgb = LIGHT if i < 3 else WARM; b.line.fill.background()
    text(s, x + 0.2, 1.7, 2.4, 0.4, f"שלב {n}", size=13, bold=True, color=BLUE if i < 3 else AMBER)
    text(s, x + 0.2, 2.05, 2.4, 0.5, head, size=19, bold=True)
    text(s, x + 0.2, 2.65, 2.4, 1.0, body, size=14, color=GREY)
    if i < 3:
        a = s.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(x - 0.33), Inches(2.5), Inches(0.3), Inches(0.3))
        a.fill.solid(); a.fill.fore_color.rgb = BLUE; a.line.fill.background()
text(s, 6.9, 4.05, 5.93, 0.4, "מתי עולים שלב", size=18, bold=True, color=BLUE)
text(s, 6.9, 4.5, 5.93, 2.8, ["- טעויות חוזרות באותו צעד", "- הפסקה ארוכה ללא פעולה", "- תגובות קצרות או שליליות (\"לא יודע\")", "- בקשת עזרה"], size=16, gap=5)
text(s, 0.5, 4.05, 6.0, 0.4, "מתי יורדים ובודקים", size=18, bold=True, color=BLUE)
text(s, 0.5, 4.5, 6.0, 2.8, ["- צעד נכון מחזיר לפחות עזרה", "- אחרי כל הצלחה ואחרי כל פתרון מלא: שאלת תרגול", "- התלמיד לא רואה מספרי שלבים ולא שומע שהוא \"מתקשה\""], size=16, gap=5)

# 5. Example 1
two_images("דוגמה 1 (כיתה ז'): משוואה וטעות נפוצה", [
    "- מאיה פותרת x + 5 = 12 ועונה 17: העבירה את ה-5 לאגף השני בלי להחליף סימן",
    "- במקום \"טעות\", המורה מבקש לבדוק בהצבה: האם יוצא 12? אחרי התיקון מגיעה שאלת תרגול דומה",
], ("11_p01_wrong", "תשובה שגויה: בדיקה בהצבה"), ("12_p01_correct_check", "תשובה נכונה, ושאלה נוספת בנושא"), kicker="דוגמאות מהכיתה")

# 6-7. Example 2
two_images("דוגמה 2 (כיתה ח'): אי-שוויון עם מקדם שלילי (1 מתוך 2)", [
    f"- עומר פותר {LRM}-2x > 6 ושוכח להפוך את כיוון סימן אי-השוויון",
    "- שלב 1: בודקים ערך מספרי, וציר המספרים נפתח. ממשיך לטעות? שלב 2: צעד אחד בכל פעם",
], ("21_p05_t1", "שלב 1: שאלה מכוונת וציר המספרים"), ("23_p05_t3", "שלב 2: מהו המקדם? מה קורה לסימן?"), kicker="דוגמאות מהכיתה")
two_images("דוגמה 2 (כיתה ח'): אי-שוויון עם מקדם שלילי (2 מתוך 2)", [
    f"- שלב 3: שאלה קלה יותר על אותו רעיון: מה נכון, {LRM}-1 < -3 או {LRM}-1 > -3? ואז חוזרים לתרגיל",
    "- שלב 4: פתרון מלא עם סימון הקרן על ציר המספרים, ואחריו שאלת תרגול שהוא פותר נכון",
], ("26_p05_t6", "שלב 3: שאלת ביניים קלה יותר"), ("28_p05_t8", "שלב 4: פתרון מלא ושאלת תרגול"), kicker="דוגמאות מהכיתה")

# 8. Worked examples
two_images("דוגמה 3: למידה מדוגמה פתורה", [
    "- נועה כותבת שהיא לומדת הכי טוב כשהיא רואה קודם דוגמה פתורה",
    "- המורה עובר למצב דוגמאות פתורות: דוגמה מלאה, ואז תרגיל דומה לפתרון עצמאי. כשמצליחה, חוזרים להנחיה רגילה",
], ("41_p07_worked", "דוגמה פתורה לפתיחת סוגריים"), ("42_p07_followup", "תרגיל דומה, ועוד דוגמה"), kicker="דוגמאות מהכיתה")

# 9. Quiz
two_images("שאלה קצרה ומשוב ניטרלי", [
    "- יונתן (כיתה ח', רמה בסיסית) מתרגל שורשים. המסיחים בנויים מטעויות נפוצות: 7 במקום 5, או ±5",
    "- תשובה שגויה מקבלת \"עדיין לא\": בלי ציון ובלי ביקורת, והעזרה ממשיכה",
], ("50_p08_worked", "דוגמה פתורה ואחריה שאלה קצרה"), ("51_p08_quiz", "משוב ניטרלי לתשובה שגויה"), kicker="דוגמאות מהכיתה")

# 10. Tools (2x2)
s = prs.slides.add_slide(BLANK)
header(s, "כלים אינטראקטיביים", "מתמטיקה בידיים")
text(s, 9.35, 1.5, 3.5, 5.6, [
    "- ציר המספרים: סימון פתרון של אי-שוויון, עיגול ריק או מלא, וכיוון",
    "- שרטוט גאומטרי: זיהוי ניצבים ויתר, התאמת קודקודים",
    "- בפיתוח: מערכת צירים לגרפים של פונקציה קווית, ומאזניים לפתרון מערכת משוואות",
    "- הכלי בודק את הפעולה, והמורה ממשיך את השיחה בהתאם",
], size=17)
cells = [("90_tool_numberline", "ציר המספרים"), ("91_tool_geometry", "שרטוט גאומטרי"), ("92_tool_grapher", "מערכת צירים (בפיתוח)"), ("93_tool_balancer", "מאזניים (בפיתוח)")]
for i, (img, cap) in enumerate(cells):
    col, row = i % 2, i // 2
    x = 4.75 - col * 4.35
    image(s, img, x, 1.4 + row * 2.95, 4.2, 2.5, cap)

# 11. Misconceptions
columns("טעויות נפוצות שהמערכת מזהה", [
    ("אלגברה ומספרים", [
        "- העברת איבר לאגף השני בלי להחליף סימן",
        "- אי היפוך כיוון אי-השוויון בכפל או בחילוק במספר שלילי",
        f"- חיסור מספר שלילי כחיסור רגיל: {LRM}5 - (-3) = 2",
        "- שורש של סכום כסכום השורשים",
    ]),
    ("גאומטריה ואחוזים", [
        "- חיבור אורכי הניצבים במקום ריבועיהם במשפט פיתגורס",
        "- הנחה ששתי צלעות וזווית שאינה כלואה ביניהן מבטיחות חפיפה",
        "- הנחה שהתייקרות והוזלה באותו אחוז מבטלות זו את זו",
        "- חישוב חזקה ככפל הבסיס במעריך",
    ]),
], kicker="הפדגוגיה", size=18, box_h=4.6)
text(prs.slides[-1], 0.5, 6.95, 12.3, 0.4, "בסך הכול 64 טעויות נפוצות ממופות לפי מיומנות; כל אחת מקושרת למיומנות ולתרגילים שבהם היא נפוצה", size=13, color=GREY)

# 12. Topics
s = prs.slides.add_slide(BLANK)
header(s, "נושאי כיתה ח' בהדגמה", "תכנית הלימודים")
topics = [("אחוזים", "התייקרות, הוזלה, מע\"מ ומציאת המחיר המקורי"), ("שורש ריבועי", "חישוב שורשים והבנת המשמעות"),
          ("פונקציה קווית", "קצב השתנות, טבלה וגרף"), ("משוואת ישר", "שיפוע ונקודה, מציאת משוואה"),
          ("אי-שוויון", "אי-שוויון ממעלה ראשונה ופתרונו על ציר המספרים"), ("מערכת משוואות", "שתי משוואות ממעלה ראשונה, שיטת ההצבה והשוואת מקדמים"),
          ("משפט פיתגורס", "מציאת צלע חסרה במשולש ישר זווית"), ("חפיפת משולשים", "משפטי החפיפה והתאמת קודקודים")]
for i, (head, body) in enumerate(topics):
    col, row = i % 4, i // 4
    x = 12.83 - (col + 1) * 2.9 - col * 0.233
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.6 + row * 2.45), Inches(2.9), Inches(2.15))
    b.adjustments[0] = 0.06
    b.fill.solid(); b.fill.fore_color.rgb = LIGHT; b.line.fill.background()
    text(s, x + 0.2, 1.75 + row * 2.45, 2.5, 0.5, head, size=20, bold=True, color=BLUE)
    text(s, x + 0.2, 2.35 + row * 2.45, 2.5, 1.3, body, size=15)
text(s, 0.5, 6.6, 12.3, 0.7, "לכל נושא: בנק תרגילים ברמות שונות, שאלות ביניים קלות יותר ושאלות תרגול. בנוסף: נושאים נבחרים מכיתות ז' ו-ט'", size=14, color=GREY)

# 13. Teacher view
two_images("מה המורה רואה", [
    "- פאנל שנפתח מכותרת השיחה: סיכום לכל מיומנות (נפתר לבד, נפתר בהנחיה, הוצג פתרון), ותפיסות מוטעות שזוהו",
    "- מסלול ההוראה: מתי התלמיד קיבל יותר או פחות עזרה, ולמה. בלי טקסט ההודעות של התלמיד",
], ("35_tv_top", "סיכום השיחה ותפיסות מוטעות"), ("36_tv_bottom", "מסלול ההוראה לפי סדר האירועים"), kicker="למורה")

# 14. Free practice
two_images("תרגול חופשי", [
    "- התלמיד בוחר כיתה ורמה, ואז כותב נושא או תרגיל, או בוחר מהרשימה",
    "- המערכת מציעה תרגילים מתאימים מהבנק. בגרסת ההדגמה: רק תרגילים מהבנק, לא כל תרגיל שנכתב",
], ("70_free_open", "שלושה תרגילים מוצעים"), ("71_free_topic", "בקשה לתרגל אחוזים"), kicker="לתלמיד")

# 15. Privacy
two_images("פרטיות ובטיחות", [
    "- בלי הרשמה, בלי שמות ובלי פרטים אישיים. בסיום השיחה הכול נמחק",
    "- בכל שיחה מוצג גילוי נאות: מורה וירטואלי המופעל על ידי בינה מלאכותית, לא אדם. בהדגמה כל התלמידים מדומים",
], ("80_end_confirm", "סיום שיחה: אישור"), ("81_ended", "השיחה נמחקה"), kicker="פרטיות")

# 16. Status and request
columns("איפה אנחנו, ומה נבקש מכם", [
    ("מה עוד בדרך", ["- בגרסת ההדגמה התשובות כתובות מראש ואינן נוצרות בזמן אמת", "- הניסוח בעברית עדיין בבדיקה", "- כלים נוספים בפיתוח: גרפים ומאזניים", "- קלט קולי: בהמשך"]),
    ("מה נבקש מכם", ["- לבדוק מונחים וניסוחים: האם כך אומרים בכיתה?", "- להציע תרגילים וטעויות נפוצות מהכיתה שלכם", "- לחשוב איפה זה יכול לעזור: שיעורי בית, תרגול לפני מבחן, תלמידים שזקוקים לעוד תמיכה"]),
], kicker="השלב הבא", size=19, box_h=4.6)

out = HERE / "agentic-math-tutor-teachers-he.pptx"
prs.save(out)
print(out, out.stat().st_size // 1024, "KB", len(prs.slides), "slides")
