"""ID 검사: PICKUP(픽업 예약) 영역의 매핑과 테스트 주석.

공통 로직은 `catalog/tests/ids.py`, PICKUP 밖 영역과 검사기 자체 확인은 `catalog/tests/test_2_ids.py`.
"""

from django.test import SimpleTestCase

from catalog.tests import ids


def _pickup_only(domain):
    return domain == "PICKUP"


class PickupIdTest(SimpleTestCase):
    def test_mapping_and_comments_match(self):
        problems = ids.check_repo(_pickup_only)
        self.assertEqual(problems, [], "\n".join(problems))
