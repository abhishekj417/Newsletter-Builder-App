# 📧 Newsletter Builder App

A Streamlit app that scrapes your favourite websites, summarises the content using **Google Gemini**, and produces a Gmail-ready newsletter body you can paste and send in seconds.

---

## ✨ Features
- Add unlimited source URLs (news sites, blogs, etc.)
- Scrapes top articles automatically — no RSS feed required
- AI-generated newsletter via **Gemini 1.5 Flash** (free tier available)
- One-click copy via code block
- One-click **mailto:** link to open Gmail compose
- Tone options: Professional, Casual, Executive, Storytelling
- Emoji toggle, article count slider

---

## 🚀 Deploy on Streamlit Cloud

1. Fork / clone this repo
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click **New App** → select this repo → set main file: `app.py`
4. Add your `GEMINI_API_KEY` in **Secrets** (optional — app also accepts it via sidebar UI)
5. Click **Deploy** ✅

---

## 🔑 Getting a Free Gemini API Key

1. Go to [https://aistudio.google.com/](https://aistudio.google.com/)
2. Sign in with Google
3. Click **Get API Key** → Create API Key
4. Paste it in the sidebar when running the app

---

## 🛠️ Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## 📖 How to Use

1. Enter your **Gemini API Key** in the sidebar
2. Choose your **tone** and settings
3. Paste your **source URLs** (one per line)
4. Click **🚀 Build My Newsletter**
5. Copy the output → paste into Gmail → Send!

---

## 🌐 Example Sources That Work Well

- https://techcrunch.com
- https://www.theverge.com
- https://hbr.org
- https://www.coindesk.com
- https://www.bloomberg.com/technology
- https://www.reuters.com/technology/

---

Built with ❤️ using Streamlit + Google Gemini
