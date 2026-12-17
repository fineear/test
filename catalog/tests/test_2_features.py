"""문제 2 회원가 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

기대값은 docs/rules-2.md의 규칙(P1~P4)으로 계산한 값이다(지금 화면 값을 베끼지 않았다).
데이터는 notes/keep-2.md의 「정답 데이터셋」대로 작게 만든다. 데이터셋 한 줄 = subTest 한 행.
골드 장바구니 단가는 지금 틀린 알려진 버그라 재현 테스트 C1(test_2_problem)이 맡는다. 회귀에서는 읽지 않는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class MemberPriceFeatureTest(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 정가 4,350원 상품을 일반 등급으로 → 4,350원, 같은 상품을 골드 등급으로 → 3,910원, 일반 등급 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
    def test_p1_basic_tier_sees_list_price(self):
        # Given
        category = make_category()
        make_product("정가 4350", category, price=4350, slug="p-4350")
        make_product("정가 2995", category, price=2995, slug="p-2995")
        rows = [
            ("basic", "p-4350", 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("gold", "p-4350", 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),  # 골드 장바구니는 C1
            ("basic", "p-2995", 3, {"cart_unit": "2,995원", "order_unit": "2,995원", "cart_line": "8,985원", "banner": ""}),
        ]
        for tier, slug, quantity, expected in rows:
            with self.subTest(tier=tier, slug=slug, quantity=quantity):
                # When
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)
                # Then
                self.assertEqual({key: seen[key] for key in expected}, expected)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 정가 4,350원(버릴 끝자리가 있다) → 3,910원, 정가 5,000원(버릴 끝자리가 없다) → 4,500원
    def test_p2_gold_price_floors_below_10_won(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                # Given
                make_product(f"상품 {price}", make_category(), price=price, slug=f"p-{price}")
                # When
                seen = screen_prices(self.client, f"p-{price}", quantity=1, tier="gold")
                # Then — 목록 · 상세 · 주문 단가(골드 장바구니 단가는 C1이 맡는다)
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [expected] * 3)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 골드 주문 회원가 3,910원 상품 2개 → 줄 금액 7,820원, 골드 주문 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원, 일반 등급 장바구니 정가 2,995원 상품 3개 → 줄 금액 8,985원 · 합계 8,985원
    def test_p3_line_is_unit_times_quantity_and_total_is_sum(self):
        rows = [
            ("gold", [(4350, 2)], {"order_line": "7,820원"}),  # 3,910 × 2
            ("gold", [(4350, 2), (5000, 1)], {"order_total": "12,320원"}),  # 7,820 + 4,500
            ("basic", [(2995, 3)], {"cart_line": "8,985원", "cart_total": "8,985원"}),  # 2,995 × 3
        ]
        for i, (tier, items, expected) in enumerate(rows):
            with self.subTest(tier=tier, items=items):
                # Given
                category = make_category()
                slugs = [make_product(f"상품 {i}-{price}", category, price=price, slug=f"p3-{i}-{price}").slug
                         for price, _ in items]
                set_tier(self.client, tier)
                self.client.post("/cart/clear/")
                # When
                for slug, (_, quantity) in zip(slugs, items):
                    self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
                cart = self.client.get("/cart/").content.decode("utf-8")
                order = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then — 골드는 주문 완료 화면, 일반은 장바구니(골드 장바구니 금액은 C1이 맡는다)
                seen = {
                    "cart_line": _rows(cart, "data-line")[0]["line_total"],
                    "cart_total": _text(cart, "cart-total"),
                    "order_line": _rows(order, "data-line")[0]["line_total"],
                    "order_total": _text(order, "order-total"),
                }
                self.assertEqual({key: seen[key] for key in expected}, expected)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
    def test_p4_banner_rate_matches_applied_rate(self):
        for tier, expected in [("gold", "골드 회원 10% 할인")]:  # 설정 MEMBER_DISCOUNT_RATES의 골드 10%
            with self.subTest(tier=tier):
                # Given
                make_product("배너 확인", make_category(), price=4350, slug="p-banner")
                # When
                seen = screen_prices(self.client, "p-banner", quantity=1, tier=tier)
                # Then
                self.assertEqual(seen["banner"], expected)
