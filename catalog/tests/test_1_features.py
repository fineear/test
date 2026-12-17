"""문제 1 상품 목록 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

기대값은 docs/rules-1.md의 규칙으로 계산한 값이다(지금 화면 값을 베끼지 않았다).
데이터는 notes/keep-1.md의 「정답 데이터셋」대로 작게 만든다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    html = client.get(f"/products/{slug}/").content.decode("utf-8")
    return " ".join(RATING_HEAD.search(html).group(1).split())


class ProductListFeatureTest(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_listed(self):
        cake = make_category("케이크", "cake")
        active = [f"판매 상품 {i}" for i in range(1, 6)]
        for name in active:
            make_product(name, cake)
        make_product("중지 상품", cake, is_active=False)
        for url in ["/products/", "/products/?category=cake"]:
            with self.subTest(url=url):
                shown = names(list_rows(self.client, url))
                self.assertEqual(sorted(shown), sorted(active), f"판매 중 5개 + 중지 1개 → {len(shown)}줄")
                self.assertNotIn("중지 상품", shown)

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)  # 일부러 종류 순서와 다르게 먼저 만든다
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_exactly_three(self):
        cake = make_category()
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])  # 넣은 순서 ≠ 가나다순
        self.assertEqual(by_name(list_rows(self.client))["재료 셋"]["ingredients"], "밀가루, 버터, 호두")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_four_or_more(self):
        cake = make_category()
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재료 넷"]["ingredients"], "밀가루, 버터, 설탕 외 1개")
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name(self):
        cake = make_category()
        make_product("재료 둘", cake, ingredients=["호두", "달걀"])  # 넣은 순서 ≠ 가나다순
        self.assertEqual(by_name(list_rows(self.client))["재료 둘"]["ingredients"], "달걀, 호두")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_none(self):
        make_product("재료 없음", make_category())
        self.assertEqual(by_name(list_rows(self.client))["재료 없음"]["ingredients"], "")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_stores_only(self):
        cake = make_category()
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 같은 상품에 재고 행 · 리뷰 · 재료가 여럿 있어도 합계가 부풀지 않아야 한다
        make_product("재고 상품", cake, ingredients=["밀가루", "버터"],
                     stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, 3])
        self.assertEqual(by_name(list_rows(self.client))["재고 상품"]["stock"], "7개")  # 3 + 4 (휴업 10 제외)

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_only_sold_out(self):
        cake = make_category()
        open_store, closed = make_store("본점"), make_store("수원점", is_open=False)
        make_product("휴업만", cake, stocks=[(open_store, 0), (closed, 5)])
        self.assertEqual(by_name(list_rows(self.client))["휴업만"]["stock"], "품절")  # 영업 0 + 휴업 5

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_and_one_boundary(self):
        cake = make_category()
        main = make_store("본점")
        make_product("재고 하나", cake, stocks=[(main, 1)])
        make_product("재고 영", cake, stocks=[(main, 0)])
        make_product("재고 행 없음", cake)
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 하나"]["stock"], "1개")
        self.assertEqual(rows["재고 영"]["stock"], "품절")
        self.assertEqual(rows["재고 행 없음"]["stock"], "품절")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_excluded_half_up(self):
        # 보이는 4, 4, 5, 4 → 17 ÷ 4 = 4.25 → 4.3 / 숨김 1점은 평균에서 뺀다(넣으면 3.6)
        make_product("별점 상품", make_category(), reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(by_name(list_rows(self.client))["별점 상품"]["rating"], "4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_round_both_sides(self):
        cake = make_category()
        make_product("평균 4.24", cake, reviews=[5] * 6 + [4] * 19)  # 106 ÷ 25 = 4.24 → 4.2 (올림만 하면 4.3)
        make_product("평균 4.33", cake, reviews=[4, 4, 5])  # 13 ÷ 3 = 4.333 → 4.3 (올림하면 4.4)
        make_product("평균 4.67", cake, reviews=[5, 5, 4])  # 14 ÷ 3 = 4.666 → 4.7 (버림하면 4.6)
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["평균 4.24"]["rating"], "4.2 (25)")
        self.assertEqual(rows["평균 4.33"]["rating"], "4.3 (3)")
        self.assertEqual(rows["평균 4.67"]["rating"], "4.7 (3)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_reviews(self):
        cake = make_category()
        make_product("리뷰 없음", cake)
        make_product("숨김만 있음", cake, reviews=[(2, True)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["리뷰 없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만 있음"]["rating"], "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        make_product("리뷰 하나", make_category(), reviews=[5])
        self.assertEqual(by_name(list_rows(self.client))["리뷰 하나"]["rating"], "5.0 (1)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_link_to_detail(self):
        cake = make_category("케이크", "cake")
        make_product("케이크 하나", cake, slug="cake-001")
        make_product("케이크 둘", cake, slug="cake-002")
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["케이크 하나"]["href"], "/products/cake-001/")
        self.assertEqual(rows["케이크 둘"]["href"], "/products/cake-002/")
        response = self.client.get(rows["케이크 하나"]["href"])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "케이크 하나")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_next_request(self):
        cake = make_category()
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("변하는 재고", cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(by_name(list_rows(self.client))["변하는 재고"]["stock"], "7개")
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        self.assertEqual(by_name(list_rows(self.client))["변하는 재고"]["stock"], "12개")  # 8 + 4

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_next_request(self):
        product = make_product("변하는 리뷰", make_category(), reviews=[4])
        self.assertEqual(by_name(list_rows(self.client))["변하는 리뷰"]["rating"], "4.0 (1)")
        Review.objects.create(product=product, rating=2)
        self.assertEqual(by_name(list_rows(self.client))["변하는 리뷰"]["rating"], "3.0 (2)")  # (4 + 2) ÷ 2

    # 상품 상세의 평균 별점이 목록과 같게 보인다
    def test_d1_detail_rating_matches_rule(self):
        cake = make_category()
        shown = make_product("상세 별점", cake, slug="detail-rated", reviews=[4, 4, 5, 4, (1, True)])
        none = make_product("상세 리뷰 없음", cake, slug="detail-none")
        self.assertEqual(detail_rating(self.client, shown.slug), "4.3 (4)")  # 17 ÷ 4 = 4.25 → 4.3
        self.assertEqual(detail_rating(self.client, none.slug), "리뷰 없음")
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["상세 별점"]["rating"], "4.3 (4)")
        self.assertEqual(rows["상세 리뷰 없음"]["rating"], "리뷰 없음")
