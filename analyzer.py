"""Gemini 댓글 품질 분석 모듈 (무료 사용량으로 동작)."""

import json
import os
import re

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

load_dotenv()

MODEL = "gemini-2.5-flash"

DEFAULT_RESULT = {
    "comment_quality_score": 0,
    "spam_ratio": 0.0,
    "purchase_intent_ratio": 0.0,
    "niche_relevance_score": 0,
    "verdict": "Low",
}

SYSTEM_PROMPT = """\
You are a marketing analyst evaluating YouTube comment quality for influencer marketing.

Given a batch of comments from one video (plus the video title, channel description, and the search keyword), analyze:
1. comment_quality_score (0-100): How genuine, substantive, and engaged the comments are. Generic one-liners and emoji-only comments score low; specific questions, experiences, and product discussions score high.
2. spam_ratio (0.0-1.0): Fraction of comments that are spam, bots, self-promotion, or copy-paste.
3. purchase_intent_ratio (0.0-1.0): Fraction of comments showing buying interest (asking where to buy, price, comparisons, "I bought this because of you", etc.).
4. niche_relevance_score (0-100): How well the video/channel matches the search keyword's niche, judged from the video title, channel description, and what commenters talk about.
5. verdict: "High" | "Medium" | "Low" — overall fit as a marketing partner.

Respond with ONLY this JSON object, no markdown, no explanation:
{"comment_quality_score": <int>, "spam_ratio": <float>, "purchase_intent_ratio": <float>, "niche_relevance_score": <int>, "verdict": "High"|"Medium"|"Low"}
"""


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    # ```json ... ``` 또는 ``` ... ``` 제거
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        return match.group(1)
    return text


def _safe_parse(text: str) -> dict:
    try:
        data = json.loads(_strip_code_fences(text))
    except (json.JSONDecodeError, TypeError):
        return dict(DEFAULT_RESULT)

    result = dict(DEFAULT_RESULT)
    try:
        result["comment_quality_score"] = max(0, min(100, int(data["comment_quality_score"])))
        result["spam_ratio"] = max(0.0, min(1.0, float(data["spam_ratio"])))
        result["purchase_intent_ratio"] = max(0.0, min(1.0, float(data["purchase_intent_ratio"])))
        result["niche_relevance_score"] = max(0, min(100, int(data.get("niche_relevance_score", 0))))
        verdict = str(data["verdict"]).capitalize()
        result["verdict"] = verdict if verdict in ("High", "Medium", "Low") else "Low"
    except (KeyError, ValueError, TypeError):
        return dict(DEFAULT_RESULT)
    return result


def analyze_comments(
    comments: list[str],
    video_title: str = "",
    channel_description: str = "",
    keyword: str = "",
    *,
    api_key: str | None = None,
) -> dict:
    """댓글 묶음을 Gemini로 분석해 품질 지표 dict를 반환한다.

    실패하거나 댓글이 없으면 기본값(전부 0, verdict Low)을 반환한다.
    멀티유저 환경에서는 호출자가 세션별 api_key를 넘기고, 로컬은 .env 폴백.
    """
    if not comments:
        return dict(DEFAULT_RESULT)

    api_key = api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY가 설정되지 않았습니다. .env 파일을 확인해주세요.")
        return dict(DEFAULT_RESULT)

    numbered = "\n".join(f"{i + 1}. {c[:500]}" for i, c in enumerate(comments))
    user_message = (
        f"Search keyword: {keyword}\n"
        f"Video title: {video_title}\n"
        f"Channel description: {channel_description[:1000]}\n\n"
        f"Comments ({len(comments)}):\n{numbered}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL,
            contents=user_message,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                # 분류 작업이라 추론(thinking) 불필요 — 끄면 더 빠르고 무료 한도 절약
                thinking_config=genai_types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return _safe_parse(response.text)
    except genai_errors.APIError as e:
        print(f"Gemini API 호출 실패: {e}")
        return dict(DEFAULT_RESULT)
