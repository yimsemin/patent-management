"""권리별 우선일, 패밀리 ID, 다음 절차 기한을 계산한다.

입력은 권리 스냅샷(`ledger_snapshot.json`)과 `<evidence_root>/_index/priority_procedure.json`이다.
후자는 특허로 출원·PCT 상세 조회와 로컬 PCT 출원서에서 사람이 갱신하는 입력 데이터이며 Git 제외 대상이다.

priority_procedure.json 형식:
  apps[식별번호] = {
    "claim": "Y" | "N" | "?",          우선권 주장 여부(?는 미확인)
    "priority": [[선출원번호, 선출원일], ...],
    "parent": 원출원번호,               분할출원일 때만
    "no_exam": true,                    심사청구일이 없을 때만
    "decision": {"kind": "등록결정" | "거절결정", "date": ..., "deadline": ...}
  }
  links = [[h번호, h번호, 근거], ...]   번호만으로 이어지지 않는 해외 국내단계·같은 명칭 패밀리

명령:
  show [--h N]   계산 결과 표
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_catalog import configured_path, load_config, load_ledger_snapshot  # noqa: E402

DATA_NAME = "priority_procedure.json"
EXAM_YEARS = 3  # 심사청구 기한: 출원일(분할출원은 원출원일)부터 3년
DIVISIONAL_EXAM_DAYS = 30  # 분할출원은 위 기한이 지나도 분할출원일부터 30일까지 청구할 수 있다(특허법 제59조 제3항)
NATIONAL_PHASE_MONTHS = 30  # PCT 국내단계 진입: 우선일(없으면 국제출원일)부터 30개월


def add_months(day: datetime.date, months: int) -> datetime.date:
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    last = (datetime.date(year + (month == 12), month % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(year, month, min(day.day, last))


def next_weekday(day: datetime.date) -> datetime.date:
    """토·일이면 다음 월요일. 공휴일은 반영하지 않는다."""
    return day + datetime.timedelta(days=(7 - day.weekday()) % 7) if day.weekday() >= 5 else day


def to_date(value) -> datetime.date | None:
    text = str(value or "")[:10]
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def load_data(evidence_root: Path) -> dict:
    path = evidence_root / "_index" / DATA_NAME
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"apps": {}, "links": []}


def families(rights: list[dict], data: dict) -> dict[int, str]:
    """선출원·원출원·수동 연결로 이어진 권리를 한 패밀리로 묶고 가장 먼저 출원된 권리의 번호로 이름 붙인다."""
    parent: dict = {}

    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(a, b):
        parent[find(a)] = find(b)

    apps = data.get("apps", {})
    for right in rights:
        app = right.get("application_number") or ""
        node = ("h", int(right["h_number"]))
        find(node)
        if app:
            union(node, ("app", app))
        info = apps.get(app, {})
        for number, _ in info.get("priority", []):
            union(node, ("app", number))
        if info.get("parent"):
            union(node, ("app", info["parent"]))
    for link in data.get("links", []):
        union(("h", int(link[0])), ("h", int(link[1])))

    groups: dict = {}
    for right in rights:
        groups.setdefault(find(("h", int(right["h_number"]))), []).append(right)
    result: dict[int, str] = {}
    for members in groups.values():
        first = min(members, key=lambda r: (str(r.get("application_date") or "9999"), int(r["h_number"])))
        for right in members:
            result[int(right["h_number"])] = f"F{int(first['h_number'])}"
    return result


def priority_of(right: dict, data: dict) -> tuple[str, datetime.date | None]:
    """(화면 표시값, 우선일). 주장 없음은 '없음', 확인하지 못한 건은 '미확인'."""
    info = data.get("apps", {}).get(right.get("application_number") or "", {})
    claim = info.get("claim", "?")
    if claim == "Y":
        dates = []
        for _, value in info.get("priority", []):
            date = to_date(value)
            if date is None:
                return "미확인", None
            dates.append(date)
        if dates:
            first = min(dates)
            return first.isoformat(), first
    if claim == "N":
        return "없음", None
    return "미확인", None


def exam_deadline(right: dict, data: dict, by_app: dict[str, dict]) -> datetime.date | None:
    """심사청구 기한. 원출원일을 확인할 수 없는 분할출원은 None."""
    apps = data.get("apps", {})
    filed = to_date(right.get("application_date"))
    number, seen = right.get("application_number") or "", set()
    while apps.get(number, {}).get("parent") and number not in seen:
        seen.add(number)
        number = apps[number]["parent"]
    base = to_date(by_app.get(number, {}).get("application_date")) if seen else filed
    if base is None or filed is None:
        return None
    deadline = add_months(base, 12 * EXAM_YEARS)
    return max(deadline, filed + datetime.timedelta(days=DIVISIONAL_EXAM_DAYS)) if seen else deadline


def next_step(right: dict, data: dict, by_app: dict[str, dict], priority_date: datetime.date | None,
              today: datetime.date, fee_filed: bool = False) -> tuple[str, str]:
    app = right.get("application_number") or ""
    info = data.get("apps", {}).get(app, {})
    country, status = right.get("country"), right.get("status")
    candidates: list[tuple[datetime.date, str]] = []

    if status == "등록" and to_date(right.get("annuity_due_date")):
        label = "연차 납부서 접수(반영 확인)" if fee_filed else "연차료 납부"
        candidates.append((next_weekday(to_date(right["annuity_due_date"])), label))
    decision = info.get("decision") or {}
    deadline = to_date(decision.get("deadline"))
    if country == "KR" and deadline:
        if decision.get("kind") == "등록결정" and status == "출원":
            candidates.append((deadline, "설정등록료 납부"))
        # 기한이 지나도 대장이 아직 `출원`이면 처리 결과를 확인해야 하므로 남긴다
        if decision.get("kind") == "거절결정" and (deadline >= today or status == "출원"):
            candidates.append((deadline, "거절결정 불복심판 청구"))
    if country == "KR" and status == "출원" and info.get("no_exam"):
        deadline = exam_deadline(right, data, by_app)
        if deadline is None:
            return "심사청구 기한 확인 필요", ""
        candidates.append((deadline, "심사청구"))
    if country == "PCT" and status == "출원":
        base = priority_date
        if info.get("claim") == "N":
            base = to_date(right.get("application_date"))
        if base is None:
            return "국내단계 진입 기한 확인 필요", ""
        return "국내단계 진입", add_months(base, NATIONAL_PHASE_MONTHS).isoformat()
    if not candidates:
        return "", ""
    day, label = min(candidates)
    return label, day.isoformat()


def compute(rights: list[dict], data: dict, today: datetime.date | None = None,
            fee_filed: set[int] | None = None) -> dict[int, dict]:
    """fee_filed: 연차 납부서가 접수되어 심사 중인 권리의 h번호(등록원부 미반영 접수이력)."""
    today = today or datetime.date.today()
    by_app = {r.get("application_number"): r for r in rights if r.get("application_number")}
    family = families(rights, data)
    result = {}
    for right in rights:
        h = int(right["h_number"])
        shown, priority_date = priority_of(right, data)
        step, step_date = next_step(right, data, by_app, priority_date, today, h in (fee_filed or set()))
        result[h] = {"family": family[h], "priority": shown, "step": step, "step_date": step_date}
    return result


def command_show(args) -> int:
    config = load_config()
    evidence = configured_path(config["paths"]["evidence_root"]).resolve()
    snapshot = load_ledger_snapshot(evidence)
    rights = sorted(snapshot["rights"], key=lambda r: int(r["h_number"]))
    result = compute(rights, load_data(evidence))
    for right in rights:
        h = int(right["h_number"])
        if args.h and h != args.h:
            continue
        item = result[h]
        print(f"h{h}\t{right.get('country')}\t{right.get('status')}\t{item['family']}\t{item['priority']}\t{item['step']}\t{item['step_date']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("show")
    show.add_argument("--h", type=int)
    show.set_defaults(func=command_show)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
