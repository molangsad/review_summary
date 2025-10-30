import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from datetime import datetime
from math import radians, sin, cos, atan2, sqrt
import DB_craw
import sqlite3
from folium.plugins import MarkerCluster
import html
import ast

# ---------------------- 기본 설정 ----------------------
st.set_page_config(
    page_title="PickPlace",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PRIMARY = "#FF6B35"
SECONDARY = "#FFB366"
ACCENT = "#FFF3E0"
WARM = "#FFF8F0"

JEONGJA_LAT, JEONGJA_LON = 37.3670, 127.1080

def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlmb = radians(lon2 - lon1)
    a = sin(dphi/2)**2 + cos(phi1)*cos(phi2)*sin(dlmb/2)**2
    return 2 * R * atan2(sqrt(a), sqrt(1-a))
# ------------------------------------------------------------------------
# CSS (상단: 템플릿 확장)
st.markdown(
    f"""
    <style>
    html, body, [class*="css"] {{
      font-family: Inter, Pretendard, -apple-system, BlinkMacSystemFont,
        "Segoe UI", Roboto, Oxygen, Ubuntu, Cantarell, "Helvetica Neue",
        "Noto Sans KR", "Malgun Gothic", sans-serif;
      background: {WARM};
    }}
    .block-container {{ max-width: 1200px; margin: 0 auto; padding: 0 12px; }}
    .topnav {{ background:#fff; border-bottom:1px solid #ffd9b6; position: sticky; top: 0; z-index: 999; box-shadow:0 1px 3px rgba(0,0,0,0.05); }}
    .navwrap {{ max-width:1200px; margin:0 auto; display:flex; align-items:center; justify-content:space-between; padding:12px 6px; }}
    .brand {{ display:flex; align-items:center; gap:8px; font-weight:700; font-size:20px; color:#1f2937; }}
    .brand .dot {{ width:36px; height:36px; background:{PRIMARY}; border-radius:8px; display:flex; align-items:center; justify-content:center; color:white; font-size:18px; }}
    .links a {{ color:#4b5563; text-decoration:none; margin:0 12px; font-weight:500; }}
    .links a:hover {{ color:{PRIMARY}; }}
    .top-icons {{ display:flex; align-items:center; gap:16px; color:#4b5563; font-size:20px; }}
    .top-icons span:hover {{ color:{PRIMARY}; cursor:pointer; }}
    .hero {{ background: linear-gradient(90deg, {PRIMARY} 0%, {SECONDARY} 100%); color:white; padding:32px; border-radius:16px; margin-top:16px; text-align:left; }}
    .pill-btn > button {{ border-radius: 999px !important; border: 1px solid #ffd9b6 !important; background: {ACCENT} !important; color: {PRIMARY} !important; padding: 6px 14px !important; font-size: 12px !important; }}
    .keyword-row > div[data-testid="column"] {{ padding-left: 4px !important; padding-right: 4px !important; }}
    .row-title {{ display:flex; align-items:center; justify-content:space-between; margin:32px 0 16px; }}
    .card {{ border:1px solid #f3f4f6; border-radius:16px; overflow:hidden; background:#fff; box-shadow:0 4px 12px rgba(0,0,0,.05); margin-bottom:24px; }}
    .card-body {{ padding:16px; }}
    .card-body h4 {{ margin:0 0 4px 0; font-size:18px; font-weight:600; color:#1f2937; }}
    .card-body .category {{ color:#6b7280; font-size:14px; margin-bottom:6px; }}
    .stars {{ color:#fbbf24; font-size:14px; margin-bottom:4px; }}
    .rating-info {{ font-size:14px; color:#6b7280; margin-bottom:6px; }}
    .distance-info {{ font-size:12px; color:#6b7280; margin-bottom:8px; }}
    .cta-btn {{ display:inline-block; background:{PRIMARY}; color:white; padding:8px 16px; border-radius:8px; font-size:14px; font-weight:500; text-decoration:none; }}
    .cta-btn:hover {{ background:{SECONDARY}; }}
    .mapbox {{ border:1px solid #f3f4f6; border-radius:16px; padding:16px; background:#fff; box-shadow:0 4px 12px rgba(0,0,0,.05); }}
    .footer {{ border-top:1px solid #f3f4f6; color:#6b7280; font-size:14px; padding-top:24px; margin-top:48px; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------- 상단 네비 ----------------------
st.markdown(f'''
<div class="topnav">
  <div class="navwrap">
    <div class="brand"><span class="dot">📍</span><span>PickPlace</span></div>
    <div class="links">
      <a href="#">홈</a>
      <a href="#">리뷰 분석</a>
      <a href="#">저장된 장소</a>
      <a href="#">내 프로필</a>
    </div>
    <div class="top-icons">
      <span>🔔</span>
      <span>👤</span>
    </div>
  </div>
</div>
''', unsafe_allow_html=True)

# ---------------------- 히어로 ----------------------
st.markdown(f'''
<div class="hero">
  <h3 style="margin:0 0 8px 0; font-size:28px;">안녕하세요, 김민지님</h3>
  <p style="font-size:18px; opacity:0.9;">오늘은 어떤 맛집을 찾고 계신가요?</p>
</div>
''', unsafe_allow_html=True)

# ---------------------- 검색 폼 + 추천 키워드 ----------------------
if "search_kw" not in st.session_state:
    st.session_state["search_kw"] = ""
if "kw_input" not in st.session_state:
    st.session_state["kw_input"] = st.session_state["search_kw"]
if "do_search" not in st.session_state:
    st.session_state["do_search"] = False

# Enter 시 검색 실행용 콜백
def _apply_kw():
    st.session_state["search_kw"] = st.session_state["kw_input"].strip()
    st.session_state["do_search"] = True
    st.rerun()

# 입력칸 + 버튼을 한 줄에
c1, c2, c3 = st.columns([8, 1.4, 0.6])  # 마지막 여백용
with c1:
    st.text_input(
        " ",
        key="kw_input",
        placeholder="지역, 음식 종류, 식당명으로 검색해보세요",
        label_visibility="collapsed",
        on_change=_apply_kw,  # ⬅️ Enter(또는 포커스 아웃) 시 바로 검색
    )
with c2:
    if st.button("🔎 검색", use_container_width=True):
        _apply_kw()

# 추천 키워드 pill (버튼 클릭 시 즉시 검색)
suggested_keywords = ["고기", "카페", "파스타", "라멘"]
st.markdown('<div class="keyword-row">', unsafe_allow_html=True)
pill_cols = st.columns(len(suggested_keywords))
for i, kw in enumerate(suggested_keywords):
    with pill_cols[i]:
        st.markdown('<div class="pill-btn">', unsafe_allow_html=True)
        if st.button(kw, use_container_width=True):
            st.session_state["kw_input"] = kw
            _apply_kw()
        st.markdown('</div>', unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

search_kw = st.session_state["search_kw"]

st.markdown("""
<style>
div.stTextInput > div > div > input {
  border-top-right-radius: 0 !important;
  border-bottom-right-radius: 0 !important;
}
div[data-testid="stHorizontalBlock"] .stButton > button[kind="secondary"] {
  border-top-left-radius: 0 !important;
  border-bottom-left-radius: 0 !important;
  height: 38px;
  margin-top: 2px;
}
</style>
""", unsafe_allow_html=True)

# ---------------------- 백엔드 호출 캐시 ----------------------
@st.cache_data(show_spinner=False, ttl=3600)
def fetch_results_and_summaries(keyword: str):
    if not keyword:
        return {}, {}
    results = DB_craw.run_keyword_flow(keyword, stale_days=7, per_source_limit=None)
    # summaries = fm.summarize_store_with_rating(
    #     results,
    #     model_name="gpt-4o-mini",
    #     max_reviews_per_store=60
    # )
    return results

if search_kw:
    with st.spinner("AI가 맞춤 추천중입니다..."):
        results = fetch_results_and_summaries(search_kw)
else:
    results= {}

# ---------------------- 표시용 데이터프레임 구성 ----------------------
categories = {
    "서울감자탕 정자1지점": "한식",
    "미방 정자점": "양고기",
    "혼다모빌리티 카페 더고": "카페",
    "블루샹하이": "중식",
    "지유가오카브레드 정자점": "베이커리",
    "평가옥 분당점": "냉면",
    "돈멜": "고기"
}

rows = []
for store_name, info in results.items():
    lat = float(info["lat"])
    lng = float(info["lng"])

    addr = info["address"]
    imgs = info["store_image"]
    kakao_cnt  = len(info["kakao"]["reviews"])
    google_cnt = len(info["google"]["reviews"])
    naver_cnt  = len(info["naver"]["reviews"])
    review_count = kakao_cnt + google_cnt + naver_cnt

    if lat and lng:
        distance_m = haversine_m(JEONGJA_LAT, JEONGJA_LON, lat, lng)
        walk_min   = int(round(distance_m / 80))
    else:
        distance_m, walk_min = None, None
    # 랭체인 연결 후 값 연결
    # rating = safe_get(results, store, "rating", default=None)
    # pros = safe_get(results, store, "pros", default=[])
    # cons = safe_get(results, store, "cons", default=[])

    rows.append({
        "name": store_name,
        "category": categories.get(store_name, "알 수 없음"),
        "lat": lat,
        "lon": lng,
        "store_address": addr,
        "store_image": imgs,
        "review_count": review_count,
        # "rating": rating if isinstance(rating, (int, float)) else None,
        # "pros": pros,
        # "cons": cons,
        "distance_m": distance_m,
        "walk_min": walk_min,
    })

columns = [
    "name", "category", "lat", "lon", "store_address",
    "store_image", "review_count", "distance_m", "walk_min"
]  # rows.append에서 사용하는 모든 키 나열 (rating 등 주석된 부분은 필요시 추가)
data = pd.DataFrame(rows, columns=columns)

# ---------------------- 검색 필터 ----------------------
def match_kw(row, kw: str):
    if not kw:
        return True
    key = kw.lower().strip()
    return (
        key in str(row["name"]).lower()
        or key in str(row["category"]).lower()
        or key in str(row.get("store_address", "")).lower()
    )

filtered = data[data.apply(lambda r: match_kw(r, search_kw), axis=1)].reset_index(drop=True) if not data.empty else data
# ---------------------- 별점 표기 ----------------------
def make_star_html(value):
    if not isinstance(value, (int, float)):
        value = 4.2  # 기본값
    value = max(0.0, min(5.0, float(value)))
    full = int(value)
    half = 1 if value - full >= 0.5 else 0
    empty = 5 - full - half
    return "★"*full + ("☆" if half else "") + "☆"*empty, f"{value:.1f}"

# ---------------------- 검색 결과 카드 ----------------------
if st.session_state.get("do_search", False) and not filtered.empty:
    st.markdown('<div class="row-title"><h3>검색 결과</h3></div>', unsafe_allow_html=True)
    n_cols = 3
    rows_n = (len(filtered) + n_cols - 1) // n_cols
    for i in range(rows_n):
        cols = st.columns(n_cols)
        for j in range(n_cols):
            idx = i * n_cols + j
            if idx >= len(filtered):
                continue
            r = filtered.iloc[idx]
            star_html, rating_str = make_star_html(r.get("rating"))
            dist_text = (
                f"📍 직선 {int(r['distance_m'])}m · 도보 {int(r['walk_min'])}분"
                if pd.notnull(r.get("distance_m")) and pd.notnull(r.get("walk_min"))
                else "📍 위치 정보 없음"
            )
            with cols[j]:
                st.markdown('<div class="card">', unsafe_allow_html=True)
                st.markdown(f"""
                <div class="card-body">
                  <h4>{r['name']}</h4>
                  <div class="category">{r['category']}</div>
                  <div class="stars">{star_html}</div>
                  <div class="rating-info">{rating_str} ({int(r['review_count'])}개 리뷰)</div>
                  <div class="distance-info">{dist_text}</div>
                  <a class="cta-btn" href="#">상세보기</a>
                </div>
                """, unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
elif st.session_state.get("do_search", False) and not results:
    st.info("검색 결과가 없습니다. 키워드를 바꿔보세요.")
# ---------------------- 크롤링 원본 데이터 출력 ----------------------
# st.markdown('<div class="row-title"><h3>📑 크롤링 원본 데이터</h3></div>', unsafe_allow_html=True)

if search_kw and results:
    for store, info in results.items():
        st.subheader(f"🏪 {store}")
        st.write(f"📍 주소: {info.get('address', '주소 없음')}")
        # st.write(f"위도: {info.get('lat')}, 경도: {info.get('lng')}")

        # 📸 이미지 출력 (최대 3장만)
        images = info.get("store_image", [])
        if images:
            st.image(images[:3], width=200, caption=[f"{store} 이미지 {i+1}" for i in range(len(images[:3]))])
        else:
            st.write("이미지가 없습니다.")

        # 🔎 플랫폼별 리뷰 수
        kakao_reviews = info.get("kakao", {}).get("reviews", [])
        google_reviews = info.get("google", {}).get("reviews", [])
        naver_reviews = info.get("naver", {}).get("reviews", [])

        st.write(f"🟠 카카오 리뷰 {len(kakao_reviews)}개")
        st.write(f"🔵 구글 리뷰 {len(google_reviews)}개")
        st.write(f"🟢 네이버 리뷰 {len(naver_reviews)}개")

        # # 📌 실제 리뷰 샘플 (앞 3개만 미리보기)
        # if kakao_reviews:
        #     st.markdown("**카카오 리뷰 (샘플)**")
        #     for r in kakao_reviews[:3]:
        #         st.write("-", r)
        # if google_reviews:
        #     st.markdown("**구글 리뷰 (샘플)**")
        #     for r in google_reviews[:3]:
        #         st.write("-", r)
        # if naver_reviews:
        #     st.markdown("**네이버 리뷰 (샘플)**")
        #     for r in naver_reviews[:3]:
        #         st.write("-", r)

        # # ⭐ 요약된 정보 출력 (summaries에서 가져오기)
        # summary = summaries.get(store, {})
        # if summary:
        #     st.markdown("**✨ AI 요약 정보**")
        #     st.write(f"평점: {summary.get('rating', 'N/A')}")
        #     st.write("장점:", ", ".join(summary.get("pros", [])) or "없음")
        #     st.write("단점:", ", ".join(summary.get("cons", [])) or "없음")
        #
        # st.markdown("---")

# ---------------------- DB 값 출력 ----------------------
# if search_kw and results:
#     st.markdown('<div class="row-title"><h3>💾 DB 저장된 데이터</h3></div>', unsafe_allow_html=True)
#
#     conn = sqlite3.connect("reviews.db")
#     conn.row_factory = sqlite3.Row
#     cur = conn.cursor()
#
#     for store_name in results.keys():
#         st.subheader(f"🏪 {store_name} (DB 조회)")

        # # 1) 매장 기본정보 가져오기
        # cur.execute("""
        #     SELECT store_name, address, lat, lng, img1, img2, img3
        #     FROM stores
        #     WHERE store_name = ?
        #     ORDER BY updated_at DESC
        #     LIMIT 1
        # """, (store_name,))
        # row_store = cur.fetchone()
        #
        # if row_store:
        #     images = [x for x in (row_store["img1"], row_store["img2"], row_store["img3"]) if x]
        #     st.write(f"📍 주소: {row_store['address']}")
        #     st.write(f"위도: {row_store['lat']}, 경도: {row_store['lng']}")
        #     if images:
        #         st.image(images, width=200)
        #
        # # 2) 리뷰 불러오기
        # cur.execute("""
        #     SELECT r.review
        #     FROM reviews r
        #     JOIN stores s ON r.store_id = s.id
        #     WHERE s.store_name = ?
        #     ORDER BY r.last_seen DESC
        #     LIMIT 5
        # """, (store_name,))
        # rows_reviews = cur.fetchall()
        #
        # if rows_reviews:
        #     st.markdown("**📝 최근 리뷰**")
        #     for r in rows_reviews:
        #         st.write("-", r["review"])
        # else:
        #     st.write("리뷰가 없습니다.")
        #
        # st.markdown("---")

    # conn.close()

# ---------------------- AI 추천 맛집 (예시) ----------------------
st.markdown('<div class="row-title"><h3>AI 추천 맛집</h3></div>', unsafe_allow_html=True)

shop_images = {
    "돈멜": [
        "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F38fb78d1dce1a92e40cd562a2646fa8238871a5b%3Foriginal",
        "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F6aefcbd8d7fa56cf00a1ea16d67137c4cded91cb%3Foriginal",
        "https://img1.kakaocdn.net/cthumb/local/C264x196.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F5b4f1f0afd150549ba1b8fec669381eaab6bf56b%3Foriginal"
    ],
    "미방 정자점": [
        "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F7b111b8f7f2814c587c78525e4177e0f4b44cd35%3Foriginal",
        "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2Fbd05b27c94d5dc70e5d6cc3d2906d5a65db2b5b3%3Foriginal",
        "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F94187112314d95ab1f2ab4a777d23c070081ebdb%3Foriginal"
    ]
}

cols = st.columns(2)
for idx, (shop, imgs) in enumerate(shop_images.items()):
    with cols[idx]:
        st.markdown('<div class="card">', unsafe_allow_html=True)

        # 이미지 3장 가로 배치
        img_html = "".join([
            f'<img src="{u}" style="width:32%; height:120px; object-fit:cover; border-radius:8px; margin-right:2px;">'
            for u in imgs
        ])

        st.markdown(f"""
        <div class="card-body">
          <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
            <h4>{shop}</h4>
            <div class="meta" style="background:#fff;padding:6px 8px;border-radius:8px;border:1px solid #eee;">리뷰 120개</div>
          </div>
          <div style="margin-bottom:8px;">{img_html}</div>
          <div class="meta">🍽 카테고리</div>
          <div class="stars">⭐⭐⭐⭐☆</div>
          <div class="meta" style="margin:8px 0 6px;">직선 250m · 도보 3분</div>
          <div class="meta">📍 정자역 근처</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)

# ---------------------- 지도 ----------------------
st.markdown('<div class="row-title"><h3>🗺 지도에서 보기</h3></div>', unsafe_allow_html=True)

m = folium.Map(location=[JEONGJA_LAT, JEONGJA_LON], zoom_start=15)

df = filtered if not filtered.empty else data

# 숫자형 변환 + 좌표 없는 행 제거
for c in ["lat", "lon"]:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
pts = df.dropna(subset=["lat", "lon"])

def first_image(x):
    # 리스트 그대로 들어온 경우
    if isinstance(x, list) and x:
        return x[0]
    # 문자열로 저장된 "['url1', 'url2']" 형태 처리
    if isinstance(x, str):
        try:
            v = ast.literal_eval(x)
            if isinstance(v, list) and v:
                return v[0]
        except Exception:
            pass
        # 그냥 단일 URL 문자열일 수도 있음
        if x.strip().startswith("http"):
            return x.strip()
    return None


# 지도 중심: 검색결과 평균
if not pts.empty:
    center_lat = float(pts["lat"].mean())
    center_lon = float(pts["lon"].mean())
    m = folium.Map(location=[center_lat, center_lon], zoom_start=15)
else:
    m = folium.Map(location=[JEONGJA_LAT, JEONGJA_LON], zoom_start=15)

cluster = MarkerCluster().add_to(m)

# 3) 마커 + 팝업 HTML
for _, r in pts.iterrows():
    name = r.get("name", "")
    address = r.get("store_address", "")
    shop_reviews = int(r.get("review_count") or 0)

    # 거리/도보 표기
    dist_txt = None
    d, w = r.get("distance_m"), r.get("walk_min")
    if pd.notnull(d) and pd.notnull(w):
        try:
            dist_txt = f"직선 {int(d)}m · 도보 {int(w)}분"
        except Exception:
            dist_txt = None

    # 이미지 1장 (있으면)
    img_url = first_image(r.get("store_image"))

    # 팝업 HTML 조합 (필드가 있으면만 렌더)
    parts = [
        f'<h4 style="margin:0; font-size:15px;">{html.escape(str(name))}</h4>',
        f'<div style="font-size:12px; color:#666; margin-bottom:4px;">리뷰 {shop_reviews}개</div>',
        f'<div style="font-size:12px; color:#333; margin-bottom:4px;">📍 {html.escape(str(address))}</div>'
    ]
    if dist_txt:
        parts.append(f'<div style="font-size:12px; color:#333; margin-bottom:4px;">{dist_txt}</div>')
    if img_url:
        parts.append(
            f'<img src="{img_url}" style="width:100%; height:120px; object-fit:cover; border-radius:8px; margin-bottom:6px;" />')

    popup_html = f'<div style="width:260px; font-family:Arial, sans-serif;">' + "".join(parts) + "</div>"

    folium.Marker(
        location=[float(r["lat"]), float(r["lon"])],  # ✅ [위도, 경도] 순서
        popup=folium.Popup(popup_html, max_width=300),
        tooltip=name
    ).add_to(cluster)

# 4) 결과 영역으로 자동 줌
if not pts.empty:
    m.fit_bounds(
        [[pts["lat"].min(), pts["lon"].min()], [pts["lat"].max(), pts["lon"].max()]],
        padding=(20, 20)
    )

st_folium(m, width=800, height=500)

# ---------------------- 푸터 ----------------------
st.markdown(f"""
<div class="footer">
  <p>© {datetime.now().year} PickPlace. All rights reserved.</p>
</div>
""", unsafe_allow_html=True)