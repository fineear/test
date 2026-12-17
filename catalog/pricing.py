"""회원가 계산을 한 곳에 둔다. 모든 화면(목록 · 상세 · 장바구니 · 주문 · 헤더 배너)이 이 모듈을 쓴다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)을 설정에서 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다. 할인이 없으면 정가 그대로, 있으면 10원 미만을 버린다."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
