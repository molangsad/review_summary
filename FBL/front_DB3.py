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
from urllib.parse import quote
import os, dotenv
# ---------------------- 기본 설정 ----------------------
dotenv.load_dotenv()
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

#도보 시간 계산 함수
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
      font-family: Pretendard, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen, Ubuntu, Cantarell, "Helvetica Neue", "Noto Sans KR", "Malgun Gothic", sans-serif;
    }}
    .topnav {{ position: sticky; top: 0; z-index: 999; background:#fff; border-bottom:1px solid #eee; }}
    .navwrap {{ max-width:1200px; margin:0 auto; padding:10px 6px; display:flex; align-items:center; justify-content:space-between; }}
    .brand {{ display:flex; gap:8px; align-items:center; font-weight:800; }}
    .brand .dot {{ width:10px; height:10px; background:{PRIMARY}; border-radius:50%; display:inline-block; }}
    .links a {{ color:#374151; text-decoration:none; margin:0 14px; font-weight:600; }}
    .links a:hover {{ color:{PRIMARY}; }}
    .hero {{ background: linear-gradient(180deg, {PRIMARY} 0%, #ff9559 100%); color:white; padding:26px; border-radius:14px; }}
    .searchpill {{ display:inline-block; padding:4px 10px; border-radius:999px; background:#fff6f2; color:#ef6b2a; font-size:12px; margin-right:6px; border:1px solid #ffe0d2; }}
    .row-title {{ display:flex; align-items:center; justify-content:space-between; margin:18px 0 10px; }}
    .card {{ border:1px solid #eee; border-radius:14px; overflow:hidden; background:#fff; box-shadow:0 4px 14px rgba(17,24,39,.06); }}
    .card-body {{ padding:14px; }}
    .meta {{ color:#6b7280; font-size:12px; }}
    .tag {{ display:inline-block; background:#f3f4f6; color:#374151; font-size:11px; padding:3px 8px; border-radius:999px; margin-right:6px; margin-bottom:6px; border:1px solid #e5e7eb; }}
    .mapbox {{ border:1px solid #eee; border-radius:14px; padding:10px; background:#fff; }}
    .footer {{ border-top:1px solid #eee; color:#6b7280; font-size:13px; padding-top:18px; }}
    </style>
    """,
    unsafe_allow_html=True,
)
# 나중에 기능 구현후 넣기 브랜드와 탑아이콘 사이
#    <div class="links">
#       <a href="#">홈</a>
#       <a href="#">리뷰 분석</a>
#       <a href="#">저장된 장소</a>
#       <a href="#">내 프로필</a>
#     </div>
# ---------------------- 상단 네비 -------------
st.markdown(f'''
<div class="topnav">
  <div class="navwrap">
    <div class="brand"><span class="dot">📍</span><span>PickPlace</span></div>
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

# 쿼리파라미터 처리
qp = st.query_params
if "kw" in qp:
    v = qp["kw"]
    st.session_state["kw_input"] = v
    st.session_state["search_kw"] = v
    st.session_state["do_search"] = True

def _apply_kw():
    st.session_state["search_kw"] = st.session_state["kw_input"].strip()
    st.session_state["do_search"] = True
    st.rerun()

def _apply_tag(tag_text: str):
    st.session_state["kw_input"] = tag_text
    st.session_state["search_kw"] = tag_text
    st.session_state["do_search"] = True
    st.rerun()

def chunk(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i:i+n]

# 입력칸 + 버튼
c1, c2 = st.columns([8.6, 1.4])
with c1:
    st.text_input(
        " ",
        key="kw_input",
        placeholder="지역, 음식 종류, 식당명으로 검색해보세요",
        label_visibility="collapsed",
        on_change=_apply_kw,
    )
with c2:
    if st.button("🔎 검색", type="primary", use_container_width=True):
        _apply_kw()
#검색 버튼 CSS
st.markdown(f"""
<style>
.stButton > button[kind="primary"] {{
  background: #FDF6EC !important;
  color: {PRIMARY} !important;
  border: 1px solid {PRIMARY} !important;
  border-radius: 10px;
  padding: 10px 14px;
  font-weight: 700;
  letter-spacing: .2px;
  box-shadow: 0 4px 12px rgba(255,107,53,.18);
  transition: transform .05s ease, box-shadow .15s ease, filter .15s ease;
}}

.stButton > button[kind="primary"]:hover {{
  filter: brightness(1.02);
  box-shadow: 0 6px 18px rgba(255,107,53,.25);
  transform: translateY(-1px);
}}

.stButton > button[kind="primary"]:active {{
  transform: translateY(0);
  filter: brightness(.98);
}}

.stButton > button[kind="primary"]:focus {{
  outline: none;
  box-shadow: 0 0 0 3px rgba(255,107,53,.25), 0 4px 12px rgba(255,107,53,.18);
}}

.stButton > button[kind="primary"]:disabled {{
  opacity: .6;
  cursor: not-allowed;
}}
</style>
""", unsafe_allow_html=True)

TAGS = [
    "삼겹살","치킨","족발","국밥","파스타","피자","햄버거","초밥",
    "돈카츠","라멘","덮밥","중식","마라탕","쌀국수","카페","디저트"
]

st.markdown('<div class="row-title"><h3>🎯 추천 키워드</h3></div>', unsafe_allow_html=True)

for row in chunk(TAGS, 8):
    st.markdown('<div class="pill-row">', unsafe_allow_html=True)  # ← 이 컨테이너 안만 pill 스타일
    cols = st.columns(len(row), gap="small")
    for col, raw_kw in zip(cols, row):
        with col:
            kw = raw_kw                # ✅ UI/검색용은 # 제거
            st.button(
                kw,                                  # 버튼에 표시될 텍스트(해시는 CSS로 붙임)
                key=f"pill_{kw}",
                type="secondary",
                use_container_width=True,
                on_click=_apply_tag,
                args=(f"{kw}",)                 # ✅ 검색어에도 # 없음
            )
    st.markdown('</div>', unsafe_allow_html=True)
# 태그 버튼 CSS
st.markdown(f"""
<style>
:root {{ --primary: {PRIMARY}; }}
.stButton > button[kind="secondary"] {{
  display: inline-block;
  padding: 5px 10px;
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  color: {PRIMARY} !important;
  background: #FDF6EC;
  border: 1px solid #FF6B35;
  border-radius: 999px;
  box-shadow: none;
  min-height: 26px;
  cursor: pointer;
  text-align: center;
  transition: transform .06s ease, box-shadow .15s ease, border-color .15s ease, background .15s ease;
}}
.stButton > button[kind="secondary"]:hover {{
  background: #FFF6EF;
  border-color: {PRIMARY};
  box-shadow: 0 4px 14px rgba(0,0,0,0.06);
  transform: translateY(-1px);
}}
.stButton > button[kind="secondary"]:focus {{
  outline: none;
  box-shadow: 0 0 0 3px rgba(255,107,53,0.20);
}}
</style>
""", unsafe_allow_html=True)

search_kw = st.session_state["search_kw"]
# ---------------------- 백엔드 호출 캐시 ----------------------
@st.cache_data(show_spinner=False, ttl=3600)
def fetch_results_and_summaries(keyword: str):
    if not keyword:
        return {}, {}
    results = DB_craw.run_keyword_flow(keyword, stale_days=7, per_source_limit=None)
    summaries = DB_craw.summarize_store_with_rating(
        results=results,  # 앞 단계 산출물
        model_name="llama3.1:8B",
        max_reviews_per_store=60,
        max_workers=6,
        temperature=0.2,  # 일관된 출력
        base_url=os.getenv("OLLAMA_REMOTE_HOST"),
        # base_url=os.getenv("OLLAMA_HOST"),
        # base_url=os.getenv("OLLAMA_LOCAL_HOST"),
    )
    return results, summaries

if search_kw:
    with st.spinner("검색 결과를 AI가 평가 중입니다..."):
        results, summaries = fetch_results_and_summaries(search_kw)
else:
    results = {}
    summaries = {}

#데이터 프레임 생성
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

    one_liner = summaries[store_name]["one_liner"]
    rating = summaries[store_name]["rating"]
    complain = summaries[store_name]["complain"]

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
        "lat": lat,
        "lon": lng,
        "store_address": addr,
        "store_image": imgs,
        "review_count": review_count,
        "oneliner": one_liner,
        "rating": rating,
        "complain": complain,
        "distance_m": distance_m,
        "walk_min": walk_min,
    })

columns = [
    "name", "lat", "lon", "store_address",
    "store_image", "review_count", "oneliner", "rating", "complain", "distance_m", "walk_min"
]
data = pd.DataFrame(rows, columns=columns)

# ---------------------- 별점 표기 ----------------------
def make_star_html(value):
    if not isinstance(value, (int, float)):
        value = 4.2  # 기본값
    value = max(0.0, min(5.0, float(value)))
    full = int(value)
    half = 1 if value - full >= 0.5 else 0
    empty = 5 - full - half
    return "★"*full + ("☆" if half else "") + "☆"*empty, f"{value:.1f}"
#예외처리
if not search_kw:
    st.info("검색어를 입력해 주세요.")

#결과 카드
if st.session_state.get("do_search", False):

    st.markdown('<div class="row-title"><h3>검색 결과</h3></div>', unsafe_allow_html=True)

    # 유틸: 이미지 3장 확보
    def take_three_images(x):
        if isinstance(x, list):
            imgs = x[:3]
        elif isinstance(x, str):
            try:
                v = ast.literal_eval(x)
                imgs = v[:3] if isinstance(v, list) else ([x] if x.strip().startswith("http") else [])
            except Exception:
                imgs = [x] if x.strip().startswith("http") else []
        else:
            imgs = []
        while len(imgs) < 3:
            imgs.append(None)
        return imgs[:3]

    n_cols = 2  # 필요하면 3/4로 변경
    rows_n = (len(data) + n_cols - 1) // n_cols
    for i in range(rows_n):
        cols = st.columns(n_cols)
        for j in range(n_cols):
            idx = i * n_cols + j
            if idx >= len(data):
                continue

            r = data.iloc[idx]
            name = r.get("name", "")
            rcnt = int(r.get("review_count") or 0)
            addr = r.get("store_address", "주소 정보 없음")
            one_liner = r.get("oneliner") or "요약이 아직 없어요."
            rating_value = r.get("rating") if pd.notnull(r.get("rating")) else 4.2
            complain_raw = r.get("complain")

            if isinstance(complain_raw, list):
                complain_list = complain_raw
            elif isinstance(complain_raw, str):
                try:
                    import ast

                    v = ast.literal_eval(complain_raw)
                    complain_list = v if isinstance(v, list) else [complain_raw]
                except Exception:
                    complain_list = [complain_raw]
            else:
                complain_list = []

            star_html, rating_str = make_star_html(rating_value)

            if complain_list:
                complain_html = "<ul style='margin:6px 0 0 18px; padding:0; font-size:12px; color:#444;'>" + \
                                "".join(f"<li>{html.escape(str(c))}</li>" for c in complain_list[:3]) + \
                                "</ul>"
            else:
                complain_html = "<div class='meta' style='margin-top:4px;'>불만사항 없음</div>"

            # 거리/도보
            d, w = r.get("distance_m"), r.get("walk_min")
            if pd.notnull(d) and pd.notnull(w):
                try:
                    dist_text = f"직선 {int(d)}m · 도보 {int(w)}분"
                except Exception:
                    dist_text = "위치 정보 없음"
            else:
                dist_text = "위치 정보 없음"

            # 이미지 3장
            rep, sub1, sub2 = take_three_images(r.get("store_image"))

            with cols[j]:
                st.markdown('<div class="card">', unsafe_allow_html=True)

                # 대표 1 + 보조 2 (B 레이아웃)
                img_html_parts = ['<div style="display:flex; gap:6px; padding:8px;">']
                left = f'''
                    <div style="flex:2;">
                      {f'<img src="{rep}" alt="대표이미지" style="width:100%; height:200px; object-fit:cover; border-radius:6px;">' if rep else ''}
                    </div>'''
                right = f'''
                    <div style="flex:1; display:flex; flex-direction:column; gap:6px;">
                      {f'<img src="{sub1}" alt="보조1" style="width:100%; height:97px; object-fit:cover; border-radius:6px;">' if sub1 else '<div style="width:100%; height:97px;"></div>'}
                      {f'<img src="{sub2}" alt="보조2" style="width:100%; height:97px; object-fit:cover; border-radius:6px;">' if sub2 else '<div style="width:100%; height:97px;"></div>'}
                    </div>'''
                img_html_parts += [left, right, '</div>']
                st.markdown("".join(img_html_parts), unsafe_allow_html=True)

                # 본문
                st.markdown(f"""
                <div class="card-body">
                  <div class="meta" style="float:right;background:#fff;padding:6px 8px;
                       border-radius:8px;border:1px solid #eee;">리뷰 {rcnt}개</div>

                  <h4>{name}</h4>

                  <div class="stars" style="margin:4px 0;">{star_html}</div>
                  <div class="rating-info meta" style="margin-bottom:6px;">평점 {rating_str}</div>

                  <div style="font-size:12px; color:#333; background:#f9f9f9; padding:8px; border-radius:6px; margin:6px 0;">
                     “{html.escape(one_liner)}”
                  </div>

                  <div class="meta" style="margin:8px 0 6px;">
                     <span>📍 {dist_text}</span>
                  </div>
                  <div class="meta" style="margin-top:2px;">📍 {addr}</div>

                  <div style="margin-top:8px;">
                    <div class="meta" style="margin-bottom:4px;">불만사항</div>
                    {complain_html}
                  </div>
                </div>
                """, unsafe_allow_html=True)
# ---------------------- AI 추천 맛집 (예시) ----------------------
# st.markdown('<div class="row-title"><h3>AI 추천 맛집</h3></div>', unsafe_allow_html=True)
#
# shop_images = {
#     "돈멜": [
#         "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F38fb78d1dce1a92e40cd562a2646fa8238871a5b%3Foriginal",
#         "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F6aefcbd8d7fa56cf00a1ea16d67137c4cded91cb%3Foriginal",
#         "https://img1.kakaocdn.net/cthumb/local/C264x196.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F5b4f1f0afd150549ba1b8fec669381eaab6bf56b%3Foriginal"
#     ],
#     "미방 정자점": [
#         "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F7b111b8f7f2814c587c78525e4177e0f4b44cd35%3Foriginal",
#         "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2Fbd05b27c94d5dc70e5d6cc3d2906d5a65db2b5b3%3Foriginal",
#         "https://img1.kakaocdn.net/cthumb/local/C544x408.q50/?fname=http%3A%2F%2Ft1.daumcdn.net%2Flocal%2FkakaomapPhoto%2Freview%2F94187112314d95ab1f2ab4a777d23c070081ebdb%3Foriginal"
#     ]
# }
#
# cols = st.columns(2)
# for idx, (shop, imgs) in enumerate(shop_images.items()):
#     with cols[idx]:
#         st.markdown('<div class="card">', unsafe_allow_html=True)
#
#         # 이미지 3장 가로 배치
#         img_html = "".join([
#             f'<img src="{u}" style="width:32%; height:120px; object-fit:cover; border-radius:8px; margin-right:2px;">'
#             for u in imgs
#         ])
#
#         st.markdown(f"""
#         <div class="card-body">
#           <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
#             <h4>{shop}</h4>
#             <div class="meta" style="background:#fff;padding:6px 8px;border-radius:8px;border:1px solid #eee;">리뷰 120개</div>
#           </div>
#           <div style="margin-bottom:8px;">{img_html}</div>
#           <div class="meta">🍽 카테고리</div>
#           <div class="stars">⭐⭐⭐⭐☆</div>
#           <div class="meta" style="margin:8px 0 6px;">직선 250m · 도보 3분</div>
#           <div class="meta">📍 정자역 근처</div>
#         </div>
#         """, unsafe_allow_html=True)
#
#         st.markdown('</div>', unsafe_allow_html=True)
#
# ---------------------- 지도 ----------------------
st.markdown('<div class="row-title"><h3>🗺 지도에서 보기</h3></div>', unsafe_allow_html=True)

m = folium.Map(location=[JEONGJA_LAT, JEONGJA_LON], zoom_start=15)

df = data if not data.empty else data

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

cluster = MarkerCluster(
    icon_create_function=f"""
        function(cluster) {{
            var count = cluster.getChildCount();
            return new L.DivIcon({{
                html: '<div style="background:{PRIMARY};border-radius:50%;width:40px;height:40px;display:flex;align-items:center;justify-content:center;color:white;font-weight:700;box-shadow:0 2px 6px rgba(0,0,0,0.25);border:2px solid rgba(255,255,255,0.9);">' + count + '</div>',
                className: 'custom-cluster',
                iconSize: [40, 40]
            }});
        }}
    """
).add_to(m)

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
        tooltip=name,
        icon = folium.Icon(color = "blue", icon='flag')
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