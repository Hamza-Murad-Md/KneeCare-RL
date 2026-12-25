"""Talk of 25 Dec 2026: 8 slides, 10 minutes, plain design (4 bullets left, figure right),
Hebrew read-aloud script in the speaker notes and in a Word file.

Every number comes from RESULTS.md (IDs in comments). Figures come from figures/.
Usage: .venv\\Scripts\\python.exe code\\make_talk8.py
Outputs: talk_25dec/KneeCare_RL_8slides_10min.pptx, talk_25dec/KneeCare_RL_script_10min_he.docx
"""
import os
import sys

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt as PPt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kneecare.params import ROOT  # noqa: E402

FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "talk_25dec")
INK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x66, 0x66, 0x66)
FOOT = "Simulator calibrated on OAI data; not a clinically validated policy."

# (title, 4 bullets, figure, Hebrew script)
SLIDES = [
    ('When to replace the knee: an RL laboratory',
     ['Decision: wait or replace the knee (TKR), once a year', 'Simulator calibrated on the Osteoarthritis Initiative (OAI)', 'Optimal policy by value iteration = the answer key', 'Seven RL agents learn the same decision from experience'],
     'knee_xrays.png',
     'שלום לכולם. הפרויקט שלי עוסק בשאלה מתי כדאי להחליף מפרק ברך שחוק. בצילומי הרנטגן מימין יש ברך תקינה, ברך עם שחיקה מתקדמת, וברך אחרי ניתוח החלפה. הניתוח מקל על הכאב, אבל יש לו מחיר: שנת החלמה, סיכון ניתוחי, ואפשרות לניתוח חוזר. ההחלטה אם לנתח חוזרת כל שנה, והתוצאה שלה מתבררת רק אחרי שנים, ולכן היא מתאימה ללמידה מחזקת. בניתי סימולטור של ההחלטה על סמך נתוני מחקר ה־Osteoarthritis Initiative, ובו נבדק עד כמה סוכני למידה מחזקת לומדים מתי לנתח.'),
    ('The MDP',
     ['State: age, KL grade 0-4, pain band 0-3, implant status (1,401 states)', 'Action: wait or TKR; TKR only on a native knee with KL >= 2', 'Reward: yearly utility of the pain band, minus surgery and revision losses', 'Return: discounted QALYs, gamma = 0.97; one step = one year'],
     'mdp_diagram.png',
     'ניסחתי את הבעיה כתהליך החלטה מרקובי. כל צעד הוא שנה, וכל אפיזודה היא ברך אחת עד מוות או גיל תשעים וחמש. המצב כולל את הגיל, את דרגת השחיקה בצילום, את רמת הכאב, ואת מצב הברך: טבעית, אחרי החלפה, או אחרי ניתוח חוזר. בכל שנה אפשר להמתין או להחליף, וההחלפה מותרת רק משחיקה בדרגה שתיים. התגמול הוא איכות החיים לפי רמת הכאב, פחות הפסד בשנת ניתוח, והוא נמדד בשנות חיים מתוקננות לאיכות. את קצב השחיקה והכאב אמדתי מנתוני המחקר, ואת התמותה והסיכון לניתוח חוזר לקחתי מהספרות.'),
    ('The answer key: value iteration',
     ['Small model, so value iteration solves it exactly: J* = 11.177 QALY', 'pi* operates on KL 3-4 with any pain; KL 2 only with severe pain before 68', "Never operate loses 0.170; OAI practice 0.114; rule 'KL >= 2 and pain >= 2' only 0.007", 'Flat landscape: half the decisions differ by < 0.037 QALY'],
     'policy_map.png',
     'מכיוון שהמודל קטן, אפשר לחשב את המדיניות האופטימלית שלו באיטרציית ערכים. המדיניות הזאת משמשת כמפתח תשובות לכל הסוכנים. היא מנתחת בשחיקה בדרגה שלוש וארבע כמעט בכל כאב, ובדרגה שתיים רק כשהכאב חמור, או מגיל שישים ושמונה גם בכאב בינוני. לשם השוואה, מי שאף פעם לא מנתח מפסיד אפס נקודה אחת שבע, ודפוס הניתוחים שנצפה במחקר מפסיד אפס נקודה אחת אחת ארבע. כלל פשוט, לנתח מדרגה שתיים עם כאב בינוני, מפסיד רק שבע אלפיות. בחצי מההחלטות ההפרש בין הפעולות קטן מארבע מאיות, ולכן קשה ללמוד אותן.'),
    ('Seven agents, one tuning protocol',
     ['Tabular: Q-learning, SARSA, Expected SARSA, Double Q-learning', 'Function approximation: DQN, Double DQN, one-step actor-critic', 'Grid: 54 settings x 5 seeds, same budget for every agent', 'Winners: exploration floor 0.2; optimistic init hurt every agent'],
     'hparam_tabular_sensitivity.png',
     'בדקתי שבעה סוכנים שלומדים רק מניסיון. ארבעה טבלאיים: SARSA, Q-learning, Expected SARSA ו־Double Q-learning, ושלושה שמשתמשים ברשת נוירונים: Deep Q-Network, Double Deep Q-Network ו־actor-critic. כדי שההשוואה תהיה הוגנת, כל סוכן קיבל אותו תקציב כיוונון. כל הסוכנים הטבלאיים הצליחו יותר כשהמשיכו לחקור בעשרים אחוז מהצעדים, כנראה כי ההחלטות החשובות מגיעות מאוחר. אחרי הכיוונון, כל סוכן הורץ עשר פעמים מחדש, והתוצאות הן ממוצע של הריצות האלה.'),
    ('Tabular result: Q-learning gets closest',
     ['Q-learning: gap 0.010 QALY, 85% agreement with pi* (97% on decisive states)', 'SARSA and Expected SARSA: gap 0.013, 69% agreement', 'Double Q-learning: gap 0.019, 45% agreement', 'Episodes to a 0.02 gap: 180k / 290k / 240k / 470k'],
     'tabular_final_learning_curves.png',
     'אלה תוצאות הסוכנים הטבלאיים. אני מודד שני דברים: כמה רחוק הסוכן מהמדיניות האופטימלית, ובכמה מההחלטות הוא בוחר כמוה. Q-learning הגיע הכי קרוב: מרחק של עשר אלפיות, והתאמה של שמונים וחמישה אחוז. SARSA ו־Expected SARSA רחוקים בשלוש־עשרה אלפיות, עם התאמה של שישים ותשעה אחוז. Double Q-learning רחוק בתשע־עשרה אלפיות, עם התאמה של ארבעים וחמישה אחוז. Q-learning גם למד הכי מהר.'),
    ('Why the agents differ',
     ['On- vs off-policy: SARSA learns the value of its exploring policy', 'Double Q underestimates waiting (−0.22 vs −0.04 QALY) and over-operates', 'Rare states stay wrong: 56-63% wrong after 1-9 visits', 'After 10,000+ visits: 5% wrong (Q-learning) to 38% (Double Q)'],
     'tabular_final_visits_vs_error.png',
     'יש שלושה הסברים להבדלים. הראשון: SARSA לומד את ערך המדיניות שהוא מבצע, כולל צעדי החקירה האקראיים, ואילו Q-learning לומד את ערך המדיניות הטובה ביותר. השני: Double Q-learning מחלק את הנתונים בין שתי טבלאות, ולכן מעריך את ההמתנה נמוך מדי ומנתח מוקדם מדי. השלישי: מצבים נדירים. כפי שרואים בגרף, במצבים שהסוכן ביקר בהם מעט, יותר ממחצית ההחלטות שגויות, ובמצבים שביקר בהם הרבה, Q-learning טועה רק בחמישה אחוז.'),
    ('Deep agents do not beat a simple rule',
     ['Continuous simulator: raw pain, age, BMI; tables no longer work', 'Vs rule on the same 20,000 patients: DQN −0.074, Double DQN −0.061, actor-critic −0.083 QALY', "Actor-critic: 6 of 10 seeds collapse to 'never' or 'always'", 'Deadly triad: bootstrapping + off-policy + function approximation'],
     'deep_final_learning_curves.png',
     'בשלב הבא בניתי גרסה רציפה של הסימולטור, עם ציון כאב מאפס עד עשרים, גיל ומדד מסת הגוף. כאן טבלה לא מספיקה, ולכן צריך רשת נוירונים. על אותם עשרים אלף מטופלים מדומים, הכלל הפשוט קיבל את הציון הגבוה ביותר, ואף סוכן עמוק לא עבר אותו. הפער היה בין שש לשמונה מאיות. התוצאות השתנו מאוד בין ריצות, כפי שלמדנו בקורס על חוסר יציבות של רשתות נוירונים בלמידה מחזקת, וב־actor-critic שש מתוך עשר ריצות נתקעו במדיניות קבועה. ייתכן שאימון ארוך יותר היה משנה את התוצאה.'),
    ('What would change the policy, and the limits',
     ['Across literature ranges: >= 92% agreement with base policy; OAI resampling 93%', 'What moves it: the utility scale and the (unsourced) surgery-year loss', 'Limits: a simulator, not reality; post-op outcomes from patients who chose surgery', 'Summary: Q-learning came closest (gap 0.010); a simple rule was 0.007 from the optimum'],
     'sensitivity_tornado.png',
     'לסיום, בדקתי את רגישות המדיניות לפרמטרים מהספרות. בכל התרחישים היא הסכימה עם המדיניות המקורית בלפחות תשעים ושניים אחוז מההחלטות. הפרמטר שהשפיע הכי הרבה הוא ההפסד באיכות החיים בשנת הניתוח, ולו לא מצאתי מקור. המגבלות: זה סימולטור ולא המציאות, התוצאות אחרי ניתוח באות ממי שבחר להינתח, ולכן אין כאן המלצה קלינית. לסיכום, במודל הזה Q-learning הגיע הכי קרוב למדיניות האופטימלית, והסוכנים העמוקים לא עברו כלל פשוט. הנתונים מגיעים ממחקר ה־Osteoarthritis Initiative. תודה רבה.'),
]

ACK = ("Data: Osteoarthritis Initiative (OAI), a public-private partnership funded by the NIH "
       "(N01-AR-2-2258 to N01-AR-2-2262) and private partners; this work does not necessarily reflect "
       "the views of the OAI investigators, the NIH or the private funding partners.")


def add_text(slide, x, y, w, h, text, size, color=INK, bold=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = text
    r.font.size, r.font.bold, r.font.name = PPt(size), bold, "Arial"
    r.font.color.rgb = color
    return tb


def bullets(slide, items):
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(1.6), Inches(5.7), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, t in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.35)))
        pPr.set("indent", str(-Inches(0.3)))
        bu = OxmlElement("a:buChar")
        bu.set("char", "\u2022")
        pPr.append(bu)
        p.space_after = PPt(18)
        r = p.add_run()
        r.text = t
        r.font.size, r.font.name = PPt(20), "Arial"
        r.font.color.rgb = INK


def picture(slide, name, box=(6.55, 1.3, 6.35, 5.4)):
    x, y, w, h = box
    iw, ih = Image.open(os.path.join(FIG, name)).size
    if iw / ih > w / h:
        pw, ph = w, w * ih / iw
    else:
        pw, ph = h * iw / ih, h
    slide.shapes.add_picture(os.path.join(FIG, name), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                             Inches(pw), Inches(ph))


def build_pptx(path):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for i, (title, items, fig, script) in enumerate(SLIDES, 1):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        add_text(s, 0.6, 0.4, 12.1, 0.9, title, 32, bold=True)
        if i == 1:
            add_text(s, 0.6, 1.05, 12.1, 0.5, "Hamza Murad - Introduction to Reinforcement Learning, University of Haifa",
                     14, GREY)
        bullets(s, items)
        picture(s, fig)
        add_text(s, 0.6, 7.0, 9.0, 0.35, FOOT, 11, GREY)
        add_text(s, 12.2, 7.0, 0.6, 0.35, str(i), 11, GREY)
        if i == 1:
            add_text(s, 6.55, 6.3, 6.35, 0.6, "X-rays: Wikimedia Commons. Normal: Ptrump16, CC BY-SA 4.0; osteoarthritis: "
                     "James Heilman, MD, CC BY-SA 4.0; replacement: CC0. Not OAI data.", 10, GREY)
        if i == len(SLIDES):
            add_text(s, 0.6, 6.3, 5.8, 0.6, ACK, 9, GREY)
        s.notes_slide.notes_text_frame.text = script
    prs.save(path)


def rtl(par):
    pPr = par._p.get_or_add_pPr()
    pPr.append(OxmlElement("w:bidi"))
    for r in par.runs:
        rPr = r._r.get_or_add_rPr()
        rPr.append(OxmlElement("w:rtl"))
        r.font.name = "Arial"
        r.font.size = Pt(14)
        rPr.find(qn("w:rFonts")).set(qn("w:cs"), "Arial")
        szcs = OxmlElement("w:szCs")
        szcs.set(qn("w:val"), "28")
        rPr.append(szcs)


def build_docx(path):
    doc = Document()
    p = doc.add_paragraph()
    p.add_run("תסריט הרצאה - KneeCare-RL - 8 שקפים, כ־10 דקות").bold = True
    rtl(p)
    for i, (title, _, _, script) in enumerate(SLIDES, 1):
        h = doc.add_paragraph()
        h.add_run(f"שקף {i}: {title}").bold = True
        rtl(h)
        b = doc.add_paragraph(script)
        b.paragraph_format.line_spacing = 1.5
        rtl(b)
    doc.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build_pptx(os.path.join(OUT, "KneeCare_RL_8slides_10min.pptx"))
    build_docx(os.path.join(OUT, "KneeCare_RL_script_10min_he.docx"))
    words = [len(s[3].split()) for s in SLIDES]
    print("words per slide", words, "total", sum(words))
