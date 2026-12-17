"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products
from catalog.tests.pages import read_rows

MAX_QUERIES = 8


def count_queries(client, url="/products/"):
    client.get(url)  # 첫 요청의 준비 쿼리가 섞이지 않게 한 번 열어 둔다
    with CaptureQueriesContext(connection) as captured:
        response = client.get(url)
    return len(captured.captured_queries), response


class ProductListQueryTest(TestCase):
    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-009 · T-CATALOG-009-REG-001
    # 경우: 상품 5개 → 25개로 늘려도 쿼리 수 증가 0, 8개 이하
    def test_g1_query_count_independent_of_products(self):
        category = make_products(5)[0].category
        few, _ = count_queries(self.client)
        make_products(20, category=category)
        many, _ = count_queries(self.client)
        self.assertEqual(
            many,
            few,
            f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가). 증가가 0이어야 한다",
        )
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 → 쿼리 {many}개. {MAX_QUERIES}개 이하여야 한다")

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-009 · T-CATALOG-009-REG-002
    # 경우: 상품 25개 → 목록 25줄(자르기 · 페이지 나누기 없음)
    def test_g1_all_rows_still_shown(self):
        # 쿼리를 줄이려고 행을 자르거나 페이지를 나누면 안 된다(제약 1)
        category = make_products(5)[0].category
        make_products(20, category=category)
        _, response = count_queries(self.client)
        rows = read_rows(response.content)
        self.assertEqual(len(rows), 25, f"상품 25개 → 목록 {len(rows)}줄. 판매 중인 상품을 모두 보여야 한다")
