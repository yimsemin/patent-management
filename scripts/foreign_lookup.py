"""해외 권리(US·JP·EP·CN·PCT)를 Google Patents에서 번호별로 조회해 서지·패밀리·법적 이벤트를 JSON으로 저장한다.

로그인·키가 필요 없고 표준 라이브러리만 쓴다. Google Patents의 상태는 추정이며 법적 정본이 아니므로
이 스크립트는 대장 값을 바꾸지 않고 비교 결과(flags)만 낸다. 공개 전 건은 조회되지 않는다.

명령:
  targets                 조회 대상(스냅샷의 비KR 권리)과 조회 방법을 보여 준다. 네트워크를 쓰지 않는다
  run [--h 20,29] [--refresh]  조회해 <evidence_root>/_index/foreign/foreign_lookup.json에 저장하고 요약표를 낸다
  show [--h N]            저장된 결과를 요약표로 다시 보여 준다(네트워크 없음)

결과 캐시는 <evidence_root>/_index/foreign/cache/에 두며 7일 안의 같은 문서는 다시 받지 않는다.
사람이 보는 속도로만 조회한다: 요청 사이 8~20초 무작위 대기, 실행 1회 최대 10회 요청, 429·503이면 즉시 중단하고
60분간 새 요청을 보내지 않는다(cooldown.json). 이미 결과가 있는 건은 다시 조회하지 않고 남은 건부터 이어 간다.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_catalog import configured_path, load_config, load_ledger_snapshot  # noqa: E402

BASE = "https://patents.google.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
CACHE_DAYS = 7
# 사람이 한 건씩 보는 속도로 조회한다. 차단을 피하는 것이 속도보다 우선이다.
MIN_DELAY, MAX_DELAY = 8.0, 20.0  # 요청 사이 무작위 대기(초)
MAX_REQUESTS = 10  # 한 번의 실행에서 보낼 최대 네트워크 요청 수
COOLDOWN_MINUTES = 60  # 차단(429·503)을 받은 뒤 새 요청을 보내지 않는 시간
EXPIRED = ("expired", "lapsed", "ceased", "revoked")
WITHDRAWN = ("withdrawn", "abandoned", "rejected", "refused")


class Blocked(RuntimeError):
    """Google이 요청을 제한했다. 같은 요청을 반복하지 않고 즉시 중단한다."""


class Budget:
    """실행 한 번의 요청 수 예산과 사람 같은 대기를 관리한다."""

    def __init__(self, limit: int) -> None:
        self.left = limit
        self.sent = 0

    def spend(self) -> None:
        if self.left <= 0:
            raise RuntimeError("이번 실행의 요청 예산을 모두 썼습니다. 시간을 두고 --h로 남은 건만 다시 실행하세요.")
        if self.sent:
            time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))
        self.left -= 1
        self.sent += 1


BUDGET = Budget(MAX_REQUESTS)


def strip(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def http_get(url: str) -> tuple[int, bytes]:
    """요청 1회. 자동 재시도는 하지 않는다. 429·503은 차단 신호이므로 즉시 Blocked를 올린다."""
    BUDGET.spend()
    try:
        request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return 404, b""
        if error.code in (429, 503):
            raise Blocked(f"HTTP {error.code}: Google이 요청을 제한했습니다") from error
        raise RuntimeError(f"요청 실패: HTTP {error.code}") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"요청 실패: {error}") from error


def search(query: str) -> list[dict]:
    """Google Patents 검색(xhr/query)의 첫 쪽 결과. 번호 조회가 가장 빠르다."""
    url = f"{BASE}/xhr/query?url={urllib.parse.quote('q=' + query, safe='')}&exp="
    status, body = http_get(url)
    if status != 200:
        return []
    data = json.loads(body)
    clusters = data.get("results", {}).get("cluster") or []
    rows = (clusters[0].get("result") if clusters else None) or []
    return [
        {"publication_number": row["patent"].get("publication_number"), "filing_date": row["patent"].get("filing_date")}
        for row in rows
    ]


def first(pattern: str, text: str, flags: int = 0) -> str:
    match = re.search(pattern, text, flags)
    return strip(match.group(1)) if match else ""


def section(text: str, heading: str, span: int = 6000) -> str:
    index = text.find(heading)
    return text[index : index + span] if index >= 0 else ""


def parse_page(page: str, docid: str) -> dict:
    date_re = r'datetime="(\d{4}-\d{2}-\d{2})"'
    timeline = []
    for block in re.split(r'<dd itemprop="events"', page)[1:]:
        block = block.split("</dd>")[0]
        day = first(date_re, block)
        if not day:
            continue
        timeline.append(
            {
                "date": day,
                "title": first(r'itemprop="title">(.*?)</span>', block),
                "type": first(r'itemprop="type">(.*?)</span>', block),
            }
        )
    legal = []
    for row in re.findall(r'<tr itemprop="legalEvents".*?</tr>', page, re.S):
        legal.append(
            {
                "date": first(date_re, row),
                "code": first(r'itemprop="code">(.*?)</td>', row),
                "title": first(r'<td itemprop="title">(.*?)</td>', row),
                "text": " | ".join(strip(v) for v in re.findall(r'itemprop="value">(.*?)</span>', row, re.S)),
            }
        )
    family = []
    for block in re.findall(r'<tr itemprop="applications".*?</tr>', page, re.S):
        family.append(
            {
                "application_number": first(r'itemprop="applicationNumber">(.*?)</span>', block),
                "status": first(r'itemprop="ifiStatus">(.*?)</span>', block),
                "expiration": first(r'itemprop="ifiExpiration">(.*?)</span>', block),
                "publication": first(r'itemprop="representativePublication">(.*?)</span>', block),
            }
        )
    priority_text = section(page, "Applications Claiming Priority", 4000).split("<h2>Publications")[0]
    priority_claims = [
        strip(cell)
        for cell in re.findall(r"<td[^>]*>(.*?)</td>", priority_text, re.S)[::4]
        if strip(cell)
    ]
    country_text = section(page, "Country Status", 5000).split("Families Citing")[0]
    countries = sorted(set(re.findall(r"\b([A-Z]{2})\s*\(\s*\d+\s*\)", strip(country_text))))
    also = sorted(set(re.findall(r"\b([A-Z]{2}\d[\dA-Z]*[A-Z]\d?)\b", strip(section(page, "Also Published As", 3000).split("Similar Documents")[0]))))
    expiration = next((e for e in timeline if "expiration" in e["title"].lower()), None)
    return {
        "docid": docid,
        "title": first(r'<meta name="DC\.title" content="([^"]*)"', page),
        "application_number": first(r'<dd itemprop="applicationNumber">(.*?)</dd>', page),
        "priority_date": first(r'itemprop="priorityDate" ' + date_re, page),
        "filing_date": first(r'itemprop="filingDate" ' + date_re, page),
        "publication_date": first(r'itemprop="publicationDate" ' + date_re, page),
        "assignee_current": [strip(v) for v in re.findall(r'itemprop="assigneeCurrent"[^>]*>(.*?)</dd>', page, re.S)],
        "assignee_original": [strip(v) for v in re.findall(r'itemprop="assigneeOriginal"[^>]*>(.*?)</dd>', page, re.S)],
        "google_status": first(r'itemprop="legalStatusIfi"[^>]*>\s*<span itemprop="status">(.*?)</span>', page, re.S),
        "expiration_estimate": expiration,
        "claims_count": len(set(re.findall(r'id="CLM-(\d+)"', page))),
        "family_id": first(r"Family ID=(\d+)", page),
        "family_applications": family,
        "priority_claims": priority_claims,
        "country_status": countries,
        "also_published_as": also,
        "timeline": timeline,
        "legal_events": legal,
    }


def fetch_doc(docid: str, cache_dir: Path, refresh: bool) -> tuple[dict | None, bool]:
    """(결과, 네트워크 사용 여부). 404면 (None, True)."""
    cache = cache_dir / f"{docid}.json"
    if cache.is_file() and not refresh:
        saved = json.loads(cache.read_text(encoding="utf-8"))
        age = datetime.datetime.now() - datetime.datetime.fromisoformat(saved["fetched_at"])
        if age.days < CACHE_DAYS:
            return saved["parsed"], False
    status, body = http_get(f"{BASE}/patent/{docid}/en")
    if status == 404:
        return None, True
    parsed = parse_page(body.decode("utf-8", "replace"), docid)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(
        json.dumps({"fetched_at": datetime.datetime.now().isoformat(timespec="seconds"), "parsed": parsed}, ensure_ascii=False),
        encoding="utf-8",
    )
    return parsed, True


def seeds(right: dict) -> list[tuple[str, str]]:
    """('doc', 문서ID) 또는 ('search', 질의, 선호 접두어) 후보. 위에서부터 시도한다."""
    country = right["country"]
    number = (right.get("application_number") or "").strip()
    registration = re.sub(r"\D", "", right.get("registration_number") or "")
    digits = re.sub(r"\D", "", number.split(".")[0])
    out: list[tuple[str, str]] = []
    if country in ("US", "JP") and registration:
        out += [("doc", f"{country}{registration}B2"), ("doc", f"{country}{registration}B1")]
    if country == "US" and digits:
        out.append(("search", f"US{digits}|US"))
    elif country == "JP" and digits:
        out.append(("search", f"JP{digits}|JP"))
    elif country in ("EU", "EP") and digits:
        body = digits[2:] if len(digits) == 10 and digits[:2] in ("19", "20") else digits
        out.append(("search", f"EP{body}|EP"))
    elif country == "CN" and digits:
        out.append(("search", f"CN{digits}|CN"))
    elif country == "PCT":
        match = re.match(r"PCT/([A-Z]{2})(\d{4})/(\d+)", number)
        if match:
            out.append(("search", f"{match.group(1)}{match.group(2)}{match.group(3)}|WO"))
    return out


def resolve(right: dict, cache_dir: Path, refresh: bool) -> dict:
    record = {"h": right["h_number"], "country": right["country"], "ledger_number": right.get("application_number"), "found": False}
    candidates = seeds(right)
    if not candidates:
        record["note"] = "조회 방법 없음(지원하지 않는 국가 또는 번호 형식)"
        return record
    for kind, value in candidates:
        if kind == "doc":
            parsed, _ = fetch_doc(value, cache_dir, refresh)
            record["query"] = value
        else:
            query, prefix = value.split("|")
            hits = search(query)
            record["query"] = f"q={query}"
            picked = next((h for h in hits if (h["publication_number"] or "").startswith(prefix)), None)
            if not picked:
                continue
            parsed, _ = fetch_doc(picked["publication_number"], cache_dir, refresh)
        if parsed:
            record.update({"found": True, "parsed": parsed, "url": f"{BASE}/patent/{parsed['docid']}/en"})
            return record
    record["note"] = "Google Patents에서 찾지 못함(미공개 또는 미수록 가능)"
    return record


def status_group(text: str) -> str:
    lowered = (text or "").lower()
    if any(word in lowered for word in EXPIRED):
        return "소멸"
    if any(word in lowered for word in WITHDRAWN):
        return "취하·포기"
    if "active" in lowered or "pending" in lowered:
        return "유효"
    return "기타"


def flags(right: dict, record: dict) -> list[str]:
    out: list[str] = []
    if not record["found"]:
        return out
    parsed = record["parsed"]
    ledger = right.get("status") or ""
    google = status_group(parsed["google_status"])
    if ledger in ("등록", "출원") and google in ("소멸", "취하·포기"):
        out.append(f"상태 불일치 후보: 대장 {ledger} / Google {parsed['google_status']}")
    if ledger in ("소멸", "거절/취하", "기한만료") and google == "유효":
        out.append(f"상태 불일치 후보: 대장 {ledger} / Google {parsed['google_status']}")
    if not right.get("claim_count") and parsed["claims_count"]:
        out.append(f"청구항 수 확인 가능: {parsed['claims_count']}")
    expiry = parsed.get("expiration_estimate")
    if right.get("expiration_date") and expiry and expiry["date"] != right["expiration_date"]:
        out.append(f"만료일 차이: 대장 {right['expiration_date']} / Google 추정 {expiry['date']}")
    events = [e for e in parsed["legal_events"] if "lapse" in (e["title"] + e["text"]).lower() or "annual fees" in e["text"].lower()]
    if events:
        out.append("소멸·미납 이벤트: " + ", ".join(f"{e['date']} {e['title']}" for e in events[:2]))
    return out


def summary_rows(rights: dict[int, dict], records: list[dict]) -> list[str]:
    lines = []
    for record in records:
        right = rights.get(record["h"], {})
        if record["found"]:
            parsed = record["parsed"]
            expiry = (parsed.get("expiration_estimate") or {}).get("date", "")
            lines.append(
                f"h{record['h']:<3}{record['country']:<4}{parsed['docid']:<16}Google={parsed['google_status'] or '-':<22}"
                f"우선일={parsed['priority_date'] or '-':<11}청구항={parsed['claims_count'] or '-':<4}만료추정={expiry or '-'}"
            )
            for flag in flags(right, record):
                lines.append(f"      ! {flag}")
        else:
            lines.append(f"h{record['h']:<3}{record['country']:<4}{record.get('ledger_number') or '-':<24}{record.get('note', '')}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["targets", "run", "show"])
    parser.add_argument("--h", help="쉼표로 구분한 h번호")
    parser.add_argument("--refresh", action="store_true", help="7일 캐시를 무시한다")
    args = parser.parse_args()

    config = load_config()
    evidence = configured_path(config["paths"]["evidence_root"]).resolve()
    base_dir = evidence / "_index" / "foreign"
    result_path = base_dir / "foreign_lookup.json"
    snapshot = load_ledger_snapshot(evidence)
    wanted = {int(v) for v in args.h.split(",")} if args.h else None
    rights = {r["h_number"]: r for r in snapshot["rights"] if r["country"] != "KR" and (wanted is None or r["h_number"] in wanted)}

    if args.command == "targets":
        for h, right in sorted(rights.items()):
            print(f"h{h:<3}{right['country']:<4}{right.get('application_number') or '-':<22}{seeds(right)}")
        return 0
    if args.command == "show":
        saved = json.loads(result_path.read_text(encoding="utf-8"))
        print(f"조회일 {saved['run_at']}")
        print("\n".join(summary_rows(rights, [r for r in saved["records"] if r["h"] in rights])))
        return 0

    base_dir.mkdir(parents=True, exist_ok=True)
    cooldown_path = base_dir / "cooldown.json"
    if cooldown_path.is_file():
        until = datetime.datetime.fromisoformat(json.loads(cooldown_path.read_text(encoding="utf-8"))["blocked_until"])
        if datetime.datetime.now() < until:
            print(f"Google 차단 대기 중입니다. {until:%Y-%m-%d %H:%M} 이후에 다시 실행하세요. 요청을 보내지 않았습니다.")
            return 2
    saved = {r["h"]: r for r in json.loads(result_path.read_text(encoding="utf-8"))["records"]} if result_path.is_file() else {}

    def save() -> None:
        payload = {
            "run_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "source": "Google Patents(비공식, 추정)",
            "records": sorted(saved.values(), key=lambda r: r["h"]),
        }
        result_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    def done(record: dict | None) -> bool:
        return bool(record) and (record["found"] or str(record.get("note", "")).startswith("Google Patents에서 찾지 못함"))

    pending = [h for h in sorted(rights) if wanted or args.refresh or not done(saved.get(h))]
    print(f"대상 {len(rights)}건 중 조회할 {len(pending)}건, 이번 실행 요청 예산 {MAX_REQUESTS}회, 요청 간격 {MIN_DELAY:.0f}~{MAX_DELAY:.0f}초")
    stopped = ""
    for h in pending:
        right = rights[h]
        try:
            saved[h] = resolve(right, base_dir / "cache", args.refresh)
            save()
        except Blocked as error:
            blocked_until = datetime.datetime.now() + datetime.timedelta(minutes=COOLDOWN_MINUTES)
            cooldown_path.write_text(json.dumps({"blocked_until": blocked_until.isoformat(timespec="seconds")}), encoding="utf-8")
            stopped = f"{error}. {COOLDOWN_MINUTES}분간 요청하지 않습니다(재개 {blocked_until:%H:%M} 이후). 지금까지 결과는 저장했습니다."
            break
        except RuntimeError as error:
            stopped = f"중단: {error}"
            break
    all_rights = {r["h_number"]: r for r in snapshot["rights"]}
    print("\n".join(summary_rows(all_rights, sorted(saved.values(), key=lambda r: r["h"]))))
    remaining = [h for h in pending if not done(saved.get(h))]
    if remaining:
        print(f"남은 건: {', '.join('h' + str(h) for h in remaining)}")
    if stopped:
        print(stopped)
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
