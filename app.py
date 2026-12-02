# ===================================================================
#  app.py  -  "איך מדברים איתו?"
#  המסך של הבוט ב-Streamlit.
#  הרצה:  streamlit run app.py
# ===================================================================

import streamlit as st
from my_bot import BOT_NAME, BOT_ICON, BOT_TAGLINE, WELCOME, EXAMPLE_QUESTIONS, PACKAGES
from agent import create_chat, ask, TOOLS_USED

# ===== הגדרות העמוד =====
st.set_page_config(page_title=BOT_NAME, page_icon=BOT_ICON, layout="centered")

# ===== עיצוב (CSS) =====
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;600;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stChatInput textarea, button {
    font-family: 'Heebo', sans-serif !important;
}
/* כיוון מימין לשמאל לכל האפליקציה */
.stApp, .stMarkdown, .stChatMessage, section[data-testid="stSidebar"] { direction: rtl; text-align: right; }
.stChatInput textarea { direction: rtl; text-align: right; }

/* רקע עדין */
.stApp { background: linear-gradient(180deg, #faf7f2 0%, #f3ede4 100%); }

/* כותרת עליונה */
.hero {
    background: #1f1d1b;
    color: #f5efe6;
    border-radius: 18px;
    padding: 26px 28px;
    margin-bottom: 18px;
    box-shadow: 0 8px 24px rgba(0,0,0,.12);
}
.hero h1 { margin: 0; font-size: 2rem; font-weight: 800; color: #f5efe6; }
.hero p  { margin: 6px 0 0; color: #c9a96e; font-weight: 600; letter-spacing: .5px; }

/* בועות הצ'אט */
.stChatMessage {
    background: #ffffff;
    border-radius: 16px;
    border: 1px solid #ece3d6;
    box-shadow: 0 2px 8px rgba(0,0,0,.04);
}

/* שורת הכלים מתחת לתשובה */
.tools {
    margin-top: 8px;
    padding: 6px 12px;
    background: #f7f1e7;
    border-right: 3px solid #c9a96e;
    border-radius: 8px;
    font-size: .85rem;
    color: #6b5a3e;
    direction: ltr;
    text-align: left;
    font-family: monospace;
}

/* כרטיסי חבילות בסרגל הצד */
.pkg {
    background: #ffffff;
    border: 1px solid #ece3d6;
    border-radius: 12px;
    padding: 10px 12px;
    margin-bottom: 8px;
}
.pkg b { color: #1f1d1b; }
.pkg span { color: #8a7553; font-size: .85rem; }

/* כפתורים */
.stButton > button {
    width: 100%;
    border-radius: 10px;
    border: 1px solid #c9a96e;
    background: #fffaf2;
    color: #1f1d1b;
}
.stButton > button:hover { background: #c9a96e; color: #fff; border-color: #c9a96e; }
</style>
""", unsafe_allow_html=True)


# ===== זיכרון השיחה (נשמר בין לחיצות) =====
if "chat" not in st.session_state:
    try:
        st.session_state.chat = create_chat()             # שיחה עם המודל
    except Exception as e:                                # למשל: אין מפתח ב-.env
        st.error("🔑 לא הצלחתי להתחבר ל-Gemini. כדאי לבדוק שיש קובץ .env "
                 "בתיקייה של app.py, ושכתוב בו GEMINI_API_KEY=המפתח")
        st.caption(f"פרטים טכניים: {e}")
        st.stop()                                         # עוצרים כאן בלי לקרוס
    st.session_state.messages = []                        # ההיסטוריה שמוצגת במסך


def show_tools(tools):
    """מציגה מתחת לתשובה אילו כלים הופעלו."""
    if tools:
        lines = "<br>".join(f"🔧 {t}" for t in tools)
        st.markdown(f'<div class="tools">{lines}</div>', unsafe_allow_html=True)


# ===== סרגל צד =====
with st.sidebar:
    st.markdown(f"## {BOT_ICON} {BOT_NAME}")
    st.caption(BOT_TAGLINE)

    st.markdown("### החבילות")
    for name, p in PACKAGES.items():
        st.markdown(
            f'<div class="pkg"><b>{name}</b> · ₪{p["base_price"]:,}<br>'
            f'<span>{p["description"]}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### נסי לשאול")
    clicked = None
    for q in EXAMPLE_QUESTIONS:
        if st.button(q, key=q):
            clicked = q

    st.divider()
    st.caption(f"🧠 מודל פעיל: {st.session_state.chat.model}")
    if st.button("🗑️ שיחה חדשה"):
        st.session_state.clear()
        st.rerun()


# ===== כותרת =====
st.markdown(
    f'<div class="hero"><h1>{BOT_ICON} {BOT_NAME}</h1><p>{BOT_TAGLINE}</p></div>',
    unsafe_allow_html=True,
)

# הודעת פתיחה
with st.chat_message("assistant", avatar=BOT_ICON):
    st.markdown(WELCOME.replace("\n", "  \n"))

# ההודעות הקודמות
for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar=BOT_ICON if m["role"] == "assistant" else "🙂"):
        st.markdown(m["text"])
        show_tools(m.get("tools"))


# ===== שליחת שאלה =====
question = st.chat_input("כתבי כאן שאלה...") or clicked

if question:
    st.session_state.messages.append({"role": "user", "text": question})
    with st.chat_message("user", avatar="🙂"):
        st.markdown(question)

    with st.chat_message("assistant", avatar=BOT_ICON):
        with st.spinner("חושב... (אם השרתים עמוסים זה יכול לקחת כמה שניות)"):
            answer = ask(st.session_state.chat, question)
            tools = list(TOOLS_USED)                     # העתק של הכלים שהופעלו
        st.markdown(answer)
        show_tools(tools)

    st.session_state.messages.append({"role": "assistant", "text": answer, "tools": tools})
