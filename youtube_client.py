"""YouTube Data API v3 수집 모듈."""

import os

from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

load_dotenv()


class YouTubeClientError(Exception):
    """사람이 읽을 수 있는 메시지를 담은 YouTube API 에러."""


def _get_service(api_key: str | None = None):
    # 멀티유저(Streamlit Cloud) 환경에서는 호출자가 세션별 키를 넘기고,
    # 로컬에서는 .env의 키로 폴백한다.
    api_key = api_key or os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise YouTubeClientError(
            "YouTube API 키가 설정되지 않았습니다. 'API 연동' 버튼으로 키를 등록해주세요."
        )
    return build("youtube", "v3", developerKey=api_key)


def _human_error(e: HttpError, context: str) -> YouTubeClientError:
    reason = ""
    try:
        reason = e.error_details[0].get("reason", "")
    except (AttributeError, IndexError, KeyError, TypeError):
        pass
    if reason == "quotaExceeded":
        msg = f"{context} 실패: YouTube API 일일 할당량(quota)을 초과했습니다. 내일 다시 시도해주세요."
    elif reason == "commentsDisabled":
        msg = f"{context} 실패: 이 영상은 댓글이 비활성화되어 있습니다."
    elif e.resp.status in (400, 403) and "key" in str(e).lower():
        msg = f"{context} 실패: API 키가 유효하지 않습니다. .env의 YOUTUBE_API_KEY를 확인해주세요."
    else:
        msg = f"{context} 실패 (HTTP {e.resp.status}): {e._get_reason()}"
    return YouTubeClientError(msg)


def search_channels(keyword: str, max_results: int = 10, *, api_key: str | None = None) -> list[dict]:
    """키워드로 영상을 검색해 채널 후보를 반환한다.

    quota 절약을 위해 search.list 1회만 호출하고,
    채널당 분석 영상은 가장 먼저 검색된 1개로 제한한다.

    반환: [{channel_id, channel_title, video_id, video_title}, ...]
    """
    service = _get_service(api_key)
    try:
        # 채널 중복 제거 후에도 max_results개를 채우도록 여유 있게 검색
        resp = (
            service.search()
            .list(
                q=keyword,
                part="snippet",
                type="video",
                order="relevance",
                maxResults=min(max_results * 3, 50),
            )
            .execute()
        )
    except HttpError as e:
        raise _human_error(e, "영상 검색")

    candidates: list[dict] = []
    seen_channels: set[str] = set()
    for item in resp.get("items", []):
        snippet = item["snippet"]
        channel_id = snippet["channelId"]
        if channel_id in seen_channels:
            continue  # 채널당 영상 1개 제한
        seen_channels.add(channel_id)
        candidates.append(
            {
                "channel_id": channel_id,
                "channel_title": snippet["channelTitle"],
                "video_id": item["id"]["videoId"],
                "video_title": snippet["title"],
            }
        )
        if len(candidates) >= max_results:
            break
    return candidates


def get_channel_stats(channel_id: str, *, api_key: str | None = None) -> dict:
    """채널 구독자/조회수 등 통계와 설명을 반환한다."""
    service = _get_service(api_key)
    try:
        resp = (
            service.channels()
            .list(part="statistics,snippet,topicDetails", id=channel_id)
            .execute()
        )
    except HttpError as e:
        raise _human_error(e, "채널 통계 조회")

    items = resp.get("items", [])
    if not items:
        raise YouTubeClientError(f"채널({channel_id})을 찾을 수 없습니다.")

    item = items[0]
    stats = item.get("statistics", {})
    snippet = item.get("snippet", {})
    # topicDetails의 카테고리 URL에서 마지막 경로만 추출 (예: .../Technology -> Technology)
    topics = item.get("topicDetails", {}).get("topicCategories", [])
    category = topics[0].rsplit("/", 1)[-1].replace("_", " ") if topics else "기타"

    return {
        "channel_id": channel_id,
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "subscriber_count": int(stats.get("subscriberCount", 0)),
        "view_count": int(stats.get("viewCount", 0)),
        "video_count": int(stats.get("videoCount", 0)),
        "category": category,
    }


def get_video_stats(video_id: str, *, api_key: str | None = None) -> dict:
    """영상 조회수/좋아요/댓글수를 반환한다 (참여율 계산용)."""
    service = _get_service(api_key)
    try:
        resp = service.videos().list(part="statistics", id=video_id).execute()
    except HttpError as e:
        raise _human_error(e, "영상 통계 조회")

    items = resp.get("items", [])
    if not items:
        raise YouTubeClientError(f"영상({video_id})을 찾을 수 없습니다.")

    stats = items[0].get("statistics", {})
    return {
        "view_count": int(stats.get("viewCount", 0)),
        "like_count": int(stats.get("likeCount", 0)),
        "comment_count": int(stats.get("commentCount", 0)),
    }


def get_recent_comments(video_id: str, max_comments: int = 50, *, api_key: str | None = None) -> list[str]:
    """최근 댓글 텍스트 리스트를 반환한다.

    댓글이 비활성화된 영상은 빈 리스트를 반환한다 (분석에서 Low 처리).
    """
    service = _get_service(api_key)
    try:
        resp = (
            service.commentThreads()
            .list(
                part="snippet",
                videoId=video_id,
                maxResults=min(max_comments, 100),
                order="relevance",
                textFormat="plainText",
            )
            .execute()
        )
    except HttpError as e:
        err = _human_error(e, "댓글 수집")
        if "비활성화" in str(err):
            return []
        raise err

    return [
        item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
        for item in resp.get("items", [])
    ][:max_comments]
