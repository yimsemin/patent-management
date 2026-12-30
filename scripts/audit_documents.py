"""배포 문서(등록원부·특허본문·특허증·출원증)를 전수 점검한다.

점검: 파일명 규칙, 스냅샷의 h번호·식별번호 일치, PDF 열림, 본문 식별번호, 문서 유형(공개공보·등록공보·출원서·이미지 등),
동일 해시 중복, 권리별 문서 보유 매트릭스. 공보인데 `2. 특허본문` 밖에 있는 PDF(예: 6번 폴더)도 찾는다.

사용: python scripts/audit_documents.py [--out 경로]
출력 기본 위치는 `<evidence_root>/전수조사/<오늘>/문서점검.json`이다. 텍스트가 없는 이미지 PDF는 `이미지`로 분류하며 육안 확인이 필요하다.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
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

FOLDERS = {"1. 등록원부": "등록원부", "2. 특허본문": "특허본문", "3. 등록증": "특허증", "4. 출원증": "출원증"}
NAME_RE = re.compile(r"^(등록원부|특허본문|특허증|출원증)_h(\d+)_(.+?)(?:_(\d{6}))?(?:_codex|_agent)?\.pdf$")
# 공보 첫 쪽의 서지항목 (12). 거절결정서·의견서가 인용한 "공개특허공보"와 구분한다.
PUBLICATION_HEAD_RE = re.compile(r"\(12\)\s*(?:공개|등록)(?:특허|실용신안)(?:공보|公報)")


def norm(value) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", str(value or "")).upper()


def doc_type(text: str, is_form: bool) -> str:
    head = text[:1500]
    if not text.strip():
        return "이미지"
    if "공개특허공보" in head or "공개실용" in head:
        return "공개공보"
    if "등록특허공보" in head or "특허공보" in text[:800]:
        return "등록공보"
    if is_form:
        return "출원서"
    if text.lstrip().startswith(("【발명의 설명】", "【발명의 명칭】")):
        return "명세서만"
    return "기타"


def reconcile_missing(snapshot: dict, files: list[dict]) -> dict[str, list[str]]:
    """점검에서 문제가 발견되지 않은 문서종류를 `missing_documents`에서 뺀다.

    등록·소멸 권리의 특허본문은 등록공보(공고전문)일 때만 확보로 본다.
    """
    have: dict[int, dict[str, set[str]]] = {}
    for entry in files:
        if "h" in entry and not entry["issues"]:
            have.setdefault(entry["h"], {}).setdefault(entry["kind"], set()).add(entry.get("doctype", ""))
    resolved: dict[str, list[str]] = {}
    for right in snapshot["rights"]:
        missing = right.get("missing_documents") or []
        h = int(right["h_number"])
        remaining = []
        for kind in missing:
            doctypes = have.get(h, {}).get(kind, set())
            if kind == "특허본문" and (right.get("status") in ("등록", "소멸") or right.get("registration_number")):
                doctypes &= {"등록공보"}
            elif kind == "특허본문" and right.get("country", "KR") == "KR":
                doctypes &= {"공개공보", "출원서"}  # 통지서·명세서만으로는 확보가 아니다
            if doctypes:
                resolved.setdefault(str(h), []).append(kind)
            else:
                remaining.append(kind)
        if "missing_documents" in right:
            right["missing_documents"] = remaining
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", help="출력 JSON 경로")
    args = parser.parse_args()
    import pypdf

    config = load_config()
    root = configured_path(config["paths"]["deployment_root"]).resolve()
    evidence = configured_path(config["paths"]["evidence_root"]).resolve()
    snapshot = json.loads((evidence / "_index" / "ledger_snapshot.json").read_text(encoding="utf-8"))
    rights = {int(r["h_number"]): r for r in snapshot["rights"]}

    files = []
    for folder, kind in FOLDERS.items():
        for path in sorted((root / folder).glob("*")):
            if path.is_dir():
                continue
            entry = {"folder": folder, "name": path.name, "size": path.stat().st_size, "issues": []}
            m = NAME_RE.match(path.name)
            if not m:
                entry["issues"].append("파일명 규칙 불일치")
                files.append(entry)
                continue
            k, h, ident, ymd = m.group(1), int(m.group(2)), m.group(3), m.group(4)
            entry.update(kind=k, h=h, ident=ident, ymd=ymd)
            if k != kind:
                entry["issues"].append(f"폴더-종류 불일치 {k}")
            right = rights.get(h)
            candidates = {norm(ident)}
            if not right:
                entry["issues"].append("스냅샷에 없는 h번호")
            else:
                reg, app = right.get("registration_number"), right.get("application_number")
                if norm(ident) not in (norm(reg), norm(app)):
                    entry["issues"].append(f"식별번호 불일치(스냅샷 {reg or app})")
                candidates |= {norm(reg), norm(app)}
            for c in list(candidates):
                if c.startswith("10") and len(c) in (9, 13):
                    candidates.add(c[2:])
            candidates.discard("")
            try:
                reader = pypdf.PdfReader(str(path))
                limit = 12 if k in ("출원증", "등록원부", "특허증") else 4
                text = ""
                for i in range(min(len(reader.pages), limit)):
                    try:
                        text += reader.pages[i].extract_text() or ""
                    except Exception:
                        pass
                is_form = "서류명" in text and "특허출원서" in text
                entry.update(pages=len(reader.pages), doctype=doc_type(text, is_form))
                meta = reader.metadata or {}
                entry["author"] = str(meta.get("/Author", ""))[:30]
                nt = norm(text)
                entry["id_in_text"] = any(c in nt for c in candidates) if nt else None
                if not nt:
                    entry["issues"].append("텍스트 추출 불가(이미지 PDF, 육안 확인 필요)")
                elif not entry["id_in_text"]:
                    entry["issues"].append("출원서 원본(번호 미기재)" if is_form else "본문에 식별번호 없음")
            except Exception as exc:  # 손상 파일
                entry["issues"].append(f"PDF 열기 실패: {type(exc).__name__}")
            entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            files.append(entry)

    by_hash = collections.defaultdict(list)
    for e in files:
        if "sha256" in e:
            by_hash[e["sha256"]].append(f"{e['folder']}/{e['name']}")
    dups = [v for v in by_hash.values() if len(v) > 1]

    # 공보인데 특허본문 폴더 밖에 있는 PDF
    misplaced = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and p.name not in FOLDERS):
        for path in folder.glob("*.pdf"):
            try:
                text = pypdf.PdfReader(str(path)).pages[0].extract_text() or ""
            except Exception:
                continue
            if PUBLICATION_HEAD_RE.search(text[:1500]):
                misplaced.append(f"{folder.name}/{path.name}")

    have = collections.defaultdict(set)
    for e in files:
        if "h" in e:
            have[e["h"]].add(e["kind"])
    matrix = [{"h": h, "country": r.get("country"), "status": r.get("status"), "docs": sorted(have.get(h, []))}
              for h, r in sorted(rights.items())]
    out = Path(args.out) if args.out else evidence / "전수조사" / datetime.date.today().isoformat() / "문서점검.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"files": files, "dups": dups, "misplaced_publications": misplaced, "matrix": matrix},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    resolved = reconcile_missing(snapshot, files)
    if resolved:
        (evidence / "_index" / "ledger_snapshot.json").write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    flagged = [e for e in files if e["issues"]]
    kinds = collections.Counter((e.get("kind"), e.get("doctype")) for e in files)
    print(f"파일 {len(files)}건, 이슈 {len(flagged)}건, 중복 그룹 {len(dups)}건, 공보 오배치 {len(misplaced)}건")
    for key, count in sorted(kinds.items(), key=str):
        print(" ", key, count)
    for item in misplaced:
        print("공보 오배치:", item)
    if resolved:
        print("스냅샷 missing_documents에서 뺀 문서:", resolved)
    print(f"출력: {out}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
