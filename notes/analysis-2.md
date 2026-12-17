# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

문제 2 담당 서브에이전트가 analyze-cause 절차로 분석하고, 메인 대화가 옮겨 적었다. 장바구니 3,920원 · 주문 3,910원 계산은 메인 대화가 코드로 다시 확인했다.

## 1. 자료 요약

- 요청(`docs/request-2.md`): 골드 회원이 본 호두 깜빠뉴 금액은 상세 3,910원, 장바구니 단가 3,920원 · 합계 7,840원, 결제 7,820원이다. 운영팀은 다음 달 할인율을 15%로 바꾼다. 설정 한 줄만 바꿔 다섯 화면(목록 · 상세 · 장바구니 · 주문 · 배너)이 따라가기를 원한다.
- 규칙(`docs/rules-2.md`):
  - P1 일반 등급은 정가.
  - P2 골드 = 정가 × (100 − 할인율) ÷ 100, 10원 미만 버림. 4,350 → 3,910.
  - P3 줄 금액 = 단가 × 수량, 합계 = 줄 금액의 합.
  - P4 배너 할인율 = 실제 할인율.
- 제약(`docs/rules-2.md`):
  - 제약 1: 할인율은 `MEMBER_DISCOUNT_RATES` 한 곳에서만 정한다.
  - 제약 2: 뷰 · 템플릿에 할인 숫자 · 문구 · 버림 규칙을 직접 적지 않는다.
  - 제약 3: 설정값은 개발이 바꾸지 않는다.
  - 제약 4: 표시 형식과 화면 구성은 그대로 둔다.
- 재현(`harness/CONTRACT-2.md` 「문제 기록」): 목록 · 상세 3,910, 장바구니 3,920 / 7,840, 주문 7,820, 배너 10%. 15%로 덮어쓰면 다섯 화면 중 2곳만 따라간다(2/5).
- 문제 식별(`notes/problems.md` 「요청 2」): 「골드 회원으로 같은 상품을 따라가 보면 화면마다 금액이 다르다」 한 줄이다.
- 다시 잰 값(`measure.py 2 --label analysis` → `harness/results/2/measure-analysis.json`): 재현 표와 같다. 설정 참조 2곳, 하드코딩 3곳, 「15%로 바꿀 곳: 4곳」.

## 2. 코드 추적 (주소 → URL → 뷰 → 템플릿 → 계산 코드)

| 화면 | 주소 | URL 설정 | 뷰 | 템플릿 | 금액을 만드는 코드 |
|---|---|---|---|---|---|
| 상품 목록 | `/products/` | `catalog/urls.py:9` | `catalog/views.py:product_list` | `templates/catalog/product_list.html:22` (`product.price\|member_price:member_tier\|won`) | `catalog/templatetags/member.py:16-18` — 설정을 읽어 `price*(100-rate)//100` 뒤 `- %10` 버림 |
| 상품 상세 | `/products/<slug>/` | `catalog/urls.py:10` | `catalog/shop_views.py:14 product_detail` | `templates/catalog/product_detail.html:9` | `catalog/shop_views.py:17-19` — 위와 같은 식을 뷰에 한 번 더 적었다 |
| 장바구니 | `/cart/` | `catalog/urls.py:12` | `catalog/shop_views.py:59 cart_view` | `templates/catalog/cart.html:13 · 15 · 20` | `catalog/shop_views.py:68-73` — `0.9` 하드코딩, `Decimal(...).quantize(Decimal("1E1"), ROUND_HALF_UP)` = 10원 단위 반올림 |
| 주문(만들기 → 완료) | `POST /order/` → `/order/<번호>/` | `catalog/urls.py:15 · 16` | `catalog/shop_views.py:79 order_create` → `:104 order_complete` | `templates/catalog/order_complete.html:12 · 14 · 19` | `catalog/shop_views.py:91-98` — `0.9` 하드코딩, `int(...)//10*10` 버림, `OrderLine` · `Order.total`에 저장 |
| 헤더 배너 | 모든 화면 | `templates/base.html:57`이 include | `catalog/context_processors.py:6 member` (`bakery/settings.py:43`에 등록) | `templates/partials/header_extra.html:11` | 「골드 회원 10% 할인」 글자 하드코딩 |

- 설정: `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`
- 등급: 세션 `member_tier`(`catalog/shop_views.py:36` set_tier). 뷰마다 `request.session.get("member_tier", "basic")`로 따로 읽는다(`shop_views.py:16 · 60 · 80`, `context_processors.py:7`).

## 3. 원인 후보와 측정값 대조

| 후보 | 코드대로 계산 | 측정값 | 맞나 |
|---|---|---|---|
| ① 목록 = 필터의 설정 + 버림 | 4,350 × 90 // 100 = 3,915 → 3,915 − 5 = 3,910 | 3,910원 | O |
| ② 상세 = 뷰의 설정 + 버림 | 같은 식 → 3,910 | 3,910원 | O |
| ③ 장바구니 = 0.9 + 10원 반올림 | 4,350 × 0.9 = 3915.0 → Decimal 3915 → 10원 단위 ROUND_HALF_UP → 3,920. 줄 = 3,920 × 2 = 7,840 | 3,920 / 7,840 | O |
| ④ 주문 = 0.9 + //10*10 버림 | int(3915.0) = 3,915 → 3,915 // 10 × 10 = 3,910. × 2 = 7,820 | 7,820원 | O |
| ⑤ 배너 = 글자 하드코딩 | 「골드 회원 10% 할인」 | 같음 | O |
| 15%로 덮어쓴 경우 | ① 4,350 × 85 // 100 = 3,697 → 3,690 (O) · ② 3,690 (O) · ③ 0.9 그대로라 3,920 (X) · ④ 3,910 (X) · ⑤ 10% (X) | 「목록 O, 상세 O, 장바구니 X(3,920원), 주문 X(3,910원), 헤더 배너 X」 2/5 | O |
| (버린 후보) 장바구니가 수량 · 합계를 잘못 셈 | 3,920 × 2 = 7,840으로 P3 식은 맞다. 차이는 단가에서만 난다 | — | 원인 아님 |

결론
- 상세 3,910원과 장바구니 3,920원이 다른 이유: **끝자리 처리 방식이 다르다**(버림 대 10원 반올림). 3,915의 일의 자리가 5라서 결과가 갈린다.
- 15%를 따라가지 못하는 이유: **할인율을 박아 둔 곳이 3곳** 있다.
- 두 결함 모두 「회원가 계산이 화면마다 따로 있다」는 한 원인에서 나온다.
- 버림 규칙도 세 곳(`shop_views.py:19`, `member.py:18`, `shop_views.py:92`)에 따로 적혀 있다. 이는 제약 2 위반이다. 상세 뷰(`shop_views.py:19`)는 지금 값은 맞지만 버림 규칙을 뷰에 직접 적었다.

추측: 주문의 `int(price*0.9)`는 float 오차로 10원 경계를 내려갈 수 있는 정가가 있을 수 있다. 실제 상품으로는 확인하지 않았다.

## 4. 할인율을 15%로 바꾸려면 지금 코드로 고칠 곳 — 4곳

| # | 파일:줄 | 내용 | 종류 |
|---|---|---|---|
| 1 | `bakery/settings.py:69` | `"gold": 10` | 설정(원래 바꿀 곳) |
| 2 | `catalog/shop_views.py:70` | `product.price * 0.9` (장바구니) | 하드코딩 |
| 3 | `catalog/shop_views.py:92` | `product.price * 0.9` (주문) | 하드코딩 |
| 4 | `templates/partials/header_extra.html:11` | 「골드 회원 10% 할인」 | 하드코딩 |
| (주석) | `catalog/shop_views.py:69` · `:92` | 「골드 회원 10% 할인」 · 「골드 10% 할인」 주석 | 동작 영향 없음. 남기면 틀린 설명이 된다 |
| (따라감) | `catalog/shop_views.py:17` · `catalog/templatetags/member.py:16` | `settings.MEMBER_DISCOUNT_RATES[tier]` | 설정 참조 — 고칠 필요 없음 |

- 개수: 동작에 영향을 주는 곳이 **4곳**(설정 1 + 하드코딩 3)이다. 주석까지 치면 6줄이다. measure의 「15%로 바꿀 곳: 4곳 (설정 1 + 설정을 반영하지 않는 화면 3)」과 같다.
- 재현 표의 「5곳 중 2곳」에서 5곳은 고칠 곳이 아니라 **화면 5개**다.
  - 따라가는 2곳(목록 · 상세)은 설정 참조 2곳과 일대일로 맞는다.
  - 따라가지 않는 3곳(장바구니 · 주문 · 배너)은 하드코딩 3곳과 일대일로 맞는다.
- Grep 범위: 앱 코드(`catalog/` · `templates/` · `bakery/`, 테스트 · 마이그레이션 제외)에서 `MEMBER_DISCOUNT` · `0.9` · `10%` · `90` · `discount` · `round` · `floor` · `tier`를 찾았다. `reservations/`에는 할인 관련 코드가 없다.

## 5. 고칠 방법 두 가지 비교

| | 방법 1 (추천): 새 공용 모듈 `catalog/pricing.py` | 방법 2: `catalog/models.py`에 계산을 둔다 |
|---|---|---|
| 내용 | `discount_rate(tier)`(설정을 읽는 유일한 곳)와 `member_price(price, tier)`(할인 + 10원 미만 버림)를 둔다. 상세 · 장바구니 · 주문 뷰와 목록 필터가 이것을 부르고, 컨텍스트 프로세서가 할인율을 넘겨 배너가 그 값을 보인다 | 같은 계산을 모델에 두고 네 곳이 부른다. 배너는 같은 방식 |
| 바꾸는 파일 | 5개: `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` | 5개: `catalog/models.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` |
| 화면 값이 그대로인가(10%) | 목록 · 상세 3,910, 주문 7,820, 배너 10% 그대로. 장바구니만 3,920 → 3,910 / 7,840 → 7,820(이번에 고칠 문제). 「3,910원」 형식 그대로 | 같다 |
| 예상 효과 | 15% 덮어쓰기 5/5, 설정 참조 1곳, 하드코딩 0곳(G1 · G2 통과) | 같다 |
| 영향 폭 | 새 파일이라 회원가 기능만 탄다 | `catalog/models.py`는 문제 1 기능(F-CATALOG-003~009)과 `reservations/models.py:5` · `reservations/views.py:10`이 함께 쓴다. 선별 실행 범위가 넓어지고 문제 3과도 파일을 공유한다 |

- 추천: **방법 1**. 파일 수와 화면 값은 두 방법이 같다. 방법 1은 문제 1 · 3과 공유하는 파일을 건드리지 않아 영향이 좁다. 검사 도구 `harness/problems/p2_member_price.py:26-27`의 APP_CODE 목록도 이 다섯 파일과 같다.
- 제외한 대안 1 — 「템플릿 필터 `member.py`를 계산 단일 지점으로 삼고 뷰가 import한다」(파일 4개)
  - 버림 규칙이 템플릿 계층에 남아 제약 2와 맞지 않는다.
  - 뷰가 템플릿 태그 모듈에 기대는 구조가 된다.
  - 다만 제약 2를 이렇게 읽은 것은 판단이므로 사람이 정할 몫이다.
- 제외한 대안 2 — 「장바구니 · 주문의 0.9를 각자 설정 참조로 바꾼다」
  - 설정 참조가 4~5곳이 되어 G2를 지키지 못한다.
  - 버림 규칙도 뷰에 남는다.

## 6. 범위

- 수정 파일: `catalog/pricing.py` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일
  - `bakery/settings.py`(제약 3)
  - `catalog/models.py` · `catalog/views.py` · `catalog/urls.py`
  - `templates/base.html` · `templates/partials/nav_extra.html` · `templates/catalog/*.html`(제약 4)
  - `reservations/` 전체 · seed · `bakery/diagnostics.py` · 제공 테스트 도구 · `harness/*.py`
- 함께 영향받는 화면
  - 머리글(`header_extra.html`, `base.html:57`)과 컨텍스트 프로세서(`settings.py:43`)를 쓰는 모든 화면: 홈, 종류별 목록, 픽업 예약 신청 · 완료(`templates/reservations/new.html:1` · `done.html:1`).
  - 상세 뷰를 바꾸므로 같은 뷰가 그리는 상세의 별점 · 재료 · 재고(`shop_views.py:24-26`).

## 7. 영향을 받는 기능

(근거는 `harness/CONTRACT-2.md` 「영향 범위」 표)

- 상품 목록의 골드 회원가 칸 (P2), 일반 등급의 정가 · 회원가 칸 없음 (P1)
- 상품 상세의 회원가 (P2 · P1)
- 장바구니 단가 · 줄 금액 · 합계 (P2 · P3 · P1 · C1)
- 주문 완료 단가 · 줄 금액 · 주문 금액 (P2 · P3 · P1)
- 헤더 배너 할인율 (P4)
- 할인율 설정만 바꾸면 다섯 화면이 따라간다 (G1), 설정 한 곳 · 하드코딩 0 (G2)
- 새 기능
  - 저장되는 주문 줄 단가 · 주문 합계
  - 머리글의 회원 등급 선택
  - 메뉴의 장바구니 개수
  - 픽업 예약 화면 머리글의 배너
  - 상품 상세의 별점 · 재료 · 재고(같은 뷰 — 문제 1의 D1 · F-COMMON-001이 지킨다)

## 8. 지킬 기능 체크리스트(`notes/keep-2.md`)에 없는 영향 기능

- 지금 `keep-2.md`에는 F-PRICING-001(P1) 한 줄만 있다.
- 없는 규칙 기능
  - P2 골드 회원가 버림. 경계 양쪽 데이터셋 후보: 4,350 → 3,910 / 5,000 → 4,500 / 2,990 → 2,690
  - P3 줄 금액 · 합계
  - P4 배너 할인율
- 없는 「새 기능」 넷
  - 주문 저장 데이터(주문 줄 단가 · 합계)
  - 머리글 등급 선택
  - 메뉴 장바구니 개수
  - 픽업 예약 화면 머리글의 배너

## 9. 추측으로 남은 것

- 주문의 `int(price*0.9)`가 float 오차로 10원 경계를 내려가는 정가가 있는지는 확인하지 않았다.
- 방법 1의 함수 이름 · 컨텍스트 변수 이름은 제안일 뿐이다. 정하는 것은 수정 스킬이다.
