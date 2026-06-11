# 🔍 Micro-Influencer Quality Scout

> 키워드 하나로 유튜브 마이크로 인플루언서를 찾고, **댓글을 AI로 읽어** "광고 효과가 진짜 날 채널"만 골라내는 도구

![screenshot](docs/screenshot.png)

**🕹️ 라이브 데모: https://micro-influencer-quality-scout-jueqe7ywdks3vl3recauhz.streamlit.app**

> 설치 없이 바로 사용해보세요. 디자인만 구경하려면 [데모 모드](https://micro-influencer-quality-scout-jueqe7ywdks3vl3recauhz.streamlit.app/?demo=1)로 (API 키 불필요)

---

## 왜 만들었나요?

인플루언서 마케팅에서 구독자 수는 거짓말을 합니다. 구독자 10만 채널보다 1만 채널이 더 잘 파는 경우가 흔하죠. 진짜 신호는 **댓글**에 있습니다 — "어디서 사요?", "링크 주세요" 같은 댓글이 달리는 채널이 전환을 만듭니다.

이 도구는 그 댓글을 AI(Gemini)가 대신 읽고, 채널마다 **전환 가능성 점수(0~100)**를 매겨 랭킹합니다.

## 누구를 위한 도구인가요?

- 협찬할 유튜버를 찾는 **소규모 브랜드 / 쇼핑몰 운영자**
- 클라이언트에게 인플루언서 리스트를 제안해야 하는 **마케터**
- 내 채널의 댓글 품질이 궁금한 **크리에이터**

## 어떻게 작동하나요?

```
키워드 입력 → 유튜브 검색 (채널 10개) → 각 채널의 최신 영상 댓글 50개 수집
→ Gemini가 분석 (품질·스팸·구매의향·주제적합도) → 점수 계산 → 랭킹 카드
```

각 채널은 게임 스테이터스 화면처럼 **오각형 차트 + S~D 등급**으로 표시되고, 해석을 대신해주는 **한 줄 평**이 붙습니다:

| 능력치 | 의미 |
|---|---|
| 댓글품질 | 댓글이 진짜 대화인지, 영혼 없는 이모지인지 |
| 참여도 | 조회수 대비 좋아요+댓글 비율 |
| 주제적합 | 검색 키워드와 채널 주제가 맞는지 |
| 구매의향 | "어디서 사요?" 류 댓글의 비율 |
| 클린도 | 스팸·봇 댓글이 없는 정도 |

채널명을 클릭하면 해당 유튜브 채널이 새 탭으로 열립니다.

## 🚀 사용해보기 (무료)

앱은 **여러분 본인의 무료 API 키**로 동작합니다. 키는 서버에 저장되지 않습니다.

1. 앱 접속 후 **🔑 API 연동** 버튼 클릭
2. 안내에 따라 키 2개 발급 (둘 다 무료, 카드 등록 불필요):
   - **YouTube API 키**: [Google Cloud Console](https://console.cloud.google.com) → 프로젝트 생성 → `YouTube Data API v3` 활성화 → API 키 발급
   - **Gemini API 키**: [Google AI Studio](https://aistudio.google.com/apikey) → API 키 만들기 (클릭 한 번)
3. 키워드 입력 → **분석 시작**

> 무료 한도: 하루 약 25회 검색 (YouTube quota 10,000유닛/일, Gemini 250요청/일 기준)

## 💻 로컬에서 실행하기

```bash
git clone https://github.com/<your-username>/micro-influencer-quality-scout.git
cd micro-influencer-quality-scout

# uv 사용 시 (권장)
uv venv venv --python 3.12
uv pip install -r requirements.txt --python venv/Scripts/python.exe

# 또는 일반 pip
python -m venv venv
venv\Scripts\pip install -r requirements.txt   # Windows
# source venv/bin/activate && pip install -r requirements.txt  # macOS/Linux

# 실행
venv\Scripts\python.exe -m streamlit run app.py
```

Windows에서는 `실행하기.bat` 더블클릭으로도 실행됩니다.

API 키는 앱 안의 **🔑 API 연동** 버튼으로 입력하거나, 프로젝트 루트에 `.env` 파일을 만들어 넣을 수 있습니다:

```
YOUTUBE_API_KEY=발급받은키
GEMINI_API_KEY=발급받은키
```

디자인만 구경하려면 주소 뒤에 `?demo=1`을 붙이세요 (API 키 불필요).

## 점수 계산 방식

```
conversion_score = 댓글품질 × 0.5 + 참여율점수 × 0.3 + 주제적합도 × 0.2 − 스팸비율 × 30
```

- 참여율점수: `(좋아요+댓글수)/조회수`를 0~100으로 정규화 (5% 이상 = 만점)
- 모든 분석 결과는 로컬 SQLite(`scout.db`)에 저장됩니다

## 기술 스택

Python · Streamlit · SQLite · YouTube Data API v3 · Google Gemini (`gemini-2.5-flash`)

## 라이선스

[MIT](LICENSE)
