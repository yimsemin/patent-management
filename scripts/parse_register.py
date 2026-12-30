"""등록원부 PDF를 파싱해 연차료 납부이력, 존속기간, 청구항 수, 권리 이전, 원부 미반영 접수를 JSON으로 만든다.

사용: python scripts/parse_register.py [--out 경로] [--h 번호 ...]
입력은 배포 루트의 `1. 등록원부/등록원부_h{번호}_{등록번호}_{YYMMDD}.pdf`이며 권리별 최신 발급본만 읽는다.
출력 기본 위치는 `<evidence_root>/전수조사/<오늘>/등록원부_파싱.json`이다.
"""
from __future__ import annotations

import argparse
import datetime
import json
import logging
import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_catalog import configured_path, load_config  # noqa: E402

logging.disable(logging.CRITICAL)
warnings.filterwarnings("ignore")

FEE_RE = re.compile(
    r"제\s*(\d+)\s*-\s*(\d+)\s*년분\s*\(\s*(\d{4}\.\d{2}\.\d{2})\s*~\s*(\d{4}\.\d{2}\.\d{2})\s*\)\s*금\s*액\s*([\d,]+)\s*원\s*"
    r"((?:\([^)]*\)\s*)*)(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일\s*납입"
)
NAME_RE = re.compile(r"등록원부_h(\d+)_(.+?)_(\d{6})\.pdf$")
DATE_RE = r"\d{4}년 \d{2}월 \d{2}일"


def iso(text: str) -> str:
    year, month, day = re.match(r"(\d{4})년 (\d{2})월 (\d{2})일", text).groups()
    return f"{year}-{month}-{day}"


def parse_pdf(path: Path) -> dict:
    import pypdf

    reader = pypdf.PdfReader(str(path))
    flat = re.sub(r"\s+", " ", "\n".join((page.extract_text() or "") for page in reader.pages))
    fees = []
    for m in FEE_RE.finditer(flat):
        fees.append({
            "years": f"{int(m.group(1)):02d}~{int(m.group(2)):02d}",
            "period_start": m.group(3).replace(".", "-"),
            "period_end": m.group(4).replace(".", "-"),
            "amount": int(m.group(5).replace(",", "")),
            "note": re.sub(r"\s+", "", m.group(6)).strip("()") if m.group(6) else "",
            "paid": f"{m.group(7)}-{int(m.group(8)):02d}-{int(m.group(9)):02d}",
        })
    dates = re.search(rf"({DATE_RE}) ({DATE_RE}) 등록", flat)
    claims = re.search(rf"{DATE_RE} (?:-|{DATE_RE}) {DATE_RE} (\d+) ", flat)
    owner = re.search(r"\(최종권리자\)\s*(.+?)\s*\(", flat)
    transfers = []
    for m in re.finditer(
        rf"접수 연월일 : ({DATE_RE}) 접 수 번 호 : [\d-]+ 등록 의무자 : (.+?)\(.{{0,14}}\).*?등록 권리자 : (.+?)\(", flat
    ):
        transfers.append({"date": iso(m.group(1)), "from": m.group(2).strip(), "to": m.group(3).strip()})
    abandon = re.search(r"포 기 항 수 : (\d+) 포 기 항 : ([\d.,\s]+)", flat)
    pending_pos = flat.find("원부 미반영 등록접수 이력")
    pending = flat[pending_pos + 14:pending_pos + 140].strip(" >") if pending_pos >= 0 else ""
    annual = re.search(rf"\[연차 특허·등록료\]\s*납부서 심사중 ({DATE_RE}) 접수", flat)
    return {
        "pages": len(reader.pages),
        "registration_date": iso(dates.group(2)) if dates else None,
        "expiry_date": iso(dates.group(1)) if dates else None,
        "claims": int(claims.group(1)) if claims else None,
        "owner": owner.group(1).strip() if owner else None,
        "divisional": "(분할)" in flat,
        "partial_abandon": {"count": int(abandon.group(1)), "claims": abandon.group(2).strip()} if abandon else None,
        "transfers": transfers,
        "pending_filing": pending or None,
        "pending_annual_fee": iso(annual.group(1)) if annual else None,
        "fee_rows": len(fees),
        "year_tokens": len(re.findall(r"년분", flat)),
        "fees": fees,
    }


def latest_files(folder: Path) -> dict[int, tuple[str, Path]]:
    latest: dict[int, tuple[str, Path]] = {}
    for path in folder.glob("등록원부_h*.pdf"):
        m = NAME_RE.match(path.name)
        if not m:
            continue
        h, ymd = int(m.group(1)), m.group(3)
        if h not in latest or ymd > latest[h][0]:
            latest[h] = (ymd, path)
    return latest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", help="출력 JSON 경로")
    parser.add_argument("--h", type=int, nargs="+", help="특정 h번호만 파싱(출력 파일 또는 가장 최근 파싱 결과에 합친다)")
    args = parser.parse_args()
    config = load_config()
    root = configured_path(config["paths"]["deployment_root"]).resolve()
    evidence = configured_path(config["paths"]["evidence_root"]).resolve()
    folder = root / "1. 등록원부"
    files = latest_files(folder)
    if args.h:
        missing = sorted(set(args.h) - files.keys())
        if missing:
            numbers = ", ".join(f"h{h}" for h in missing)
            parser.error(f"등록원부 파일을 찾을 수 없습니다 ({numbers}). 확인 경로는 {folder}입니다.")
        files = {h: files[h] for h in args.h}

    result = {}
    for h, (ymd, path) in sorted(files.items()):
        parsed = parse_pdf(path)
        parsed.update({"file": path.name, "issued": f"20{ymd[:2]}-{ymd[2:4]}-{ymd[4:]}"})
        result[str(h)] = parsed
    out = Path(args.out) if args.out else evidence / "전수조사" / datetime.date.today().isoformat() / "등록원부_파싱.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    saved = result
    if args.h:  # 일부만 담긴 새 날짜 파일이 최신본으로 쓰이지 않도록 기존 결과에 합친다
        earlier = [] if args.out else sorted((evidence / "전수조사").glob(f"*/{out.name}"))
        base = out if out.exists() else (earlier[-1] if earlier else None)
        if base:
            saved = {**json.loads(base.read_text(encoding="utf-8")), **result}
    out.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
    flagged = [h for h, v in result.items() if v["fee_rows"] < v["year_tokens"]]
    pending = [h for h, v in result.items() if v["pending_filing"]]
    print(f"파싱 {len(result)}건, 연차 행 누락 의심 {len(flagged)}건 {flagged}, 원부 미반영 접수 {len(pending)}건 {pending}")
    print(f"출력: {out}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
