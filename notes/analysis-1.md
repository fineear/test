# 원인 분석 1 — 상품 목록이 점점 느려진다 (코드는 고치지 않았다)

## 1. 왜 느린가

요청 `/products/` → `catalog/urls.py:9` → `catalog.views.product_list`(`catalog/views.py:27`) → `templates/catalog/product_list.html` → `catalog/models.py`의 `Product` 속성.

뷰는 상품 목록만 가져오고(`views.py:29`, `select_related`·`prefetch_related` 없음), 행마다 템플릿이 관계를 다시 조회한다. 상품 1개(행 1개)마다 쿼리가 다섯 번 나간다.

| 순서 | 템플릿 줄 | 코드 | 쿼리 |
|---|---|---|---|
| 1 | `product_list.html:20` | `product.category.name` — 종류를 미리 안 가져옴 | 1 |
| 2 | `product_list.html:23` | `ingredient_names` → `self.ingredients.order_by("name")` (`models.py:54`) | 1 |
| 3 | `product_list.html:24` | `stock_total` → `self.stocks.filter(store__is_open=True).aggregate(...)` (`models.py:62`) | 1 |
| 4 | `product_list.html:27` 앞 | `rating_summary` → `self.reviews.filter(...).aggregate(...)` (`models.py:68`) — 「리뷰 없음」 비교 | 1 |
| 5 | `product_list.html:27` 뒤 | 같은 `rating_summary`를 한 번 더 부름(속성은 값을 저장하지 않는다) | 1 |

고정 쿼리: 상품 목록 1(`views.py:29`, `products|length`가 이 결과를 채우고 `{% for %}`가 재사용) + 종류 필터용 `category_nav()` 1(`views.py:37`) = 2. `?category=`가 있으면 `get_object_or_404(Category)`(`views.py:33`)가 1 더 든다. 세션 쿼리는 없다(`context_processors.py`가 세션을 읽지만 쿠키가 없으면 DB를 치지 않는다 — 추측, 측정과 맞는다).

### 계산과 측정이 맞는지

| 화면 | 계산 | 측정(`harness/results/1/measure-repro.json`) |
|---|---|---|
| 전체 | 5 × 600 + 2 = 3,002 | 3,002 ✔ |
| 식빵·하드빵 | 5 × 120 + 2 + 1 = 603 | 603 ✔ |
| 케이크 | 5 × 20 + 2 + 1 = 103 | 103 ✔ |

세 값이 모두 정확히 맞으므로 원인으로 본다. 시간(60 → 343 → 1,759ms)도 쿼리 수와 같이 늘어난다(N+1).

## 2. 고치는 방법 두 가지

공통 조건: 제약 1(한 화면에 모두)·제약 2(결과 저장 금지)를 지킨다 — 페이지 나누기와 캐시는 쓰지 않는다. 쿼리 수가 상품 수와 무관해야 한다.

| | 방법 A: 뷰에서 집계해 넘기고 템플릿이 그 값을 읽는다 | 방법 B: 뷰에서 미리 가져오고(select/prefetch), 모델 속성이 미리 가져온 값을 쓴다 |
|---|---|---|
| 내용 | `annotate`로 재고 합 · 리뷰 합 · 리뷰 수를 계산하고 재료는 prefetch. 템플릿이 `product.ingredient_names` 대신 새 값을 읽도록 바꾼다 | 뷰: `select_related("category")` + `prefetch_related("ingredients", "stocks__store", "reviews")`. 모델: 세 속성이 prefetch된 값이 있으면 그 값으로 파이썬에서 계산하고, 없으면 지금처럼 쿼리(상세 화면용) |
| 바꾸는 파일 | `catalog/views.py` · `templates/catalog/product_list.html` (2개) 이상 — 재료 이름 정렬·「외 N개」·평균 반올림(R3·R5)을 뷰/템플릿에 다시 구현해야 하고, 모델 속성과 규칙이 두 군데로 갈린다 | `catalog/views.py` · `catalog/models.py` (2개) |
| 화면 값 | 규칙을 한 번 더 구현하므로 두 구현이 어긋날 위험(반올림 등) | 계산식을 그대로 두고 데이터 출처만 바꾼다 — 값 그대로 |
| 쿼리 수(예상) | 상품 수와 무관하게 약 3~4개 | 2(고정) + 4(category join 포함 시 3) ≈ 5~6개, 상품 수와 무관 |

**추천: 방법 B.** 파일 수는 같지만 규칙(R3·R4·R5) 계산식이 한 곳(`models.py`)에 그대로 남고 템플릿이 안 바뀌어 화면 값이 그대로다. 상세 화면은 prefetch 없이 속성을 부르므로 기존 쿼리 경로를 남겨 동작을 유지한다. 주의: 속성이 prefetch를 쓰려면 `.filter()`/`.order_by()`를 부르지 않고 파이썬에서 거르고 정렬해야 한다(DB 쿼리를 새로 내면 prefetch가 소용없다). 반올림은 지금의 `ROUND_HALF_UP`(`models.py:71`)를 그대로 쓴다.

## 3. 영향 범위

바꿀 코드: `catalog/views.py:product_list` · `catalog/models.py`의 `Product.ingredient_names` · `stock_total` · `rating_summary`.

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `views.py:product_list` | `urls.py:9` | 상품 목록 전체 · 종류별 목록(R1·R2·R6, 종류 필터 개수) |
| `Product.ingredient_names` | `product_list.html:23` (그 밖에 없음 — 상세는 `shop_views.py:24`가 따로 조회) | 목록의 주요 재료(R3) |
| `Product.stock_total` | `product_list.html:24` (그 밖에 없음) | 목록의 재고(R4) |
| `Product.rating_summary` | `product_list.html:27` · **`product_detail.html:21`** | 목록의 평균 별점(R5) · **상품 상세의 리뷰 제목 옆 평균 별점** |

- 함께 영향받는 화면: 상품 상세 `/products/<slug>/` (`rating_summary` 공용). 상세는 prefetch가 없는 경로이므로 속성이 prefetch 없이도 같은 값을 내야 한다.
- 지킬 기능 체크리스트(`notes/keep-1.md`)에 아직 없는 기능: **상품 상세의 평균 별점 보기**(새 기능), R1·R2·R6·R7과 종류 필터 개수 등 — 기능 목록은 사람이 정한다. 이 기능들도 테스트로 지켜야 한다.
- 건드리지 않을 파일: `catalog/shop_views.py` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/templatetags/*` · `catalog/context_processors.py` · `catalog/seeding.py` · `bakery/diagnostics.py` · `reservations/*`(`Product`를 쓰지만 이 세 속성을 쓰지 않는다 — grep으로 확인).
- 회원가 칸(`show_member_price`)은 요청 2의 일이라 건드리지 않는다.

## 4. 테스트로 지킬 때 주의

- 재현(G1): 상품 5개 / 25개에서 쿼리 수가 같고 8개 이하(방법 B 예상 5~6개).
- R7: prefetch는 요청마다 새로 가져오므로 캐시가 아니다(제약 2) — 값 바꾼 뒤 새 요청에서 바뀌는지 테스트로 확인한다.
- 휴업 매장 재고 제외(R4) · 숨김 리뷰 제외(R5)는 파이썬 필터로 바뀌므로 경계 데이터(휴업 매장, 숨김 리뷰, 4.25 반올림)가 핵심이다.
