"""기능 · 테스트 ID 검사의 공통 로직.

`notes/FEATURE_MAP.md`(매핑)와 테스트 파일 주석이 어긋나지 않았는지 본다. 문제 1 · 2 · 3 모두 같은 기준이다.
검사 테스트는 `catalog/tests/test_2_ids.py`(PICKUP 밖 영역)와 `reservations/tests/test_3_ids.py`(PICKUP)다.

테스트 바로 위에는 주석 두 줄이 있어야 한다.

    # 기능: 기능 이름 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 입력 → 정답

잡는 것
- ID 형식: `F-{DOMAIN}-{NNN}` · `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}` (테스트 ID의 영역 · 앞 번호가 기능 ID와 같다)
- 중복 기능 ID · 중복 테스트 ID
- 매핑의 테스트 이름(함수)이 테스트 파일에 없다
- 주석의 기능 이름 · 검증 기준 번호 · 기능 ID · 테스트 ID가 매핑과 다르다
- 주석 두 줄이 없거나 형식이 아니다, 「경우」 줄이 없다, 「경우」가 매핑 괄호의 「경우 → 정답」과 다르다
- 주석의 테스트 ID가 매핑에 없다(매핑에 안 적힌 테스트)
- 「코드」 칸의 파일 · 함수가 없다, 「라벨」 칸이 실제 테스트를 가리키지 않는다

건너뛰는 것: 테스트 칸이 빈 행. ID 검사 테스트 자신(`test_N_ids.py`)은 매핑 대상이 아니다.
"""

import re
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
MAP_PATH = APP_DIR / "notes" / "FEATURE_MAP.md"
TEST_DIRS = {"catalog": APP_DIR / "catalog" / "tests", "reservations": APP_DIR / "reservations" / "tests"}

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FEATURE_RE = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
TEST_RE = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
FEATURE_COMMENT_RE = re.compile(r"^\s*#\s*기능:\s*(.+?)\s*\(([^)]*)\)\s*·\s*(F-\S+)\s*·\s*(T-\S+)\s*$")
CASE_COMMENT_RE = re.compile(r"^\s*#\s*경우:\s*(\S.*?)\s*$")
# 「T-ID → 테스트 이름 (경우 → 정답)」. 경우 안에는 괄호가 한 겹까지 들어갈 수 있다.
MAP_TEST_RE = re.compile(r"(T-[A-Z0-9-]+)\s*→\s*(\S+)(?:\s*\(((?:[^()]|\([^()]*\))*)\))?")
MAPPED_MODULE_RE = re.compile(r"^test_(\d+_(features|problem)|smoke)$")


def parse_map(text):
    """매핑 문서에서 기능 행을 읽는다.

    돌려주는 값: [{feature, name, number, domain, code, labels, tests: [(테스트 ID, 모듈 또는 None, 함수 이름, 경우 또는 None)], errors}]
    """
    rows = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].startswith("F-"):
            continue
        row = {"feature": cells[0], "name": cells[1], "number": cells[4] if len(cells) > 4 else "", "tests": [], "errors": []}
        row["code"] = [c.split(":", 1) if ":" in c else [c, None] for c in re.findall(r"`([^`]+)`", cells[2])]
        row["labels"] = re.findall(r"`([^`]+)`", cells[5]) if len(cells) > 5 else []
        match = FEATURE_RE.match(cells[0])
        row["domain"] = match.group(1) if match else None
        cell = cells[3].replace("`", "")
        module = None
        for m in MAP_TEST_RE.finditer(cell):
            ref = m.group(2)
            if "." in ref:
                module, name = ref.rsplit(".", 1)
            else:
                name = ref  # 앞 테스트와 같은 모듈
            row["tests"].append((m.group(1), module, name, m.group(3).strip() if m.group(3) else None))
        leftover = MAP_TEST_RE.sub("", cell).replace("·", "").strip()
        if leftover:
            row["errors"].append(f"{cells[0]}: 테스트 칸을 읽을 수 없다: {leftover!r}")
        rows.append(row)
    return rows


def scan_tests(test_dirs=None):
    """테스트 파일에서 `def test_` 바로 위 주석 두 줄을 읽는다.

    돌려주는 값: {(모듈, 이름): {app, required, comment: {name, number, fid, tid} 또는 None, case: 문자열 또는 None}}
    """
    index = {}
    for app, folder in (test_dirs or TEST_DIRS).items():
        for path in sorted(Path(folder).glob("test_*.py")):
            module = path.stem
            required = bool(MAPPED_MODULE_RE.match(module))
            lines = path.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines):
                d = re.match(r"^\s*def (test_\w+)\(", line)
                if not d:
                    continue
                case = comment = None
                if i >= 1 and (c := CASE_COMMENT_RE.match(lines[i - 1])):
                    case = c.group(1)
                if i >= 2 and (f := FEATURE_COMMENT_RE.match(lines[i - 2])):
                    comment = dict(zip(("name", "number", "fid", "tid"), f.groups()))
                index[(module, d.group(1))] = {"app": app, "required": required, "comment": comment, "case": case}
    return index


def _check_code_and_label(row, index, root):
    """「코드」 칸의 파일 · 함수가 있는지, 「라벨」 칸이 실제 테스트를 가리키는지 본다."""
    problems, fid = [], row["feature"]
    if not row["tests"]:
        return problems
    if not row["code"]:
        problems.append(f"{fid}: 코드 칸이 비어 있다")
    for path, func in row["code"]:
        file = Path(root) / path
        if not file.is_file():
            problems.append(f"{fid}: 코드 파일이 없다: {path}")
        elif func and f"def {func.rsplit('.', 1)[-1]}(" not in file.read_text(encoding="utf-8"):
            problems.append(f"{fid}: 코드 파일에 함수가 없다: {path}:{func}")
    if not row["labels"]:
        problems.append(f"{fid}: 라벨 칸이 비어 있다")
    for label in row["labels"]:
        module_path, _, pattern = label.partition(" -k ")
        module = module_path.strip().rsplit(".", 1)[-1]
        names = [name for (mod, name) in index if mod == module]
        if not names:
            problems.append(f"{fid}: 라벨의 테스트 모듈이 없다: {label}")
        elif pattern and not any(pattern.strip() in n for n in names):
            problems.append(f"{fid}: 라벨의 -k 글자에 맞는 테스트가 없다: {label}")
    return problems


def _check_comment(row, tid, module, name, map_case, entry):
    """매핑의 테스트 하나와 그 테스트 주석 두 줄을 맞춰 본다."""
    where = f"{tid}: {module}.{name}"
    problems = []
    comment = entry["comment"]
    if comment is None:
        problems.append(f"{where}: 바로 위 둘째 줄이 `# 기능: 이름 (번호) · F-… · T-…` 형식이 아니다")
    else:
        for label, got, want in (
            ("테스트 ID", comment["tid"], tid),
            ("기능 ID", comment["fid"], row["feature"]),
            ("기능 이름", comment["name"], row["name"]),
            ("검증 기준 번호", comment["number"], row["number"]),
        ):
            if got != want:
                problems.append(f"{where}: 주석의 {label}({got})가 매핑({want})과 다르다")
    if entry["case"] is None:
        problems.append(f"{where}: 바로 위 첫째 줄에 `# 경우: 입력 → 정답`이 없다")
    if map_case is None:
        problems.append(f"{where}: 매핑에 「경우 → 정답」 괄호가 없다")
    elif entry["case"] is not None and entry["case"] != map_case:
        problems.append(f"{where}: 주석의 경우({entry['case']})가 매핑({map_case})과 다르다")
    return problems


def check(rows, index, in_scope, root=APP_DIR):
    """문제 목록(문자열)을 돌려준다. 비어 있으면 통과. in_scope(영역 이름) → 이 검사가 맡는 영역인가."""
    problems = []
    seen_features, seen_tests = set(), set()
    for row in rows:
        if row["domain"] is not None and not in_scope(row["domain"]):
            continue
        fid = row["feature"]
        problems += row["errors"]
        if row["domain"] is None:
            problems.append(f"기능 ID 형식이 틀리다: {fid}")
        if fid in seen_features:
            problems.append(f"기능 ID가 중복이다: {fid}")
        seen_features.add(fid)
        problems += _check_code_and_label(row, index, root)
        for tid, module, name, map_case in row["tests"]:
            m = TEST_RE.match(tid)
            if not m:
                problems.append(f"{fid}: 테스트 ID 형식이 틀리다: {tid}")
            elif row["domain"] and (m.group(1) != row["domain"] or m.group(2) != fid[-3:]):
                problems.append(f"{fid}: 테스트 ID의 영역 · 번호가 기능과 다르다: {tid}")
            if tid in seen_tests:
                problems.append(f"테스트 ID가 중복이다: {tid}")
            seen_tests.add(tid)
            entry = index.get((module, name))
            if entry is None:
                problems.append(f"{tid}: 매핑의 테스트가 없다: {module}.{name}")
            elif entry["required"]:
                problems += _check_comment(row, tid, module, name, map_case, entry)
    for (module, name), entry in sorted(index.items()):
        if not entry["required"] or not in_scope("PICKUP" if entry["app"] == "reservations" else "CATALOG"):
            continue
        comment = entry["comment"]
        if comment is None:
            problems.append(f"테스트 주석 두 줄이 없거나 형식이 아니다: {module}.{name}")
        elif not _mapped_anywhere(rows, comment["tid"]):
            problems.append(f"테스트 주석의 ID가 매핑에 없다: {comment['tid']} ({module}.{name})")
    return problems


def _mapped_anywhere(rows, tid):
    return any(t[0] == tid for r in rows for t in r["tests"])


def check_repo(in_scope):
    return check(parse_map(MAP_PATH.read_text(encoding="utf-8")), scan_tests(), in_scope)
