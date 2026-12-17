# 기능 · 코드 · 테스트 매핑

- 기능 하나가 어느 코드로 돌고, 어느 테스트가 지키는지 잇는 표다. 파일을 고치면 「코드」 칸에서 그 파일을 찾아 그 기능의 「라벨」만 먼저 돌린다(`CLAUDE.md` 「공통 규칙」 · 테스트 선별).
- 「공용」 = 모든 화면이 실행하는 파일이다. 바뀌면 범위를 좁히지 않고 테스트를 전부 돌린다. 매핑에 없는 파일도 같다.
- 이 표는 메인 대화가 적는다(서브에이전트는 쓰지 않는다). 문제 1 · 2 · 3 모두 같은 기준이다.

## 적는 기준 (구축 · 수정 기준)

- 「기능」 칸: 검증 기준 「지킬 기능」 · 「재현 테스트」 표의 기능 이름을 그대로 적는다. 테스트 주석의 `# 기능:` 이름과 같아야 한다.
- 「코드」 칸: `파일` 또는 `파일:함수`를 백틱으로 적는다. 이 기능을 실행하는 코드를 빠짐없이 적는다(바뀐 파일이 이 칸에 없으면 그 기능의 테스트가 선별에서 빠진다).
- 「테스트」 칸: 테스트마다 `테스트 ID → 함수 이름 (경우 → 정답)` 한 덩어리를 ` · `로 이어 쓴다. 첫 테스트만 `모듈.함수 이름`으로 쓰고 같은 모듈이면 뒤는 함수 이름만 쓴다.
  - `(경우 → 정답)`은 테스트 주석의 `# 경우:` 줄과 글자 그대로 같다. 값은 `notes/keep-N.md`의 정답 데이터셋과 테스트 본문에서 옮기고 지어내지 않는다. 안에 괄호를 쓰면 한 겹까지만 쓴다.
  - 함수 이름은 테스트 파일의 `def` 이름이다. 이름이 바뀌어도 ID는 그대로 두고 이 칸의 이름을 고친다.
- 「검증 기준」 칸: 번호(R4 · G1 …). 번호가 없는 기능은 `-`. 테스트 주석의 `(번호)`와 같다.
- 「라벨」 칸: `manage.py test` 뒤에 붙일 말이다. `-k 글자`는 테스트 이름에 그 글자가 든 것만 돌린다. 예: `.\.venv\Scripts\python.exe manage.py test catalog.tests.test_1_features -k test_r3_`
- 테스트 파일에서는 `def test_…` 바로 위에 두 줄을 둔다(`CLAUDE.md` 「이름 규칙」). 이 표와 어긋나면 ID 검사(`catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`)가 잡는다.

## 공용 파일

| 파일 | 이유 |
|---|---|
| `templates/base.html` | 모든 화면의 틀 |
| `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` | 모든 화면의 머리글 · 메뉴가 끼워 쓴다 |
| `catalog/context_processors.py:member` | 모든 화면에 회원 등급 · 장바구니 수를 넘긴다 |
| `bakery/urls.py` | 모든 화면의 주소 연결 |

`catalog/models.py`는 공용으로 올리지 않았다. 상품 목록 · 상세의 재료 · 재고 · 별점이 모두 쓰므로 그 기능들의 「코드」 칸에 적었다. 다른 모델(주문 · 예약)을 바꾸면 매핑에 없는 변경으로 보고 전부 돌린다.

## 문제 1 — 상품 목록

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 함수 이름 (경우 → 정답)) | 검증 기준 | 라벨 |
|---|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → `test_1_features.test_r1_only_active_listed` (판매 중 5개 + 중지 1개 → 5줄만, 중지 상품 없음) | R1 | `catalog.tests.test_1_features -k test_r1_` |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → `test_1_features.test_r2_category_order_then_name` (식빵(2) 「우유 식빵」, 케이크(1) 「호두 롤」·「녹차 롤」 → 녹차 롤, 호두 롤, 우유 식빵) | R2 | `catalog.tests.test_1_features -k test_r2_` |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → `test_1_features.test_r3_ingredients_exactly_three` (재료 3개(호두·버터·밀가루) → 「밀가루, 버터, 호두」) · T-CATALOG-003-FUNC-002 → `test_r3_ingredients_four_or_more` (재료 4개 → 「밀가루, 버터, 설탕 외 1개」, 재료 5개 → 「달걀, 밀가루, 버터 외 2개」) · T-CATALOG-003-FUNC-003 → `test_r3_ingredients_sorted_by_name` (재료 2개(호두·달걀, 넣은 순서 ≠ 가나다순) → 「달걀, 호두」) · T-CATALOG-003-FUNC-004 → `test_r3_ingredients_none` (재료 0개 → 빈칸) | R3 | `catalog.tests.test_1_features -k test_r3_` |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → `test_1_features.test_r4_open_stores_only` (영업 3·4 + 휴업 10 → 「7개」) · T-CATALOG-004-FUNC-002 → `test_r4_closed_only_sold_out` (영업 0 + 휴업 5 → 「품절」) · T-CATALOG-004-FUNC-003 → `test_r4_zero_and_one_boundary` (영업 1 → 「1개」, 영업 0 → 「품절」, 재고 행 없음 → 「품절」) | R4 | `catalog.tests.test_1_features -k test_r4_` |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/views.py:product_list` · `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → `test_1_features.test_r5_hidden_excluded_half_up` (보이는 4·4·5·4 + 숨김 1 → 「4.3 (4)」) · T-CATALOG-005-FUNC-002 → `test_r5_round_both_sides` (5×6 + 4×19 → 「4.2 (25)」, 4·4·5 → 「4.3 (3)」, 5·5·4 → 「4.7 (3)」) · T-CATALOG-005-FUNC-003 → `test_r5_no_visible_reviews` (리뷰 0개, 숨김 2점만 → 둘 다 「리뷰 없음」) · T-CATALOG-005-FUNC-004 → `test_r5_single_review` (리뷰 5점 1개 → 「5.0 (1)」) | R5 | `catalog.tests.test_1_features -k test_r5_` |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/urls.py` | T-CATALOG-006-FUNC-001 → `test_1_features.test_r6_link_to_detail` (slug cake-001·cake-002 → 링크 /products/cake-001/·/products/cake-002/, 눌러 가면 상세 화면이 열린다) | R6 | `catalog.tests.test_1_features -k test_r6_` |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-007-FUNC-001 → `test_1_features.test_r7_stock_change_next_request` (본점 3 + 강남점 4 → 「7개」, 본점을 8로 바꾸면 → 「12개」) · T-CATALOG-007-FUNC-002 → `test_r7_review_change_next_request` (리뷰 4점 1개 → 「4.0 (1)」, 2점을 더하면 → 「3.0 (2)」) | R7 | `catalog.tests.test_1_features -k test_r7_` |
| F-CATALOG-008 | 상품 상세의 평균 별점이 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/urls.py` | T-CATALOG-008-FUNC-001 → `test_1_features.test_d1_detail_rating_matches_rule` (보이는 4·4·5·4 + 숨김 1 → 상세와 목록 모두 「4.3 (4)」, 리뷰 0개 → 상세와 목록 모두 「리뷰 없음」) | D1 | `catalog.tests.test_1_features -k test_d1_` |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-009-REG-001 → `test_1_problem.test_g1_query_count_independent_of_products` (상품 5개 → 25개로 늘려도 쿼리 수 증가 0, 8개 이하) · T-CATALOG-009-REG-002 → `test_g1_all_rows_still_shown` (상품 25개 → 목록 25줄(자르기 · 페이지 나누기 없음)) | G1 | `catalog.tests.test_1_problem` |
| F-COMMON-001 | 홈 · 상품 목록 · 종류별 목록 · 상품 상세 화면이 열린다 | `catalog/views.py:home` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `catalog/urls.py` · `templates/catalog/home.html` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` (공용 파일도 모두 실행) | T-COMMON-001-FUNC-001 → `test_smoke.test_pages_open` (/ · /products/ · /products/?category=cake · 상품 상세 → 모두 200) | - | `catalog.tests.test_smoke` |

### 지켜 주는 테스트가 없는 코드

- `catalog/shop_views.py`의 장바구니 · 주문 · 회원 등급 선택(`set_tier` · `cart_*` · `order_*`)과 `templates/catalog/cart.html` · `order_complete.html`은 문제 1 테스트가 보지 않는다. 문제 2(골드 회원가)의 기능을 만들 때 그 테스트가 이 코드를 맡는다. 그 전에 이 파일을 바꾸면 매핑에 없는 변경이므로 전부 돌린다.
- 상품 목록의 골드 회원가 칸(`product_list.html` · `catalog/views.py:product_list`)은 문제 2 기능이다. 문제 2 행의 「코드」 칸에도 이 파일들을 적는다.

## 문제 2 — 골드 회원가 (2단계 원인 분석 보고에서 적음)

- 기능 · 코드 칸은 원인 분석 보고(`notes/analysis-2.md`)에서 옮겼다. 「코드」는 **지금 코드** 기준이다.
- 테스트 · 라벨 칸은 3단계(테스트 스킬 보고)에서 메인 대화가 채운다.
- 수정(4단계) 뒤 새 파일 `catalog/pricing.py`(`member_price` · `discount_rate`)를 모든 행의 「코드」 칸에 더했다. 회원가 계산과 할인율 읽기는 이제 이 파일 한 곳에서 한다.
- `catalog/context_processors.py:member` · `templates/partials/header_extra.html`은 「공용 파일」이라 바뀌면 전부 돌린다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 함수 이름 (경우 → 정답)) | 검증 기준 | 라벨 |
|---|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/pricing.py:member_price` · `catalog/pricing.py:discount_rate` · `catalog/views.py:product_list` · `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `catalog/shop_views.py:set_tier` · `catalog/context_processors.py:member` · `catalog/urls.py` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → `test_2_features.test_p1_basic_tier_sees_list_price` (정가 4,350원 상품을 일반 등급으로 → 4,350원, 같은 상품을 골드 등급으로 → 3,910원, 일반 등급 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음) | P1 | `catalog.tests.test_2_features -k test_p1_` |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/pricing.py:member_price` · `catalog/pricing.py:discount_rate` · `catalog/templatetags/member.py:member_price` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `catalog/shop_views.py:set_tier` · `catalog/urls.py` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` · `bakery/settings.py` | T-PRICING-002-FUNC-001 → `test_2_features.test_p2_gold_price_floors_below_10_won` (정가 4,350원(버릴 끝자리가 있다) → 3,910원, 정가 5,000원(버릴 끝자리가 없다) → 4,500원) | P2 | `catalog.tests.test_2_features -k test_p2_` |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/pricing.py:member_price` · `catalog/shop_views.py:cart_add` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `catalog/urls.py` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` · `catalog/shop_views.py:set_tier` | T-PRICING-003-FUNC-001 → `test_2_features.test_p3_line_is_unit_times_quantity_and_total_is_sum` (골드 주문 회원가 3,910원 상품 2개 → 줄 금액 7,820원, 골드 주문 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원, 일반 등급 장바구니 정가 2,995원 상품 3개 → 줄 금액 8,985원 · 합계 8,985원) | P3 | `catalog.tests.test_2_features -k test_p3_` |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/pricing.py:discount_rate` · `templates/partials/header_extra.html` · `catalog/context_processors.py:member` · `catalog/shop_views.py:set_tier` · `bakery/settings.py` | T-PRICING-004-FUNC-001 → `test_2_features.test_p4_banner_rate_matches_applied_rate` (할인율 10%인 골드 등급 → 「골드 회원 10% 할인」) | P4 | `catalog.tests.test_2_features -k test_p4_` |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/pricing.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_add` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `catalog/shop_views.py:set_tier` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-005-REG-001 → `test_2_problem.test_c1_cart_unit_matches_detail_price` (골드 호두 깜빠뉴(정가 4,350원) 2개 → 장바구니 단가 = 상세 회원가 3,910원, 장바구니 합계 = 주문 금액 7,820원) | C1 | `catalog.tests.test_2_problem -k test_c1_` |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/pricing.py:member_price` · `catalog/pricing.py:discount_rate` · `catalog/templatetags/member.py:member_price` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `catalog/context_processors.py:member` · `templates/partials/header_extra.html` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-006-REG-001 → `test_2_problem.test_g1_all_screens_follow_rate_setting` (할인율 15%로 덮어쓰고 호두 깜빠뉴 2개 → 목록 · 상세 · 장바구니 · 주문 3,690원, 배너 「골드 회원 15% 할인」 5/5) | G1 | `catalog.tests.test_2_problem -k test_g1_` |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/pricing.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` (검사는 catalog 폴더의 .py와 templates 폴더의 .html 전체를 읽는다) | T-PRICING-007-REG-001 → `test_2_problem.test_g2_rate_read_from_setting_only` (앱 코드 전체 → 설정 참조 1곳, 하드코딩 0곳) | G2 | `catalog.tests.test_2_problem -k test_g2_` |

## 문제 3 — 픽업 예약 (2단계 원인 분석 보고에서 적음)

- 기능 · 코드 칸은 원인 분석 보고(`notes/analysis-3.md`)에서 옮겼다.
- 테스트 · 라벨 칸은 3단계에서 채운다.
- `reservations/models.py`는 클래스만 있어 함수 이름 없이 파일로 적는다(ID 검사는 `def 이름(`을 찾는다).
- 「픽업 예약 화면이 열린다」(F-COMMON 후보)는 CONTRACT-3 표에 없어 행을 만들지 않았다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 함수 이름 (경우 → 정답)) | 검증 기준 | 라벨 |
|---|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/urls.py` · `reservations/models.py` · `templates/reservations/done.html` · `reservations/status.py:daily_status` · `templates/reservations/_status.html` | T-PICKUP-001-FUNC-001 → `test_3_features.test_ok_valid_reservation_saves_one_with_notification` (수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건) | OK | `reservations.tests.test_3_features -k test_ok_` |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py` · `templates/reservations/new.html` | T-PICKUP-002-FUNC-001 → `test_3_features.test_rp2_pickup_time_open_until_30_minutes_before_close` (19:30 → 예약 완료, 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」, 08:00 → 예약 완료, 07:59 → 같은 안내로 거절) | RP2 | `reservations.tests.test_3_features -k test_rp2_` |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-003-FUNC-001 → `test_3_features.test_rp3_pickup_from_two_hours_after_now` (지금이 14:00일 때 16:00 → 예약 완료, 지금이 14:00일 때 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) | RP3 | `reservations.tests.test_3_features -k test_rp3_` |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-004-FUNC-001 → `test_3_features.test_rp4_pickup_date_within_seven_days` (7일째 12-08 → 예약 완료, 8일째 12-09 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」, 어제 11-30 → 같은 안내로 거절) | RP4 | `reservations.tests.test_3_features -k test_rp4_` |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-005-FUNC-001 → `test_3_features.test_rp5_quantity_one_to_ten` (1개 → 예약 완료, 10개 → 예약 완료, 0개 → 「한 번에 1~10개까지 예약할 수 있습니다.」, 11개 → 같은 안내로 거절) | RP5 | `reservations.tests.test_3_features -k test_rp5_` |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py` · `templates/reservations/new.html` | T-PICKUP-006-FUNC-001 → `test_3_features.test_rp6_same_time_over_daily_limit_rejected` (한도 12개 · 11:00에 10개가 있을 때 같은 11:00에 2개 → 예약 완료, 같은 11:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」) | RP6 | `reservations.tests.test_3_features -k test_rp6_` |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-PICKUP-007-FUNC-001 → `test_3_features.test_prio_only_first_broken_rule_message` (한도 1개를 넘는 수량으로 11개 · 12-09 19:45 → 수량 안내, 2개 · 12-09 19:45 → 날짜 범위 안내, 11개 · 월요일 12-07 → 수량 안내, 2개 · 오늘 07:59 → 영업시간 안내, 2개 · 오늘 15:00 → 2시간 안내) | PRIO | `reservations.tests.test_3_features -k test_prio_` |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py` · `templates/reservations/new.html` | T-PICKUP-008-REG-001 → `test_3_problem.test_c1_closed_weekday_rejected_other_days_accepted` (월요일 12-07 11:00 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 저장 0건, 일요일 12-06 11:00 → 예약 완료, 화요일 12-08 11:00 → 예약 완료, 월요일 12-07 19:45 → 같은 휴무 안내) | C1 | `reservations.tests.test_3_problem -k test_c1_` |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` · `reservations/models.py` · `templates/reservations/new.html` | T-PICKUP-009-REG-001 → `test_3_problem.test_c2_daily_limit_counts_whole_day` (한도 12개 · 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」, 12:00에 2개 → 예약 완료, 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료) | C2 | `reservations.tests.test_3_problem -k test_c2_` |
