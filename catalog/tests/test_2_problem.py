"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

기대값은 docs/rules-2.md의 규칙(P2 · P3 · 제약 1 · 2)으로 계산한 값이다. 지금 장바구니 단가(3,920원)를 정답으로 옮기지 않았다.
G1 · G2는 측정(harness/problems/p2_member_price.py)과 같은 잣대(follow_report · source_report)를 쓴다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드 호두 깜빠뉴(정가 4,350원) 2개 → 장바구니 단가 = 상세 회원가 3,910원, 장바구니 합계 = 주문 금액 7,820원
    def test_c1_cart_unit_matches_detail_price(self):
        for quantity, unit, total in [(2, "3,910원", "7,820원")]:  # 4,350 × 90 ÷ 100 = 3,915 → 3,910원, × 2
            with self.subTest(quantity=quantity):
                # Given
                make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")
                # When
                seen = screen_prices(self.client, "walnut-campagne", quantity=quantity, tier="gold")
                # Then
                self.assertEqual([seen["detail"], seen["cart_unit"]], [unit, unit])
                self.assertEqual([seen["order_total"], seen["cart_total"]], [total, total])

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 할인율 15%로 덮어쓰고 호두 깜빠뉴 2개 → 목록 · 상세 · 장바구니 · 주문 3,690원, 배너 「골드 회원 15% 할인」 5/5
    def test_g1_all_screens_follow_rate_setting(self):
        # Given
        make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then — 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원
        report = follow_report(seen)
        missed = {name: value for name, (ok, value) in report.items() if not ok}
        self.assertEqual(missed, {}, f"설정 반영 화면 {len(report) - len(missed)}/{len(report)}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 앱 코드 전체 → 설정 참조 1곳, 하드코딩 0곳
    def test_g2_rate_read_from_setting_only(self):
        # Given — 앱 코드(catalog의 .py · templates의 .html)
        # When
        found = source_report()
        # Then
        self.assertEqual(len(found["setting_reads"]), 1, found["setting_reads"])
        self.assertEqual(found["literals"], [])
