"""문제 3 픽업 예약 — 재현 테스트: 고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다.

공통 조건: 본점 08:00~20:00 · 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00 서울 시각(frozen_now).
정답은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 정한 값이다. 지금 화면 값을 옮겨 적지 않는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts
from reservations.tests.test_3_features import DONE, MSG_OVER_2, NOW, check_screen

MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.category = make_category("하드빵", "bread")
        make_product("호두 깜빠뉴", self.category, slug="walnut-campagne")  # 한도 행 없음 → 하루 한도 20

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 월요일 12-07 11:00 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 저장 0건, 일요일 12-06 11:00 → 예약 완료, 화요일 12-08 11:00 → 예약 완료, 월요일 12-07 19:45 → 같은 휴무 안내
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        rows = [
            ("2026-12-07", "11:00", MSG_CLOSED),  # 월요일 = 휴무(0)
            ("2026-12-06", "11:00", DONE),  # 일요일 — 휴무 바로 앞날
            ("2026-12-08", "11:00", DONE),  # 화요일 — 휴무 바로 뒷날
            ("2026-12-07", "19:45", MSG_CLOSED),  # 휴무(RP1)가 영업시간(RP2)보다 먼저다(제약 1)
        ]
        for date, time, expected in rows:
            with self.subTest(date=date, time=time), frozen_now(NOW):
                before = saved_counts()  # Given: 2개
                result = reserve(self.client, self.store, "walnut-campagne", 2, date, time)  # When
                check_screen(self, result, expected, before)  # Then

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 한도 12개 · 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」, 12:00에 2개 → 예약 완료, 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료
    def test_c2_daily_limit_counts_whole_day(self):
        rows = [
            ("2026-12-02 11:00", 3, MSG_OVER_2),  # 10 + 3 = 13 > 12
            ("2026-12-02 11:00", 2, DONE),  # 10 + 2 = 12, 한도를 딱 채운다
            ("2026-12-03 11:00", 10, DONE),  # 다른 날의 예약은 세지 않는다: 0 + 10 ≤ 12
        ]
        for i, (prior, quantity, expected) in enumerate(rows):
            with self.subTest(prior=prior, quantity=quantity), frozen_now(NOW):
                product = make_product(f"호두 깜빠뉴 c2-{i}", self.category, slug=f"walnut-c2-{i}")  # Given: 행마다 새 상품, 한도 12
                DailyCapacity.objects.create(store=self.store, product=product, daily_limit=12)
                Reservation.objects.create(store=self.store, product=product, quantity=10, pickup_at=at(prior), created_at=at(NOW))
                before = saved_counts()
                result = reserve(self.client, self.store, product.slug, quantity, "2026-12-02", "12:00")  # When
                check_screen(self, result, expected, before)  # Then
