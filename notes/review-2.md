# 문제 2 코드 리뷰 (review-diff · 기준 baseline-2)

**결론:** 문제 2 수정은 승인한 수정 파일 5개 안에만 있다. 지킬 기능 4개와 재현 테스트 3개가 모두 통과했고, 완료 조건 두 가지도 채웠다. 필수 수정은 없다.

근거: `git diff baseline-2` · `git status` · `check.py 2 --label after` 출력

## 확인 표

| 확인 | 결과 | 근거(파일:줄 또는 검사 출력) |
|---|---|---|
| 약속한 범위(앱 파일) | 통과 | `[범위] 통과 — baseline-2 뒤 수정 파일 5개 중 5개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. 바뀐 앱 파일은 `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`로, 승인한 「수정 파일」과 같다 |
| 약속한 범위(손대지 않을 파일) | 통과 | `bakery/settings.py` · `bakery/diagnostics.py` · seed · 제공 테스트 도구 · `harness/*.py` · 테스트가 바뀌지 않았다. 이 밖에 바뀐 파일은 `notes/FEATURE_MAP.md`뿐이다 |
| 기능 보존(「영향 범위」 표) | 통과 | `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` / `[회귀 테스트] 4개 중 4개 통과` / `test_2_ids.py — 27개 중 27개 통과` |
| 제약 1: 할인율은 설정 한 곳에서 정함 | 통과 | `설정 참조 1곳: ['catalog/pricing.py:8']` |
| 제약 2: 뷰 · 템플릿에 숫자 · 문구 · 끝자리 규칙을 적지 않음 | 통과 | `하드코딩 0곳: []`. 10원 미만 버림은 `catalog/pricing.py:11-17`에만 있다 |
| 제약 3: 할인율 설정값을 바꾸지 않음 | 통과 | `bakery/settings.py:69 MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` 그대로이고 diff에도 없다 |
| 제약 4: 표시 형식과 화면 구성 그대로 | 통과 | `templates/catalog/*.html`은 바뀌지 않았다. 배너는 숫자 자리만 변수로 바뀌었다(`header_extra.html:11`). 측정값 「골드 회원 10% 할인」 · 3,910원 |
| 테스트 데이터 값에 맞춘 분기나 상수 | 없음 | `catalog/pricing.py`는 설정의 할인율만으로 계산하는 일반식이다 |
| 요청 완료: 모든 화면이 P1~P4와 같음 | 통과 | `[재현 테스트] 3개 중 3개 통과`. C1 `장바구니 단가 3,910원 · 상세 회원가 3,910원`. 장바구니 3,910원 / 7,820원, 주문 7,820원 |
| 요청 완료: 설정 한 곳만 바꾸면 다섯 화면이 따라감 | 통과 | G1 `설정 반영 화면 5/5`, `15%로 바꿀 곳: 1곳` |

## 지적 표

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/context_processors.py:13` · `catalog/pricing.py:8` | 이제 모든 화면의 컨텍스트 프로세서가 `MEMBER_DISCOUNT_RATES[tier]`를 읽는다. 세션의 등급이 설정에 없는 값이면 KeyError가 나서 모든 화면이 열리지 않는다. 이전에는 장바구니 · 주문이 그런 등급을 정가로 처리했다. 다만 `set_tier`가 `TIERS`에 든 값만 세션에 넣고, 상세 · 목록은 수정 전에도 같은 KeyError가 났으므로 실제로 생길 가능성은 낮다(추측). | 지금은 고치지 않아도 된다. 모르는 등급에 0을 돌려줄지는 사람이 정한다. |
| 참고 | (검사 출력) | 측정은 커밋하지 않은 상태(`baseline-2-dirty`)에서 했다. | 커밋한 뒤 `check.py 2 --label after`를 다시 돌린다. `check.py all`은 메인 대화에서 이미 돌렸다(문제 1 · 2 통과, 문제 3 재현은 고치기 전이라 0/2). |

필수 수정: 없음

---

# 두 번째 리뷰 (code-review 절차 · 문제 2 담당 서브에이전트 · 범위 baseline-2...fixed-2)

**결론:** Standards · Spec 두 축 모두 필수 수정이 없다. 스멜 3건과 Spec 참고 2건만 남는다.

- 범위: baseline-2(07a7ad4) → fixed-2(4192158). 커밋은 「문제 2 수정」 1개다. 바뀐 앱 파일은 `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`로, CONTRACT-2.md 「수정 파일」과 정확히 같다. 그 밖에는 `notes/`만 바뀌었다.
- 테스트 · `harness/` · `docs/` · seed · `bakery/settings.py`의 diff는 0줄이다.
- 검사(`check.py 2`, HEAD에서): `[회귀 테스트] 4개 중 4개 통과` · `[재현 테스트] 3개 중 3개 통과` · `[그 밖의 테스트] test_2_ids.py — 27개 중 27개 통과` · `[영향 범위] … 테스트가 없는 기능 0개`
  - 담당은 HEAD에서 돌렸기 때문에 「문제 3 커밋이 catalog를 바꾸지 않았다」를 추측으로 남겼다.
  - 메인 대화가 확인했다: 문제 3 커밋(274d716)이 바꾼 파일은 `reservations/views.py` · `notes/review-3.md` 둘뿐이다(`git commit` 출력 「2 files changed」). 따라서 catalog 쪽은 fixed-2와 같다.
- 코딩 표준 문서는 CLAUDE.md 하나뿐이다(CODING_STANDARDS.md · CONTRIBUTING.md 없음).

## Standards

| 구분 | 파일:줄 | 내용(근거) | 고칠 방법 |
|---|---|---|---|
| 참고 | catalog/templatetags/member.py:15-17 | 판단: Middle Man 가능성. 필터가 `pricing.member_price`에 넘기기만 한다. 다만 템플릿에서 쓰려면 필터가 있어야 하니 지금 꼴이 맞다 | 그대로 둔다 |
| 참고 | catalog/context_processors.py:13-14 · shop_views.py:18 | 판단: Primitive Obsession · Repeated Switches 가능성. 등급을 문자열로 다루고 `tier != "basic"` · `member_tier == "gold"`가 여러 곳에 있다. 수정 전부터 있던 분기다 | 이번 범위 밖. 등급 개념이 늘어날 때 다룬다 |
| 참고 | catalog/context_processors.py:13 | 모든 화면이 `MEMBER_DISCOUNT_RATES[tier]`를 읽는다. 세션의 등급 값이 잘못되면 KeyError가 모든 화면으로 퍼진다. `set_tier`가 `TIERS`로 거르므로 실제로 일어날 가능성은 낮다(추측) | 필요하면 기본 등급으로 돌아가게 한다. 이번에 꼭 고칠 일은 아니다 |

CLAUDE.md 규칙은 모두 지켰다: 수정 파일만 고쳤고, 일반적인 코드로 고쳤고(테스트 값에 맞춘 분기 · 상수 없음), 테스트 · harness · seed · 제공 테스트 도구를 바꾸지 않았다.

## Spec

| 구분 | 파일:줄 | 내용(명세 인용) | 고칠 방법 |
|---|---|---|---|
| 참고 | catalog/pricing.py:13-17 | `if not rate: return price`는 「P1 일반 등급은 모든 화면에서 정가를 쓴다」를 지키는 맞는 분기다(없으면 2,995원이 2,990원으로 바뀐다). 다만 「할인이 없으면 정가」라는 동작이 명세에 따로 적혀 있지는 않다 | 그대로 둔다 |
| 참고 | templates/partials/header_extra.html:11 | 배너를 띄우는 조건이 아직 등급 이름 `"gold"`다. 「P4 헤더 배너에 적는 할인율 = 실제로 적용하는 할인율」은 지킨다. 다만 골드 할인율을 0으로 두면 「골드 회원 0% 할인」이 보인다. 명세에 없는 경우라 위반은 아니다 | 운영팀 확인 사항으로 둔다 |

- 빠진 요구: 없음. 「설정 한 줄만 바꾸면 모든 화면이 따라가게」(request-2)는 G1 5/5다. 「제약 1 … `MEMBER_DISCOUNT_RATES` 한 곳에서 정한다」는 설정 참조 `pricing.py:8` 1곳이다.
- 요청하지 않은 동작: 없음. 제약 3(설정값)은 settings.py diff 0줄이다. 제약 4(표시 형식)는 `templates/catalog/*.html`이 그대로다.
- 잘못 구현된 요구: 없음. ROUND_HALF_UP · `0.9`를 없애고 한 함수를 쓰게 했다(P2 · C1). 버림 규칙은 뷰 · 템플릿이 아닌 `catalog/pricing.py`에만 있다(제약 2).

Standards: 지적 3건(모두 참고, 가장 큰 것은 잘못된 등급 값의 KeyError 전파 — 추측 수준). Spec: 지적 2건(모두 참고, 가장 큰 것은 할인율 0%일 때 배너).

필수 수정(두 번째 리뷰): 없음
