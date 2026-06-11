"""Micro-Influencer Quality Scout — Streamlit 대시보드 (Persona 스타일 UI)."""

import html
import math
import os

import pandas as pd
import streamlit as st

import db
import scoring
import youtube_client as yt
from analyzer import analyze_comments
from youtube_client import YouTubeClientError

st.set_page_config(page_title="Micro-Influencer Quality Scout", page_icon="🔍", layout="wide")

db.init_db()

# ──────────────────────────── 스타일 (Persona 3 Reload 풍) ────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Noto+Sans+KR:wght@400;500;700&display=swap');

.stApp {
  background:
    radial-gradient(circle at 85% 8%, rgba(60,224,255,.16), transparent 40%),
    radial-gradient(circle at 8% 92%, rgba(255,46,77,.12), transparent 45%),
    linear-gradient(155deg, #050f2c 0%, #0a2468 55%, #07184a 100%);
  font-family: 'Noto Sans KR', sans-serif;
}
#MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; }

.p-head { font-family:'Black Han Sans',sans-serif; transform: skewX(-6deg); margin: 0 0 2px 8px; }
.p-head .l1 { font-size: 1.3rem; color: #3ce0ff; letter-spacing: 6px; }
.p-head .l2 { font-size: 3.2rem; color: #fff; line-height: 1.05; text-shadow: 4px 4px 0 rgba(255,46,77,.85); }
.p-sub { color: rgba(255,255,255,.65); margin: 4px 0 20px 10px; font-size: .95rem; }

.stTextInput input { background: rgba(255,255,255,.07) !important; color: #fff !important;
  border: 1px solid rgba(60,224,255,.45) !important; border-radius: 2px !important; }
.stTextInput label { color: #3ce0ff !important; font-weight: 700 !important; }
.stButton button { background: #ff2e4d !important; color: #fff !important; border: none !important;
  transform: skewX(-10deg); font-weight: 900 !important; letter-spacing: 2px; white-space: nowrap !important;
  padding: .55rem 2.4rem !important; border-radius: 2px !important; box-shadow: 4px 4px 0 rgba(0,0,0,.4); }
.stButton button:hover { background: #ff5570 !important; }
.stDownloadButton button { background: transparent !important; color: #3ce0ff !important;
  border: 1.5px solid #3ce0ff !important; transform: skewX(-10deg); font-weight: 700 !important; }

.card { display: flex; align-items: center; gap: 12px;
  background: linear-gradient(120deg, rgba(13,35,96,.95), rgba(7,20,58,.95));
  border-left: 5px solid #3ce0ff; border-radius: 4px; padding: 14px 22px; margin: 14px 0;
  transform: skewX(-2deg); box-shadow: 0 10px 26px rgba(0,0,0,.45); transition: transform .15s; }
.card:hover { transform: skewX(-2deg) translateY(-3px); }
.card.dim { opacity: .6; border-left-color: #5a6b94; }

.rank { font-family:'Black Han Sans'; font-size: 2.7rem; min-width: 72px; text-align: center;
  color: rgba(255,255,255,.22); }
.rank.r1 { color: #ffd75e; text-shadow: 3px 3px 0 rgba(255,46,77,.6); }
.rank.r2 { color: #dfe9ff; }
.rank.r3 { color: #e8a96b; }

.info { flex: 1; min-width: 0; }
.chname { font-family:'Black Han Sans'; font-size: 1.45rem; color: #fff !important;
  text-decoration: none !important; }
.chname:hover { color: #3ce0ff !important; }
.meta { color: rgba(255,255,255,.6); font-size: .88rem; margin: 2px 0 8px; }
.scoreline { display: flex; align-items: baseline; gap: 12px; }
.score { font-family:'Black Han Sans'; font-size: 2.3rem; color: #3ce0ff; }
.scoremax { color: rgba(255,255,255,.4); }
.badge { font-weight: 900; font-size: .78rem; letter-spacing: 2px; padding: 3px 14px;
  transform: skewX(-10deg); display: inline-block; }
.badge.high { background: #ff2e4d; color: #fff; }
.badge.medium { background: #ffb300; color: #1a1a2e; }
.badge.low { background: #3c4a6e; color: #cfd8ea; }
.bar { height: 8px; background: rgba(255,255,255,.12); border-radius: 2px; margin: 8px 0 10px; max-width: 520px; }
.bar .fill { height: 100%; border-radius: 2px; background: linear-gradient(90deg, #3ce0ff, #7af0c8); }
.summary { color: #fff; font-size: 1rem; font-weight: 500; }
.radar { flex: 0 0 auto; }

.keychip { display: inline-block; font-size: .82rem; font-weight: 700; letter-spacing: 1px;
  padding: 4px 14px; transform: skewX(-10deg); border-radius: 2px; margin: 4px 0 0 10px; }
.keychip.on { background: rgba(122,240,200,.15); color: #7af0c8; border: 1px solid #7af0c8; }
.keychip.off { background: rgba(255,179,0,.12); color: #ffb300; border: 1px solid #ffb300; }
div[data-testid="stDialog"] div[role="dialog"] {
  background: linear-gradient(155deg, #0a1d4f, #07153a); border: 1px solid rgba(60,224,255,.4); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

st.markdown(
    '<div class="p-head"><div class="l1">MICRO-INFLUENCER</div>'
    '<div class="l2">QUALITY SCOUT</div></div>'
    '<div class="p-sub">키워드 하나로 유튜버를 찾고, 댓글을 읽어 "광고 효과가 진짜 날 채널"만 골라냅니다.</div>',
    unsafe_allow_html=True,
)


# ──────────────────────────── API 키 연동 ────────────────────────────
def _resolve_key(name: str) -> str:
    """세션에 등록된 키 우선, 없으면 로컬 .env 폴백.

    Streamlit Cloud는 한 프로세스를 모든 방문자가 공유하므로
    방문자 키는 절대 os.environ에 쓰지 않는다.
    """
    return st.session_state.get(name) or os.getenv(name, "")


def _keys_ready() -> bool:
    return bool(_resolve_key("YOUTUBE_API_KEY") and _resolve_key("GEMINI_API_KEY"))


@st.dialog("🔑 API 연동")
def api_key_dialog():
    st.markdown(
        "이 앱은 **여러분 본인의 무료 API 키**로 동작합니다. "
        "키는 서버에 저장되지 않고, 브라우저 탭을 닫으면 사라집니다."
    )
    st.markdown(
        "**1️⃣ YouTube API 키** — [Google Cloud Console](https://console.cloud.google.com)에서 "
        "프로젝트 생성 → `YouTube Data API v3` 검색 후 **사용** 클릭 → "
        "사용자 인증 정보에서 **API 키** 발급 (무료)"
    )
    yt_key = st.text_input(
        "YouTube API 키", type="password", placeholder="AIza...",
        value=st.session_state.get("YOUTUBE_API_KEY", ""),
    )
    st.markdown(
        "**2️⃣ Gemini API 키** — [Google AI Studio](https://aistudio.google.com/apikey)에서 "
        "**API 키 만들기** 클릭 한 번이면 끝 (무료, 카드 등록 불필요)"
    )
    gm_key = st.text_input(
        "Gemini API 키", type="password", placeholder="AIza...",
        value=st.session_state.get("GEMINI_API_KEY", ""),
    )
    if st.button("저장하기"):
        st.session_state["YOUTUBE_API_KEY"] = yt_key.strip()
        st.session_state["GEMINI_API_KEY"] = gm_key.strip()
        st.rerun()


col_btn, col_chip = st.columns([1.4, 5])
with col_btn:
    if st.button("🔑 API 연동"):
        api_key_dialog()
with col_chip:
    if _keys_ready():
        st.markdown('<span class="keychip on">✅ API 연동됨</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="keychip off">⚠️ API 연동 필요 — 왼쪽 버튼을 눌러주세요</span>', unsafe_allow_html=True)


# ──────────────────────────── 표시용 헬퍼 ────────────────────────────
def _grade(value: float) -> tuple[str, str]:
    """0~100 값을 게임식 등급 문자와 색으로 변환."""
    if value >= 90:
        return "S", "#ffd75e"
    if value >= 70:
        return "A", "#3ce0ff"
    if value >= 50:
        return "B", "#8de08a"
    if value >= 30:
        return "C", "#ffb300"
    return "D", "#ff5e72"


def _radar_svg(stats: list[tuple[str, float]]) -> str:
    """Persona 스테이터스 화면풍 오각형 스탯 차트 SVG."""
    cx, cy, r = 125, 124, 70

    def pt(ratio: float, i: int) -> tuple[float, float]:
        a = -math.pi / 2 + i * 2 * math.pi / 5
        return cx + r * ratio * math.cos(a), cy + r * ratio * math.sin(a)

    parts = ['<svg width="250" height="244" viewBox="0 0 250 244" '
             'xmlns="http://www.w3.org/2000/svg">']
    # 격자 오각형 + 축선
    for g in (0.25, 0.5, 0.75, 1.0):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(g, i) for i in range(5)))
        op = 0.35 if g == 1.0 else 0.13
        parts.append(f'<polygon points="{pts}" fill="none" stroke="rgba(255,255,255,{op})" stroke-width="1"/>')
    for i in range(5):
        x, y = pt(1.0, i)
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="rgba(255,255,255,0.13)"/>')
    # 값 다각형 (0이어도 점이 보이게 최소 5%)
    ratios = [max(v, 5) / 100 for _, v in stats]
    vpts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(ratios[i], i) for i in range(5)))
    parts.append(f'<polygon points="{vpts}" fill="rgba(60,224,255,0.35)" stroke="#3ce0ff" stroke-width="2.5"/>')
    for i in range(5):
        x, y = pt(ratios[i], i)
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#3ce0ff"/>')
    # 라벨 + 등급
    for i, (label, value) in enumerate(stats):
        lx, ly = pt(1.42, i)
        if i == 0:
            ly -= 6
        g, color = _grade(value)
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" '
            f'font-family="Noto Sans KR,sans-serif" font-size="11" fill="rgba(255,255,255,0.85)">{label}'
            f'<tspan x="{lx:.1f}" dy="14" font-family="Black Han Sans,sans-serif" '
            f'font-size="15" fill="{color}">{g}</tspan></text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _summary(row: dict) -> str:
    """차트 해석을 대신해주는 한 줄 평."""
    if "비활성화" in row["verdict"]:
        return "🔒 댓글이 막혀 있어 분석할 수 없었어요"
    if row["spam"] >= 0.3:
        return f"⚠️ 댓글 10개 중 {round(row['spam'] * 10)}개가 스팸 — 구독자가 부풀려졌을 수 있어요"
    if row["niche"] < 40:
        return "🚫 검색한 주제와 결이 다른 채널이에요"
    if row["quality"] == 0 and row["intent"] == 0:
        return "💤 댓글이 너무 적어 아직 판단하기 어려워요"
    if row["verdict"] == "High" and row["intent"] >= 0.3:
        return f"🔥 댓글 10개 중 {round(row['intent'] * 10)}개가 구매 관련 — 1순위 협찬 후보!"
    if row["verdict"] == "High":
        return "💎 진짜 팬들이 모인 채널 — 협찬 추천"
    if row["verdict"] == "Medium":
        return "🤔 나쁘지 않지만 확신은 부족 — 후순위 후보"
    return "💤 광고 효과를 기대하기 어려워요 — 패스 추천"


def _card_html(rank: int, row: dict) -> str:
    name = html.escape(row["name"])
    category = html.escape(row["category"])
    verdict_key = "high" if row["verdict"].startswith("High") else (
        "medium" if row["verdict"].startswith("Medium") else "low")
    dim = " dim" if verdict_key == "low" else ""
    rank_cls = f" r{rank}" if rank <= 3 else ""
    stats = [
        ("댓글품질", row["quality"]),
        ("참여도", row["engagement_score"]),
        ("주제적합", row["niche"]),
        ("구매의향", min(row["intent"] / 0.4, 1.0) * 100),  # 40% 이상이면 만점
        ("클린도", (1 - row["spam"]) * 100),
    ]
    return (
        f'<div class="card{dim}">'
        f'<div class="rank{rank_cls}">{rank:02d}</div>'
        f'<div class="info">'
        f'<a class="chname" href="{row["url"]}" target="_blank" rel="noopener">{name} ↗</a>'
        f'<div class="meta">구독자 {row["subs"]:,}명 · {category}</div>'
        f'<div class="scoreline"><span class="score">{row["score"]:.0f}</span>'
        f'<span class="scoremax">/100</span>'
        f'<span class="badge {verdict_key}">{verdict_key.upper()}</span></div>'
        f'<div class="bar"><div class="fill" style="width:{row["score"]:.0f}%"></div></div>'
        f'<div class="summary">{_summary(row)}</div>'
        f'</div>'
        f'<div class="radar">{_radar_svg(stats)}</div>'
        f'</div>'
    )


# ──────────────────────────── 분석 파이프라인 ────────────────────────────
def run_analysis(keyword: str) -> list[dict]:
    yt_key = _resolve_key("YOUTUBE_API_KEY")
    gm_key = _resolve_key("GEMINI_API_KEY")
    candidates = yt.search_channels(keyword, max_results=10, api_key=yt_key)
    if not candidates:
        return []

    search_id = db.save_search(keyword)
    rows = []
    progress = st.progress(0, text="채널 분석 중...")

    for i, cand in enumerate(candidates):
        progress.progress(
            (i + 1) / len(candidates),
            text=f"({i + 1}/{len(candidates)}) {cand['channel_title']} 분석 중...",
        )
        try:
            channel = yt.get_channel_stats(cand["channel_id"], api_key=yt_key)
            video_stats = yt.get_video_stats(cand["video_id"], api_key=yt_key)
            comments = yt.get_recent_comments(cand["video_id"], max_comments=50, api_key=yt_key)
        except YouTubeClientError as e:
            st.warning(f"{cand['channel_title']}: {e}")
            continue

        db.upsert_channel(channel)
        db.upsert_video(
            {
                "video_id": cand["video_id"],
                "channel_id": cand["channel_id"],
                "title": cand["video_title"],
                **video_stats,
            }
        )
        db.save_comments(cand["video_id"], comments)

        analysis = analyze_comments(
            comments,
            video_title=cand["video_title"],
            channel_description=channel["description"],
            keyword=keyword,
            api_key=gm_key,
        )

        engagement_rate = scoring.calc_engagement_rate(
            video_stats["view_count"], video_stats["like_count"], video_stats["comment_count"]
        )
        engagement_score = scoring.engagement_rate_to_score(engagement_rate)
        conversion_score = scoring.calc_conversion_score(
            analysis["comment_quality_score"],
            engagement_score,
            analysis["niche_relevance_score"],
            analysis["spam_ratio"],
        )
        verdict = analysis["verdict"] if comments else "Low (댓글 비활성화)"

        db.save_analysis_result(
            {
                "search_id": search_id,
                "channel_id": cand["channel_id"],
                "comment_quality_score": analysis["comment_quality_score"],
                "spam_ratio": analysis["spam_ratio"],
                "purchase_intent_ratio": analysis["purchase_intent_ratio"],
                "niche_relevance_score": analysis["niche_relevance_score"],
                "engagement_rate": engagement_rate,
                "conversion_score": conversion_score,
                "verdict": verdict,
            }
        )
        rows.append(
            {
                "name": channel["title"],
                "url": f"https://www.youtube.com/channel/{cand['channel_id']}",
                "subs": channel["subscriber_count"],
                "category": channel["category"],
                "score": conversion_score,
                "verdict": verdict,
                "quality": analysis["comment_quality_score"],
                "engagement_rate": engagement_rate,
                "engagement_score": engagement_score,
                "niche": analysis["niche_relevance_score"],
                "intent": analysis["purchase_intent_ratio"],
                "spam": analysis["spam_ratio"],
            }
        )

    progress.empty()
    return rows


# 스타일 확인용 데모 모드 (브라우저에서 ?demo=1 붙여 접속)
DEMO_ROWS = [
    {"name": "이상그이상", "url": "https://www.youtube.com", "subs": 33300, "category": "Action-adventure game",
     "score": 72.1, "verdict": "High", "quality": 90, "engagement_rate": 0.0134, "engagement_score": 26.8,
     "niche": 95, "intent": 0.4, "spam": 0.0},
    {"name": "닌텐도 덕후 동백이", "url": "https://www.youtube.com", "subs": 989, "category": "Video game culture",
     "score": 48.8, "verdict": "Medium", "quality": 65, "engagement_rate": 0.0061, "engagement_score": 12.2,
     "niche": 80, "intent": 0.06, "spam": 0.18},
    {"name": "가전로그", "url": "https://www.youtube.com", "subs": 14700, "category": "Technology",
     "score": 1.9, "verdict": "Low", "quality": 0, "engagement_rate": 0.0032, "engagement_score": 6.4,
     "niche": 10, "intent": 0.0, "spam": 0.0},
]

# ──────────────────────────── 화면 ────────────────────────────
keyword = st.text_input("검색 키워드", placeholder="예: 닌텐도 스위치 게임, mechanical keyboard review")
start = st.button("분석 시작")

if "demo" in st.query_params and "results" not in st.session_state:
    st.session_state["results"] = DEMO_ROWS
    st.session_state["keyword"] = "데모"

if start:
    if not _keys_ready():
        st.warning("먼저 API 키를 연동해주세요. 위의 '🔑 API 연동' 버튼을 누르면 무료 발급 방법이 나옵니다.")
        api_key_dialog()
    elif not keyword.strip():
        st.warning("키워드를 입력해주세요.")
    else:
        try:
            with st.spinner("채널 후보를 검색하는 중..."):
                rows = run_analysis(keyword.strip())
        except YouTubeClientError as e:
            st.error(str(e))
            rows = None
        if rows is not None and not rows:
            st.info("검색 결과가 없습니다. 다른 키워드를 시도해보세요.")
        elif rows:
            st.session_state["results"] = rows
            st.session_state["keyword"] = keyword.strip()

if st.session_state.get("results"):
    rows = sorted(st.session_state["results"], key=lambda r: r["score"], reverse=True)
    kw = st.session_state.get("keyword", "")

    st.markdown(
        f'<div class="p-head" style="margin-top:24px"><div class="l1">RESULT — {html.escape(kw)}</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        "".join(_card_html(i + 1, row) for i, row in enumerate(rows)),
        unsafe_allow_html=True,
    )

    df = pd.DataFrame(
        [
            {
                "순위": i + 1,
                "채널명": r["name"],
                "채널URL": r["url"],
                "구독자": r["subs"],
                "conversion_score": r["score"],
                "verdict": r["verdict"],
                "카테고리": r["category"],
                "댓글품질": r["quality"],
                "참여율(%)": round(r["engagement_rate"] * 100, 2),
                "구매의향비율": r["intent"],
                "스팸비율": r["spam"],
            }
            for i, r in enumerate(rows)
        ]
    )
    st.download_button(
        "📥 CSV 다운로드",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"influencer_scout_{kw.replace(' ', '_')}.csv",
        mime="text/csv",
    )
