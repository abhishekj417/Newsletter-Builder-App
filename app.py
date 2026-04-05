import streamlit as st
import requests
from bs4 import BeautifulSoup
import google.generativeai as genai
from datetime import datetime
import urllib.parse
import re

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Newsletter Builder",
    page_icon="📧",
    layout="wide",
)

# ── Styling ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f9f9fb; }
    .stTextArea textarea { font-family: monospace; font-size: 13px; }
    .copy-box {
        background: #1e1e2e;
        color: #cdd6f4;
        border-radius: 8px;
        padding: 16px;
        font-family: monospace;
        font-size: 13px;
        white-space: pre-wrap;
        word-wrap: break-word;
    }
    .section-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 8px 16px;
        border-radius: 6px;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)

# ── Sidebar: API Key ──────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://em-content.zobj.net/source/apple/354/newspaper_1f4f0.png", width=60)
    st.title("⚙️ Settings")
    gemini_api_key = st.text_input(
        "Gemini API Key",
        type="password",
        help="Get yours free at https://aistudio.google.com/",
        placeholder="AIza..."
    )
    st.markdown("---")
    st.markdown("**Newsletter Style**")
    newsletter_tone = st.selectbox(
        "Tone",
        ["Professional & Concise", "Friendly & Casual", "Executive Briefing", "Storytelling"]
    )
    include_emojis = st.toggle("Include Emojis", value=True)
    max_articles_per_source = st.slider("Max articles per source", 1, 10, 5)
    st.markdown("---")
    st.markdown("**About**")
    st.caption("Scrape → Summarize → Gmail-Ready Newsletter")


# ── Helpers ───────────────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36"
}

def fetch_page(url: str) -> str:
    """Fetch raw HTML from a URL."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=12)
        r.raise_for_status()
        return r.text
    except Exception as e:
        return f"ERROR:{e}"


def extract_articles(html: str, base_url: str, max_items: int) -> list[dict]:
    """
    Extract article titles + snippets from an HTML page.
    Returns list of {title, snippet, url}.
    """
    if html.startswith("ERROR:"):
        return [{"title": "Could not fetch page", "snippet": html, "url": base_url}]

    soup = BeautifulSoup(html, "html.parser")
    articles = []

    # Remove clutter
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    # Try <article> tags first, then <h2>/<h3> headings
    candidates = soup.find_all("article")[:max_items]
    if not candidates:
        candidates = soup.find_all(["h2", "h3"])[:max_items * 2]

    seen_titles = set()
    for elem in candidates:
        if len(articles) >= max_items:
            break

        if elem.name == "article":
            heading = elem.find(["h1", "h2", "h3", "h4"])
            title = heading.get_text(strip=True) if heading else "Untitled"
            link_tag = elem.find("a", href=True)
            para = elem.find("p")
            snippet = para.get_text(strip=True)[:300] if para else ""
        else:
            title = elem.get_text(strip=True)
            link_tag = elem.find("a", href=True) or elem.find_parent("a")
            next_p = elem.find_next_sibling("p")
            snippet = next_p.get_text(strip=True)[:300] if next_p else ""

        if not title or title in seen_titles or len(title) < 5:
            continue
        seen_titles.add(title)

        # Resolve relative URLs
        href = ""
        if link_tag and link_tag.get("href"):
            href = urllib.parse.urljoin(base_url, link_tag["href"])

        articles.append({"title": title, "snippet": snippet, "url": href or base_url})

    if not articles:
        # Fallback: grab all visible text
        text = soup.get_text(separator="\n")[:3000]
        articles.append({"title": "Page Content", "snippet": text, "url": base_url})

    return articles


def build_gemini_prompt(
    sources_data: list[dict],
    tone: str,
    emojis: bool,
    newsletter_name: str,
    subject_line: str,
) -> str:
    source_text = ""
    for src in sources_data:
        source_text += f"\n\n### SOURCE: {src['name']} ({src['url']})\n"
        for art in src["articles"]:
            source_text += f"- **{art['title']}**\n  {art['snippet']}\n  Link: {art['url']}\n"

    emoji_instruction = "Use relevant emojis throughout" if emojis else "Do NOT use emojis"
    today = datetime.now().strftime("%B %d, %Y")

    return f"""You are a professional newsletter writer. Create a polished, ready-to-send Gmail newsletter body.

Newsletter Name: {newsletter_name}
Subject Line: {subject_line}
Date: {today}
Tone: {tone}
Emoji instruction: {emoji_instruction}

SOURCE CONTENT:
{source_text}

INSTRUCTIONS:
1. Start with a warm greeting and 1-2 sentence intro.
2. Group articles by source with a clear section header for each source.
3. For each article: write a 2-3 sentence compelling summary. Include the link at the end of each item.
4. End with a short sign-off line.
5. Format the output as PLAIN TEXT optimized for Gmail (no markdown, no HTML tags).
6. Use ALL CAPS for section headers (e.g., "--- TECH NEWS ---").
7. Separate sections with a line of dashes.
8. Keep total length between 400-800 words.
9. Make it feel curated and human, NOT robotic.

Output ONLY the newsletter body text, nothing else."""


def generate_newsletter_with_gemini(prompt: str, api_key: str) -> str:
    """Call Gemini API and return the newsletter text."""
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ Gemini API error: {e}"


def make_mailto_link(subject: str, body: str) -> str:
    """Build a mailto: link for one-click Gmail open."""
    encoded_body = urllib.parse.quote(body)
    encoded_subject = urllib.parse.quote(subject)
    return f"mailto:?subject={encoded_subject}&body={encoded_body}"


# ── Main UI ───────────────────────────────────────────────────────────────────
st.title("📧 Newsletter Builder")
st.caption("Add your sources → Generate → Copy into Gmail. Done.")

st.markdown("---")

# Step 1: Newsletter Details
col1, col2 = st.columns(2)
with col1:
    newsletter_name = st.text_input(
        "📰 Newsletter Name",
        value="My Weekly Digest",
        placeholder="e.g., The Fintech Pulse"
    )
with col2:
    subject_line = st.text_input(
        "✉️ Email Subject Line",
        value=f"Your Weekly Digest — {datetime.now().strftime('%B %d, %Y')}",
        placeholder="e.g., 5 Things You Need to Know This Week"
    )

st.markdown("---")

# Step 2: Source URLs
st.subheader("🌐 Step 1 — Add Your Sources")
st.caption("Paste one URL per line. Works with news sites, blogs, LinkedIn newsletters, RSS pages, etc.")

default_urls = """https://techcrunch.com
https://www.theverge.com
https://hbr.org"""

raw_urls = st.text_area(
    "Source URLs (one per line)",
    value=default_urls,
    height=140,
    placeholder="https://example.com\nhttps://anotherblog.com",
    label_visibility="collapsed"
)

# Optional: custom names
with st.expander("🏷️ Give your sources custom names (optional)"):
    st.caption("One name per line, matching the order of your URLs above.")
    raw_names = st.text_area("Custom Names", height=100, placeholder="Tech Crunch\nThe Verge\nHBR")

st.markdown("---")

# Step 3: Generate
st.subheader("⚡ Step 2 — Generate Newsletter")

if st.button("🚀 Build My Newsletter", type="primary", use_container_width=True):
    if not gemini_api_key:
        st.error("Please enter your Gemini API key in the sidebar.")
        st.stop()

    urls = [u.strip() for u in raw_urls.strip().splitlines() if u.strip()]
    if not urls:
        st.error("Please add at least one source URL.")
        st.stop()

    names_list = [n.strip() for n in raw_names.strip().splitlines() if n.strip()] if raw_names else []

    # Build source names
    source_names = []
    for i, url in enumerate(urls):
        if i < len(names_list) and names_list[i]:
            source_names.append(names_list[i])
        else:
            parsed = urllib.parse.urlparse(url)
            source_names.append(parsed.netloc.replace("www.", "").title())

    sources_data = []
    progress = st.progress(0, text="Starting...")

    for i, (url, name) in enumerate(zip(urls, source_names)):
        progress.progress(
            int((i / len(urls)) * 60),
            text=f"🔍 Fetching {name}..."
        )
        html = fetch_page(url)
        articles = extract_articles(html, url, max_articles_per_source)
        sources_data.append({"name": name, "url": url, "articles": articles})

    # Preview scraped articles
    with st.expander("📋 Scraped Articles Preview", expanded=False):
        for src in sources_data:
            st.markdown(f"**{src['name']}** — {len(src['articles'])} items")
            for art in src["articles"]:
                st.markdown(f"  • [{art['title']}]({art['url']})")
                if art["snippet"]:
                    st.caption(f"  {art['snippet'][:150]}...")

    progress.progress(65, text="🤖 Generating newsletter with Gemini AI...")

    prompt = build_gemini_prompt(
        sources_data,
        newsletter_tone,
        include_emojis,
        newsletter_name,
        subject_line,
    )
    newsletter_text = generate_newsletter_with_gemini(prompt, gemini_api_key)

    progress.progress(100, text="✅ Done!")
    progress.empty()

    if newsletter_text.startswith("❌"):
        st.error(newsletter_text)
    else:
        st.success("✅ Newsletter generated successfully!")
        st.markdown("---")

        # ── OUTPUT SECTION ────────────────────────────────────────────────────
        st.subheader("📨 Step 3 — Copy to Gmail")

        tab1, tab2 = st.tabs(["📄 Plain Text (Copy This)", "👁️ Preview"])

        with tab1:
            st.caption("👇 Click inside the box, Ctrl+A to select all, then Ctrl+C to copy. Paste directly into Gmail compose body.")
            st.text_area(
                "Newsletter Body",
                value=newsletter_text,
                height=500,
                label_visibility="collapsed",
                key="newsletter_output"
            )

            # Copy button (uses streamlit clipboard trick)
            st.code(newsletter_text, language=None)
            st.caption("⬆️ Use the copy icon (top right of the code block) for instant one-click copy.")

        with tab2:
            st.markdown(f"**Subject:** `{subject_line}`")
            st.markdown("---")
            st.text(newsletter_text)

        # ── Mailto link ───────────────────────────────────────────────────────
        st.markdown("---")
        col_a, col_b = st.columns([2, 1])
        with col_a:
            st.markdown("### 🔗 One-Click Open in Gmail")
            st.caption("Click the link below to open a new Gmail compose window with subject pre-filled.")
            mailto = make_mailto_link(subject_line, newsletter_text)
            st.markdown(f"[📨 Open Gmail Compose →]({mailto})")
        with col_b:
            st.metric("Word Count", len(newsletter_text.split()))
            st.metric("Sources Used", len(sources_data))
            total_articles = sum(len(s["articles"]) for s in sources_data)
            st.metric("Articles Scraped", total_articles)

        # ── Regenerate ────────────────────────────────────────────────────────
        st.markdown("---")
        st.info("💡 Not happy with the output? Adjust the tone in the sidebar and click **Build My Newsletter** again.")


# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("Built with Streamlit + Google Gemini · Newsletter Builder v1.0")
