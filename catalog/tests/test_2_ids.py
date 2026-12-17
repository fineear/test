"""ID 검사: PICKUP 밖 영역(CATALOG · PRICING · COMMON)의 매핑과 테스트 주석. 문제 1 · 2 · 3 같은 기준이다.

매핑(`notes/FEATURE_MAP.md`)과 테스트 주석 두 줄(`# 기능:` · `# 경우:`)이 서로 맞는지 본다.
공통 로직은 `catalog/tests/ids.py`. 검사기 자신이 가짜 매핑의 잘못을 잡는지도 여기서 확인한다.
가짜 매핑 · 가짜 테스트 파일은 문자열 조각을 이어 만든다(테스트 소스를 삼중따옴표 문자열에 넣지 않는다 —
스캐너가 `def test_`로 오인한다).
"""

import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from catalog.tests import ids

FEATURE = "가짜 기능"
CASE = "입력 하나 → 정답 하나"
TID = "T-PRICING-001-FUNC-001"


def _outside_pickup(domain):
    return domain != "PICKUP"


def _map(*rows):
    """가짜 매핑. 행 = dict(fid, tests, code, label, name, number)."""
    lines = ["| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 | 라벨 |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            "| {fid} | {name} | {code} | {tests} | {number} | {label} |".format(
                fid=r["fid"],
                name=r.get("name", FEATURE),
                code=r.get("code", "`catalog/views.py:product_list`"),
                tests=r.get("tests", ""),
                number=r.get("number", "P1"),
                label=r.get("label", "`catalog.tests.test_9_features`"),
            )
        )
    return "\n".join(lines)


def _tests(tid=TID, name="test_9_features.test_a", case=CASE):
    return f"{tid} → `{name}` ({case})"


def _entry(tid=TID, fid="F-PRICING-001", name=FEATURE, number="P1", case=CASE, comment=True, required=True):
    """가짜 테스트 주석 읽은 결과."""
    found = {"name": name, "number": number, "fid": fid, "tid": tid} if comment else None
    return {"app": "catalog", "required": required, "comment": found, "case": case}


GOOD_INDEX = {("test_9_features", "test_a"): _entry()}


def _row(**kw):
    return dict(fid="F-PRICING-001", tests=_tests(), **kw)


class RepoIdTest(SimpleTestCase):
    def test_mapping_and_comments_match(self):
        problems = ids.check_repo(_outside_pickup)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_problem_1_tests_follow_the_same_rule(self):
        index = ids.scan_tests()
        problem_1 = {k: v for k, v in index.items() if k[0] in ("test_1_features", "test_1_problem", "test_smoke")}
        self.assertEqual(len(problem_1), 20)
        for key, entry in problem_1.items():
            self.assertTrue(entry["required"], key)
            self.assertIsNotNone(entry["comment"], key)
            self.assertIsNotNone(entry["case"], key)


class CheckerSelfTest(SimpleTestCase):
    """가짜 매핑 · 가짜 주석으로 검사기가 잡는 경우와 통과시키는 경우를 확인한다."""

    def run_check(self, rows, index=None):
        return ids.check(ids.parse_map(_map(*rows)), GOOD_INDEX if index is None else index, _outside_pickup)

    def assertCaught(self, problems, text):
        self.assertTrue(any(text in p for p in problems), problems)

    # --- 통과하는 경우
    def test_good_mapping_passes(self):
        self.assertEqual(self.run_check([_row()]), [])

    def test_empty_test_cell_is_skipped(self):
        self.assertEqual(self.run_check([dict(fid="F-PRICING-001", tests="")], index={}), [])

    def test_case_with_parentheses_and_middle_dot_passes(self):
        case = "식빵(2) 「우유」, 케이크(1) 「호두」·「녹차」 → 녹차, 호두, 우유"
        index = {("test_9_features", "test_a"): _entry(case=case)}
        self.assertEqual(self.run_check([dict(fid="F-PRICING-001", tests=_tests(case=case))], index), [])

    def test_second_test_without_module_prefix_passes(self):
        tests = _tests() + " · " + _tests("T-PRICING-001-FUNC-002", "test_b", "둘째 입력 → 둘째 정답")
        index = {
            ("test_9_features", "test_a"): _entry(),
            ("test_9_features", "test_b"): _entry("T-PRICING-001-FUNC-002", case="둘째 입력 → 둘째 정답"),
        }
        self.assertEqual(self.run_check([dict(fid="F-PRICING-001", tests=tests)], index), [])

    # --- ID · 매핑
    def test_bad_feature_id_format(self):
        self.assertCaught(self.run_check([dict(fid="F-PRICING-1", tests="")]), "기능 ID 형식")

    def test_duplicate_feature_id(self):
        problems = self.run_check([dict(fid="F-COMMON-001"), dict(fid="F-COMMON-001")])
        self.assertCaught(problems, "기능 ID가 중복")

    def test_bad_test_id_format_and_mismatch(self):
        tests = _tests("T-PRICING-001-FUNC-1") + " · " + _tests("T-COMMON-001-FUNC-001", "test_a")
        problems = self.run_check([dict(fid="F-PRICING-001", tests=tests)])
        self.assertCaught(problems, "테스트 ID 형식")
        self.assertCaught(problems, "영역 · 번호가 기능과 다르다")

    def test_duplicate_test_id(self):
        rows = [_row(), dict(fid="F-PRICING-002", tests=_tests())]
        self.assertCaught(self.run_check(rows), "테스트 ID가 중복")

    def test_function_name_not_in_test_file(self):
        rows = [dict(fid="F-PRICING-001", tests=_tests(name="test_9_features.test_nope"))]
        self.assertCaught(self.run_check(rows), "매핑의 테스트가 없다")

    def test_unreadable_test_cell(self):
        rows = [dict(fid="F-PRICING-001", tests=_tests() + " · 엉뚱한 글")]
        self.assertCaught(self.run_check(rows), "테스트 칸을 읽을 수 없다")

    # --- 주석 ↔ 매핑
    def test_comment_ids_name_and_number_must_match_mapping(self):
        for field, value, text in (
            ("tid", "T-PRICING-001-FUNC-002", "테스트 ID"),
            ("fid", "F-PRICING-002", "기능 ID"),
            ("name", "다른 기능 이름", "기능 이름"),
            ("number", "P9", "검증 기준 번호"),
        ):
            with self.subTest(field=field):
                entry = _entry()
                entry["comment"][field] = value
                problems = self.run_check([_row()], {("test_9_features", "test_a"): entry})
                self.assertCaught(problems, f"주석의 {text}")

    def test_missing_feature_comment_line(self):
        index = {("test_9_features", "test_a"): _entry(comment=False)}
        self.assertCaught(self.run_check([_row()], index), "형식이 아니다")
        self.assertCaught(self.run_check([], index), "주석 두 줄이 없거나")

    def test_missing_case_line(self):
        index = {("test_9_features", "test_a"): _entry(case=None)}
        self.assertCaught(self.run_check([_row()], index), "`# 경우:")

    def test_case_differs_from_mapping(self):
        index = {("test_9_features", "test_a"): _entry(case="다른 입력 → 다른 정답")}
        self.assertCaught(self.run_check([_row()], index), "주석의 경우")

    def test_mapping_without_case_parentheses(self):
        rows = [dict(fid="F-PRICING-001", tests=f"{TID} → `test_9_features.test_a`")]
        self.assertCaught(self.run_check(rows), "경우 → 정답」 괄호가 없다")

    def test_comment_id_not_in_mapping(self):
        self.assertCaught(self.run_check([]), "매핑에 없다")

    def test_unmapped_tests_in_non_required_module_are_ignored(self):
        index = {("test_9_ids", "test_a"): _entry(comment=False, case=None, required=False)}
        self.assertEqual(self.run_check([], index), [])

    # --- 코드 · 라벨
    def test_code_file_missing(self):
        self.assertCaught(self.run_check([_row(code="`catalog/no_such_file.py`")]), "코드 파일이 없다")

    def test_code_function_missing(self):
        self.assertCaught(self.run_check([_row(code="`catalog/views.py:no_such_func`")]), "함수가 없다")

    def test_label_module_or_pattern_missing(self):
        self.assertCaught(self.run_check([_row(label="`catalog.tests.test_8_nope`")]), "테스트 모듈이 없다")
        self.assertCaught(self.run_check([_row(label="`catalog.tests.test_9_features -k test_zzz_`")]), "-k 글자")

    def test_empty_code_and_label_cells(self):
        problems = self.run_check([_row(code="", label="")])
        self.assertCaught(problems, "코드 칸이 비어")
        self.assertCaught(problems, "라벨 칸이 비어")


class ScanTestsSelfTest(SimpleTestCase):
    """테스트 파일에서 주석 두 줄을 읽는 부분을 가짜 파일로 확인한다."""

    def scan(self, *source_lines, filename="test_9_features.py"):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / filename).write_text("\n".join(source_lines) + "\n", encoding="utf-8")
            return ids.scan_tests({"catalog": folder})

    def test_reads_two_comment_lines(self):
        index = self.scan(
            f"    # 기능: {FEATURE} (P1) · F-PRICING-001 · {TID}",
            f"    # 경우: {CASE}",
            "    def test_a(self):",
            "        pass",
        )
        entry = index[("test_9_features", "test_a")]
        self.assertEqual(entry["comment"], {"name": FEATURE, "number": "P1", "fid": "F-PRICING-001", "tid": TID})
        self.assertEqual(entry["case"], CASE)
        self.assertTrue(entry["required"])

    def test_old_single_line_comment_is_not_enough(self):
        index = self.scan(f"    # {FEATURE}", "    def test_a(self):", "        pass")
        entry = index[("test_9_features", "test_a")]
        self.assertIsNone(entry["comment"])
        self.assertIsNone(entry["case"])

    def test_case_line_in_wrong_order_is_not_read(self):
        index = self.scan(
            f"    # 경우: {CASE}",
            f"    # 기능: {FEATURE} (P1) · F-PRICING-001 · {TID}",
            "    def test_a(self):",
            "        pass",
        )
        entry = index[("test_9_features", "test_a")]
        self.assertIsNone(entry["comment"])
        self.assertIsNone(entry["case"])

    def test_ids_module_is_not_required(self):
        index = self.scan("    def test_a(self):", "        pass", filename="test_9_ids.py")
        self.assertFalse(index[("test_9_ids", "test_a")]["required"])
