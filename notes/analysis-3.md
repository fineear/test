# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

문제 3 담당 서브에이전트가 analyze-cause 절차로 분석하고, 메인 대화가 옮겨 적었다. 51줄 · 66줄과 요일 번호(`date(2026,12,7).strftime("%w")` = 1, `.weekday()` = 0, 12-06의 `%w` = 0)는 메인 대화가 코드와 실행으로 다시 확인했다.

## 1. 자료 요약

- 요청(`docs/request-3.md`)
  - 본점(월요일 휴무)에 월요일 예약이 들어온다.
  - 일요일 예약은 「선택한 날(월요일)은 본점 휴무일입니다.」로 거절된다.
  - 호두 깜빠뉴(본점 하루 한도 12개)가 같은 날 20개까지 잡힌다.
- 규칙(`docs/rules-3.md`)
  - RP1: 휴무 요일은 0 = 월요일 … 6 = 일요일 체계다.
  - RP6: 「그날 하루」 합계 + 이번 수량 ≤ 한도다. 픽업 시각이 달라도 같은 날이면 더한다.
  - 요일 · 날짜는 서울 시각 기준이다.
- 제약(`docs/rules-3.md`)
  - 제약 1: 안내 우선순위는 수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도다.
  - 제약 2: 접수하면 예약 1건과 알림 1건을 저장하고, 거절하면 아무것도 저장하지 않는다.
  - 제약 3: 안내 문구와 숫자는 그대로 둔다.
- 문제 식별(`notes/problems.md` 「요청 3」): 「픽업 예약 화면에서 휴무일인 월요일 예약이 받아진다.」
- 재현(`harness/CONTRACT-3.md` 「재현」, 다시 잰 값: `measure.py 3 --label analysis` → `harness/results/3/measure-analysis.json`): 규칙과 같은 경우 2/5.
  - 다름: 월요일 접수 / 일요일이 「(월요일) 휴무」로 거절 / 11:00에 10개가 있을 때 12:00에 3개 접수
  - 같음: 12:00에 2개 접수(합계 12) / 다른 날 10개가 있을 때 10개 접수

## 2. 코드 추적 (주소 → URL → 뷰 → 템플릿 · 모델)

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `/reservations/new/` | 화면 「예약하기」가 POST로 보낸다 |
| URL | `bakery/urls.py:5` → `reservations/urls.py:8` | `views.reservation_new` |
| 뷰 · 입력 | `reservations/views.py:31-35` | `pickup_date = date.fromisoformat(...)`, `pickup_time = time.fromisoformat(...)` |
| 뷰 · 시각 | `reservations/views.py:41-42` | `now = timezone.localtime()`(서울), `pickup_at = make_aware(combine(pickup_date, pickup_time))` |
| 뷰 · RP5 | `reservations/views.py:47` | 수량 1~10 |
| 뷰 · RP4 | `reservations/views.py:49` | 오늘 ~ 오늘 + 7일 |
| 뷰 · RP1 | `reservations/views.py:51-52` | **`int(pickup_date.strftime("%w")) == setting.closed_weekday`**, 안내 `WEEKDAYS[setting.closed_weekday]` |
| 뷰 · RP2 | `reservations/views.py:54-59` | 여는 시각 ~ 마감 30분 전 |
| 뷰 · RP3 | `reservations/views.py:60-61` | 지금 + 2시간 |
| 뷰 · RP6 | `reservations/views.py:63-70` | 한도 = `DailyCapacity`(없으면 20). **`already = Reservation.filter(store, product, pickup_at=pickup_at).Sum(quantity)`** |
| 뷰 · 저장 | `reservations/views.py:78-84` | 예약 · 알림 저장 → `reservations/done.html` |
| 템플릿 | `templates/reservations/new.html` · `done.html` → `_status.html` | 결과 문구 `#result-message`, 「예약 현황」 표 |
| 모델 | `reservations/models.py:8-18` | `PickupSetting.closed_weekday` 「0=월 ... 6=일」(9 · 14줄). `label`은 `'월화수목금토일'[closed_weekday]` |
| 모델 | `reservations/models.py:21-29` | `DailyCapacity`(매장 · 상품별 한도) |
| 데이터 | `reservations/seeding.py:11-13,23` | 본점 `(8, 20, 0)` = 월요일 휴무, `("본점", "walnut-campagne", 12)` |
| 표시 | `reservations/status.py:25,30` | 현황 표는 서울 날짜로 묶고 `weekday()`(0 = 월)를 쓴다. 판단 코드와 체계가 다르다 |

Python의 요일 번호: `date.weekday()`는 월 = 0 … 일 = 6이고, `strftime("%w")`는 일 = 0, 월 = 1 … 토 = 6이다.

## 3. 세 결과를 코드로 따라가기

공통 조건: 지금 = 2026-12-01(화) 14:00 서울, 본점 08:00~20:00, closed_weekday = 0, 호두 깜빠뉴 한도 12.

### 결과 1 — 월요일 12-07 11:00, 2개 → 접수된다

1. views.py:47 · 49 — 통과한다.
2. views.py:51 — `date(2026,12,7).strftime("%w")`는 "1"이다. 1 == 0이 거짓이므로 휴무가 아니라고 본다.
3. views.py:54-61 — 11:00은 08:00~19:30 안이다. 12-07 11:00은 12-01 16:00 이후다. 통과한다.
4. views.py:63-69 — already 0, 0 + 2 ≤ 12. 통과한다.
5. views.py:78-84 — 저장하고 「예약 완료: 확인 번호 P00001」을 보인다. 측정과 같다.

### 결과 2 — 일요일 12-06 11:00, 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」로 거절된다

1. views.py:51 — `date(2026,12,6).strftime("%w")`는 "0"이다. 0 == 0이 참이다.
2. views.py:52 — `WEEKDAYS[setting.closed_weekday]`는 「월」이다. 고른 날(일)이 아니라 휴무 요일 이름을 찍는다. 측정과 같다(저장 0건).

### 결과 3 — 같은 날 시각만 바꾸면 한도 12를 넘어 20개까지 접수된다

요청의 경우: 12-02(수) 11:00에 10개 → 12:00에 10개.

1. 첫 예약(11:00, 10개)
   - views.py:51 — `%w` = 3, 휴무 아님.
   - views.py:66 — `filter(pickup_at = 12-02 11:00)`의 합계는 0이다. 0 + 10 ≤ 12이므로 접수한다.
2. 둘째 예약(12:00, 10개)
   - views.py:66 — `filter(pickup_at = 12-02 12:00)`이다. 11:00 예약은 빠지므로 already = 0이다.
   - 0 + 10 ≤ 12이므로 접수한다. 그날 합계가 20개가 된다.
3. 측정 경우(11:00에 10개가 있을 때 12:00에 3개): already 0이므로 접수한다(P00002). 측정과 같다.
4. 대조
   - 같은 11:00에 3개를 넣으면 already 10, 10 + 3 = 13 > 12이므로 「남은 수량 2개」로 거절한다. 그래서 「시각만 바꾸면」 받아진다.
   - 측정에서 「같음」으로 나온 두 경우도 이 코드로 설명된다.

## 4. 한 원인인가, 두 원인인가 — 두 원인

| | 원인 ① 휴무 판정 | 원인 ② 하루 한도 |
|---|---|---|
| 위치 | `reservations/views.py:51`(+ 안내 52줄) | `reservations/views.py:66` |
| 무엇이 틀렸나 | 요일 번호 체계(`%w`, 일 = 0)가 저장 값의 체계(월 = 0)와 다르다 | 집계 조건이 「같은 날」이 아니라 「같은 시각(`pickup_at` 일치)」이다 |
| 만드는 결과 | 결과 1 · 2 | 결과 3 |
| 서로 영향 | 51줄만 고쳐도 결과 3은 그대로다(12-02는 수요일) | 66줄만 고쳐도 결과 1 · 2는 그대로다 |

- 공통점은 같은 함수 `reservation_new` 안에 있다는 것뿐이다. 값도 계산도 다르므로 독립된 두 원인이다.
- 그래서 고칠 때 두 줄을 모두 바꿔야 하고, 재현 테스트도 C1 · C2로 나뉜다.
- 덧붙임: 원인 ①은 본점만의 문제가 아니다. 모든 매장의 휴무일이 하루 앞으로 밀린다(코드로 따라간 결과, 측정하지 않음).
  - 강남점(closed = 6): 토요일을 거절하고 일요일을 받는다.
  - 판교점(closed = 1): 월요일을 거절한다.

## 5. 고칠 방법 두 가지 비교

| | 방안 A (추천) | 방안 B |
|---|---|---|
| 내용 | `views.py:51`을 `pickup_date.weekday() == setting.closed_weekday`로 바꾼다. `views.py:66`의 `pickup_at=pickup_at`을 「그날 서울 00:00 ≤ pickup_at < 다음 날 서울 00:00」 범위로 바꾼다 | 판단을 모델로 옮긴다(`PickupSetting.is_closed_on(date)`, 하루 합계 메서드). 뷰는 그것을 부른다 |
| 바꾸는 파일 | `reservations/views.py` 1개 | `reservations/views.py` · `reservations/models.py` 2개 |
| 화면 값이 그대로인가 | 안내 문구 · 숫자 · 확인 순서 그대로. 52줄 문구도 그대로 두면 월요일 거절 때 규칙 문구가 나온다 | 같다. 다만 `models.py`는 현황 표 · 매장 이름 표시 · seed가 함께 쓰는 파일이라 영향이 넓다 |
| 예상 효과 | 측정 5/5. C1 · C2 통과, RP2~RP5 · 저장은 그대로 | 같다 |
| 하네스와 맞나 | 뮤테이션이 찾는 줄(`if already + quantity > daily_limit:` 등)을 그대로 두면 뮤테이션 검사가 계속 적용된다 | 뷰의 줄 모양이 바뀌면 뮤테이션이 「적용할 수 없음」이 될 위험이 있다 |

- 추천: **방안 A**. 파일 하나만 바꾸고, 화면 값과 우선순위를 지키며, 모델 · 현황 표 · seed를 건드리지 않는다.
- 버린 방안 1 — 저장 값을 `%w` 체계로 바꾸기: RP1 정의와 모델 설명에 어긋나고, seed는 고치지 않는다.
- 버린 방안 2 — `pickup_at__date=pickup_date`: DB 함수의 시간대 처리에 기대므로 범위 비교보다 덜 명확하다. 추측: SQLite에서 `__date`가 서울 날짜로 자르는지는 실행해 보지 않았다.

## 6. 범위

- 수정 파일: `reservations/views.py`
- 건드리지 않을 파일
  - `reservations/models.py` · `status.py` · `urls.py` · `seeding.py` · `migrations/`
  - `templates/reservations/*` · `templates/base.html` · `templates/partials/*`
  - `bakery/settings.py`
  - `catalog/` 전체(문제 2)
- 함께 영향받는 화면
  - 예약 완료 화면(`done.html`)
  - 픽업 예약 · 예약 완료 화면의 「예약 현황」 표
  - 바꿀 함수를 부르는 다른 주소는 없다.
- 하네스 주의: `harness/problems/p3_pickup.py:88-125`의 뮤테이션은 views.py의 줄 모양을 글자 그대로 찾는다. 66줄의 `already = ...` 식만 바꾸고, 69줄 `if already + quantity > daily_limit:`와 나머지 찾는 줄은 그대로 둔다.

## 7. 영향을 받는 기능

| 기능 | 검증 기준 번호 | 이유 |
|---|---|---|
| 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | OK | 고친 판단을 통과한 예약만 78-84줄에 닿는다 |
| 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | RP2 | 휴무 판정(51줄)의 else 갈래 안에 있다 |
| 픽업은 지금부터 2시간 뒤부터 받는다 | RP3 | 같은 else 갈래 |
| 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | RP6 | 66줄 집계를 바꾼다. 같은 시각 예약도 계속 더해져야 한다 |
| 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | PRIO | 51줄이 if/elif 순서 한가운데 있다 |
| 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | C1 | 이번에 고친다 |
| 하루 한도는 시각이 달라도 그날 합계로 센다 | C2 | 이번에 고친다 |
| 「예약 현황」 표의 예약 합계 · 한도 초과 표시 | 새 기능 | 받는 예약이 달라진다 |

- 영향 없음: RP4 · RP5. 바꿀 줄보다 앞에서 판단한다.
- PRIO에서 조심할 경계: 수정 뒤 월요일 + 19:45는 RP2가 아니라 RP1 안내가 나와야 한다(제약 1 순서).

## 8. keep-3.md에 없는 영향 기능

`notes/keep-3.md`에는 F-PICKUP-002(RP2) 한 줄만 있다. 아래는 영향을 받는데 체크리스트에 없다.

- OK
- RP3
- RP6
- PRIO
- 「예약 현황」 표의 예약 합계 · 한도 초과 표시(새 기능)
- (참고) 픽업 예약 화면이 열린다(화면 열림)

C1 · C2는 체크리스트에 적지 않는 「지금 틀린 기능」이다.

## 9. 추측으로 남은 것

- `pickup_at__date`가 SQLite에서 서울 날짜로 잘리는지는 실행해 보지 않았다. 추천안은 범위 비교라서 이것에 기대지 않는다.
- 다른 매장의 휴무 요일이 하루씩 밀린다는 것은 코드로 따라간 결과다. 측정하지 않았다.
- 시각을 셋 이상으로 나누면 20개를 넘어 받아진다는 것도 코드로 따라간 결과다. 측정하지 않았다.
