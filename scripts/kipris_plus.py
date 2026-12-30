"""KIPRIS Plus Open API 호출기: 월 호출 예산 방어, 응답 캐시, 대상 선정.

표준 라이브러리만 사용한다. 인증키는 환경변수 KIPRIS_PLUS_API_KEY로만 받는다.
호출 카운터와 응답 캐시는 <evidence_root>/_index/kipris_plus/ 아래에 저장한다(Git 제외).

명령:
  budget                      이번 달 호출 수와 남은 예산
  targets                     스냅샷에서 국내 출원번호가 있는 권리 목록(조회 후보)
  call <operation> [k=v ...]  임의 오퍼레이션 1회 호출(캐시 우선, 예산 확인)
  bibliography <출원번호>      서지 상세 조회(getBibliographyDetailInfoSearch)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_catalog import configured_path, load_config, load_ledger_snapshot  # noqa: E402

KEY_ENV = "KIPRIS_PLUS_API_KEY"
# 무료 한도(월 1,000회)의 80%. 한도 초과 시 차단인지 과금인지 미확인이라 보수적으로 둔다.
MONTHLY_BUDGET = 800
# 경로 철자 'Sevice'는 KIPRIS 원문 그대로다. 공식 명세로 재확인하지 못한 값(docs/KIPRIS_Plus_개발_인계.md).
BASE_URL = "https://plus.kipris.or.kr/openapi/rest/patUtiModInfoSearchSevice/"
TIMEOUT_SECONDS = 30


def work_dir(config: dict) -> Path:
    evidence = configured_path(config.get("paths", {}).get("evidence_root", "local/evidence"))
    folder = evidence / "_index" / "kipris_plus"
    (folder / "cache").mkdir(parents=True, exist_ok=True)
    return folder


def month_key() -> str:
    return date.today().strftime("%Y-%m")


def load_counter(folder: Path) -> dict:
    path = folder / "counter.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if data.get("month") != month_key():
        data = {"month": month_key(), "calls": 0}
    return data


def save_counter(folder: Path, data: dict) -> None:
    (folder / "counter.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def cache_path(folder: Path, operation: str, params: dict[str, str]) -> Path:
    request = json.dumps([operation, params], sort_keys=True).encode("utf-8")
    return folder / "cache" / f"{hashlib.sha256(request).hexdigest()}.xml"


def call(config: dict, operation: str, params: dict[str, str], refresh: bool = False) -> tuple[str, bool]:
    """(응답 본문, 실제 호출 여부). 같은 달 같은 요청은 캐시를 재사용한다."""
    folder = work_dir(config)
    cached = cache_path(folder, operation, params)
    if cached.is_file() and not refresh and cached.stat().st_mtime >= _month_start():
        return cached.read_text(encoding="utf-8"), False
    key = os.environ.get(KEY_ENV)
    if not key:
        raise SystemExit(f"환경변수 {KEY_ENV}가 없습니다. KIPRIS Plus 인증키를 등록한 뒤 다시 실행하세요.")
    counter = load_counter(folder)
    if counter["calls"] >= MONTHLY_BUDGET:
        raise SystemExit(f"이번 달 호출 예산 {MONTHLY_BUDGET}회를 모두 썼습니다. 다음 달 1일 이후 재개하세요.")
    # 응답 수신 여부와 무관하게 먼저 센다. 실패해도 서버에서는 호출로 셀 수 있다.
    counter["calls"] += 1
    save_counter(folder, counter)
    query = urllib.parse.urlencode({**params, "ServiceKey": key})
    url = f"{BASE_URL}{operation}?{query}"
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:
            body = response.read().decode("utf-8")
    except urllib.error.URLError as error:
        raise SystemExit(f"호출 실패({type(error).__name__}): 재시도 전에 원인을 확인하세요. 카운터는 이미 증가했습니다.")
    result_code = re.search(r"<successYN>(\w+)</successYN>|<resultCode>(\w+)</resultCode>", body)
    if result_code and (result_code.group(1) == "N" or (result_code.group(2) not in (None, "00"))):
        cached = cached.with_suffix(".error.xml")  # 오류 응답은 다음 조회에서 재사용하지 않는다
        print(f"경고: 오류 응답으로 보입니다 → {cached}", file=sys.stderr)
    cached.write_text(body, encoding="utf-8")
    return body, True


def _month_start() -> float:
    return datetime.combine(date.today().replace(day=1), datetime.min.time()).timestamp()


def cmd_budget(config: dict) -> None:
    counter = load_counter(work_dir(config))
    print(json.dumps({**counter, "budget": MONTHLY_BUDGET, "remaining": MONTHLY_BUDGET - counter["calls"]}, ensure_ascii=False))


def cmd_targets(config: dict, limit: int) -> None:
    snapshot = load_ledger_snapshot(configured_path(config["paths"]["evidence_root"]))
    items = [
        {k: r.get(k) for k in ("h_number", "status", "application_number", "registration_number", "missing_documents")}
        for r in snapshot.get("rights", [])
        if str(r.get("country", "")).upper() == "KR" and r.get("application_number")
    ]
    print(json.dumps({"basis_date": snapshot.get("basis_date"), "count": len(items), "items": items[:limit]}, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("budget")
    targets = sub.add_parser("targets")
    targets.add_argument("--limit", type=int, default=200)
    call_parser = sub.add_parser("call")
    call_parser.add_argument("operation")
    call_parser.add_argument("pairs", nargs="*", help="key=value")
    call_parser.add_argument("--refresh", action="store_true")
    bib = sub.add_parser("bibliography")
    bib.add_argument("application_number")
    args = parser.parse_args()
    config = load_config()

    if args.command == "budget":
        cmd_budget(config)
    elif args.command == "targets":
        cmd_targets(config, args.limit)
    elif args.command == "call":
        params = dict(pair.split("=", 1) for pair in args.pairs)
        body, live = call(config, args.operation, params, args.refresh)
        print(body)
        print("[실호출]" if live else "[캐시]", file=sys.stderr)
    else:
        number = re.sub(r"\D", "", args.application_number)
        body, live = call(config, "getBibliographyDetailInfoSearch", {"applicationNumber": number})
        print(body)
        print("[실호출]" if live else "[캐시]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
