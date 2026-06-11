"""모듈 임포트·DB 초기화·점수 계산·JSON 파싱 스모크 테스트."""

import db
import scoring
import youtube_client  # noqa: F401 (임포트 가능 여부 확인)
from analyzer import _safe_parse, analyze_comments

db.init_db()
conn = db.get_connection()
tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
conn.close()
expected = {"analysis_results", "channels", "comments", "searches", "videos"}
assert expected <= set(tables), f"테이블 누락: {expected - set(tables)}"
print("DB 테이블 5개 생성 확인:", sorted(expected))

assert scoring.engagement_rate_to_score(0.05) == 100.0
assert scoring.engagement_rate_to_score(0.0) == 0.0
assert scoring.engagement_rate_to_score(0.10) == 100.0  # 상한 클램프
# 0.5*80 + 0.3*60 + 0.2*90 - 0.2*30 = 40+18+18-6 = 70.0
assert scoring.calc_conversion_score(80, 60, 90, 0.2) == 70.0
assert scoring.calc_conversion_score(0, 0, 0, 1.0) == 0.0  # 음수 클램프
print("점수 계산 검증 통과")

fenced = '```json\n{"comment_quality_score": 75, "spam_ratio": 0.1, "purchase_intent_ratio": 0.3, "niche_relevance_score": 88, "verdict": "High"}\n```'
parsed = _safe_parse(fenced)
assert parsed["comment_quality_score"] == 75 and parsed["verdict"] == "High"
broken = _safe_parse("이건 JSON이 아님")
assert broken["verdict"] == "Low" and broken["comment_quality_score"] == 0
print("코드펜스 제거·안전 파싱 검증 통과")

empty = analyze_comments([])  # 댓글 0개 → API 호출 없이 기본값
assert empty["verdict"] == "Low"
print("빈 댓글 기본값 검증 통과")

print("\n모든 스모크 테스트 통과")
