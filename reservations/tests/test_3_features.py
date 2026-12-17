"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능): 고치기 전후 모두 통과해야 한다.

공통 조건: 본점 08:00~20:00 · 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각(frozen_now).
정답은 업무 규칙(docs/rules-3.md)으로 정한 값이다. 픽업 날짜는 화~토요일로 잡는다 — 월 · 일요일은 재현 테스트 C1이 맡는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"  # 접수되면 결과 문구가 이 말로 시작한다(뒤에 확인 번호)
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


def check_screen(test, result, expected, before):
    """Then: 접수면 「예약 완료」로 시작하고 예약 · 알림이 1건씩 늘어난다. 거절이면 안내 문구 그대로이고 아무것도 늘지 않는다(제약 2)."""
    if expected == DONE:
        test.assertTrue(result["message"].startswith(DONE), result["message"])
    else:
        test.assertEqual(result["message"], expected)
    added = 1 if expected == DONE else 0
    test.assertEqual(saved_counts(), {k: v + added for k, v in before.items()})


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.category = make_category("하드빵", "bread")
        make_product("호두 깜빠뉴", self.category, slug="walnut-campagne")  # 한도 행 없음 → 하루 한도 20

    def new_product_with_limit(self, slug, limit):
        """행마다 새 상품을 만들어 앞 행의 예약이 한도 합계에 섞이지 않게 한다."""
        product = make_product(f"호두 깜빠뉴 {slug}", self.category, slug=slug)
        DailyCapacity.objects.create(store=self.store, product=product, daily_limit=limit)
        return product

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건
    def test_ok_valid_reservation_saves_one_with_notification(self):
        with frozen_now(NOW):
            self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})  # Given: 본점 · 호두 깜빠뉴, 예약 없음
            result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-02", "11:00")  # When
        self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")  # Then
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 19:30 → 예약 완료, 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」, 08:00 → 예약 완료, 07:59 → 같은 안내로 거절
    def test_rp2_pickup_time_open_until_30_minutes_before_close(self):
        for time, expected in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:
            with self.subTest(time=time), frozen_now(NOW):
                before = saved_counts()  # Given: 수요일 12-02, 2개
                result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-02", time)  # When
                check_screen(self, result, expected, before)  # Then

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 지금이 14:00일 때 16:00 → 예약 완료, 지금이 14:00일 때 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_pickup_from_two_hours_after_now(self):
        for time, expected in [("16:00", DONE), ("15:59", MSG_LEAD)]:
            with self.subTest(time=time), frozen_now(NOW):
                before = saved_counts()  # Given: 오늘 12-01(화), 2개
                result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-01", time)  # When
                check_screen(self, result, expected, before)  # Then

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 7일째 12-08 → 예약 완료, 8일째 12-09 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」, 어제 11-30 → 같은 안내로 거절
    def test_rp4_pickup_date_within_seven_days(self):
        # 어제 11-30은 월요일이지만 날짜 범위(RP4)가 휴무(RP1)보다 먼저 판단된다(제약 1)
        for date, expected in [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS), ("2026-11-30", MSG_DAYS)]:
            with self.subTest(date=date), frozen_now(NOW):
                before = saved_counts()  # Given: 11:00, 2개
                result = reserve(self.client, self.store, "walnut-campagne", 2, date, "11:00")  # When
                check_screen(self, result, expected, before)  # Then

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 1개 → 예약 완료, 10개 → 예약 완료, 0개 → 「한 번에 1~10개까지 예약할 수 있습니다.」, 11개 → 같은 안내로 거절
    def test_rp5_quantity_one_to_ten(self):
        for quantity, expected in [(1, DONE), (10, DONE), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity), frozen_now(NOW):
                before = saved_counts()  # Given: 수요일 12-02 11:00, 한도 20(1 + 10 = 11개라 넘지 않는다)
                result = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "11:00")  # When
                check_screen(self, result, expected, before)  # Then

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 한도 12개 · 11:00에 10개가 있을 때 같은 11:00에 2개 → 예약 완료, 같은 11:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」
    def test_rp6_same_time_over_daily_limit_rejected(self):
        for quantity, expected in [(2, DONE), (3, MSG_OVER_2)]:
            with self.subTest(quantity=quantity), frozen_now(NOW):
                product = self.new_product_with_limit(f"walnut-rp6-{quantity}", 12)  # Given: 한도 12, 12-02 11:00에 10개
                Reservation.objects.create(store=self.store, product=product, quantity=10, pickup_at=at("2026-12-02 11:00"), created_at=at(NOW))
                before = saved_counts()
                result = reserve(self.client, self.store, product.slug, quantity, "2026-12-02", "11:00")  # When
                check_screen(self, result, expected, before)  # Then

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 한도 1개를 넘는 수량으로 11개 · 12-09 19:45 → 수량 안내, 2개 · 12-09 19:45 → 날짜 범위 안내, 11개 · 월요일 12-07 → 수량 안내, 2개 · 오늘 07:59 → 영업시간 안내, 2개 · 오늘 15:00 → 2시간 안내
    def test_prio_only_first_broken_rule_message(self):
        product = self.new_product_with_limit("walnut-prio", 1)  # Given: 한도 1개 — 모든 행이 한도(RP6)도 어긴다
        rows = [
            (11, "2026-12-09", "19:45", MSG_QUANTITY),  # RP5 · RP4 · RP2 · RP6 → RP5
            (2, "2026-12-09", "19:45", MSG_DAYS),  # RP4 · RP2 · RP6 → RP4
            (11, "2026-12-07", "11:00", MSG_QUANTITY),  # RP5 · RP1 · RP6 → RP5
            (2, "2026-12-01", "07:59", MSG_HOURS),  # RP2 · RP3 · RP6 → RP2
            (2, "2026-12-01", "15:00", MSG_LEAD),  # RP3 · RP6 → RP3
        ]
        for quantity, date, time, expected in rows:
            with self.subTest(quantity=quantity, date=date, time=time), frozen_now(NOW):
                before = saved_counts()
                result = reserve(self.client, self.store, product.slug, quantity, date, time)  # When
                check_screen(self, result, expected, before)  # Then
