#!/usr/bin/env python3
"""Incremental local catalog for the patent deployment tree.

The SQLite database is private operational metadata. It is stored below the
configured evidence root and is never written to the deployment directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
H_NUMBER_RE = re.compile(r"(?i)(?:^|[_\-\s(])h(\d+)(?=[_\-\s.)]|$)")


def config_file_path() -> Path:
    configured_path = os.environ.get("PATENT_OPS_CONFIG")
    config_path = Path(configured_path) if configured_path else PROJECT_ROOT / "local" / "config.json"
    return config_path if config_path.is_absolute() else PROJECT_ROOT / config_path


def load_config() -> dict:
    config_path = config_file_path()
    if not config_path.exists():
        raise SystemExit("설정이 없습니다. config/local.example.json을 local/config.json으로 복사해 수정하세요.")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("configured") is not True:
        raise SystemExit("local/config.json의 configured를 true로 설정한 뒤 다시 실행하세요.")
    return config


def configured_path(raw: str) -> Path:
    expanded = Path(os.path.expandvars(raw)).expanduser()
    return expanded if expanded.is_absolute() else PROJECT_ROOT / expanded


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def sha256_stream(stream) -> str:
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest().upper()


def open_catalog() -> tuple[sqlite3.Connection, Path, Path, Path, dict]:
    config = load_config()
    deployment_root = configured_path(config["paths"]["deployment_root"]).resolve()
    evidence_root = configured_path(config["paths"]["evidence_root"]).resolve()
    database_path = evidence_root / "_index" / "document_catalog.sqlite3"
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS files (
            relative_path TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            file_name TEXT NOT NULL,
            extension TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            mtime_ns INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            h_number INTEGER,
            last_seen_ns INTEGER NOT NULL
        )
        """
    )
    connection.execute("CREATE INDEX IF NOT EXISTS idx_files_sha256 ON files(sha256)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_files_h_number ON files(h_number)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_files_name ON files(file_name)")
    return connection, deployment_root, evidence_root, database_path, config


def iter_deployment_files(root: Path):
    for path in sorted(root.rglob("*"), key=lambda item: str(item).casefold()):
        if not path.is_file():
            continue
        if path.name.startswith("~$") or path.name.endswith(".inspect.ndjson") or path.name == "desktop.ini":
            continue
        yield path


def h_number_from_name(name: str) -> int | None:
    match = H_NUMBER_RE.search(name)
    return int(match.group(1)) if match else None


def refresh(connection: sqlite3.Connection, root: Path) -> dict:
    if not root.exists():
        raise SystemExit(f"배포 루트가 없습니다: {root}")
    existing = {
        row["relative_path"]: row
        for row in connection.execute("SELECT relative_path, file_name, size_bytes, mtime_ns, sha256 FROM files")
    }
    moved_signatures: dict[tuple[str, int, int], set[str]] = {}
    for row in existing.values():
        signature = (row["file_name"], row["size_bytes"], row["mtime_ns"])
        moved_signatures.setdefault(signature, set()).add(row["sha256"])
    seen: set[str] = set()
    rehashed = 0
    reused = 0
    moved_reused = 0
    for path in iter_deployment_files(root):
        stat = path.stat()
        relative = str(path.relative_to(root)).replace("/", "\\")
        seen.add(relative)
        previous = existing.get(relative)
        if previous and previous["size_bytes"] == stat.st_size and previous["mtime_ns"] == stat.st_mtime_ns:
            digest = previous["sha256"]
            reused += 1
        else:
            signature_hashes = moved_signatures.get((path.name, stat.st_size, stat.st_mtime_ns), set())
            if len(signature_hashes) == 1:
                digest = next(iter(signature_hashes))
                moved_reused += 1
            else:
                digest = sha256_file(path)
                rehashed += 1
        parts = Path(relative).parts
        category = parts[0] if len(parts) > 1 else "(루트)"
        connection.execute(
            """
            INSERT INTO files(relative_path, category, file_name, extension, size_bytes, mtime_ns, sha256, h_number, last_seen_ns)
            VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(relative_path) DO UPDATE SET
                category=excluded.category,
                file_name=excluded.file_name,
                extension=excluded.extension,
                size_bytes=excluded.size_bytes,
                mtime_ns=excluded.mtime_ns,
                sha256=excluded.sha256,
                h_number=excluded.h_number,
                last_seen_ns=excluded.last_seen_ns
            """,
            (
                relative,
                category,
                path.name,
                path.suffix.lower(),
                stat.st_size,
                stat.st_mtime_ns,
                digest,
                h_number_from_name(path.name),
                stat.st_mtime_ns,
            ),
        )
    stale = sorted(set(existing) - seen)
    if stale:
        connection.executemany("DELETE FROM files WHERE relative_path = ?", ((item,) for item in stale))
    connection.commit()
    duplicate_groups = connection.execute(
        "SELECT COUNT(*) FROM (SELECT sha256 FROM files GROUP BY sha256 HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    return {
        "files": len(seen),
        "rehashed": rehashed,
        "reused": reused,
        "moved_reused": moved_reused,
        "removed": len(stale),
        "duplicate_hash_groups": duplicate_groups,
    }


def ensure_populated(connection: sqlite3.Connection, root: Path) -> None:
    if connection.execute("SELECT COUNT(*) FROM files").fetchone()[0] == 0:
        refresh(connection, root)


def current_scope_sql(include_history: bool, current_ledger_name: str | None) -> tuple[str, list[str]]:
    if include_history:
        return "", []
    clauses = []
    params = []
    if current_ledger_name:
        clauses.append("(category <> '(루트)' OR extension <> '.xlsx' OR file_name = ?)")
        params.append(current_ledger_name)
    return (" WHERE " + " AND ".join(clauses), params) if clauses else ("", params)


def print_summary(
    connection: sqlite3.Connection, include_history: bool, current_ledger_name: str | None
) -> None:
    where_sql, params = current_scope_sql(include_history, current_ledger_name)
    total = connection.execute(
        f"SELECT COUNT(*), COALESCE(SUM(size_bytes), 0) FROM files{where_sql}", params
    ).fetchone()
    scope = "과거 대장 포함" if include_history else "현재 운영범위"
    print(f"{scope}\t{total[0]}개\t{total[1]} bytes")
    for row in connection.execute(
        f"SELECT category, COUNT(*) AS count, SUM(size_bytes) AS bytes FROM files{where_sql} "
        "GROUP BY category ORDER BY category",
        params,
    ):
        print(f"{row['category']}\t{row['count']}개\t{row['bytes']} bytes")


def print_matches(
    connection: sqlite3.Connection,
    query: str,
    limit: int,
    include_history: bool,
    current_ledger_name: str | None,
) -> None:
    pattern = f"%{query}%"
    scope_sql, scope_params = current_scope_sql(include_history, current_ledger_name)
    extra_scope = scope_sql.replace(" WHERE ", " AND ", 1)
    h_match = re.fullmatch(r"(?i)h(\d+)", query.strip())
    if h_match:
        rows = connection.execute(
            f"""
            SELECT category, h_number, relative_path, size_bytes
            FROM files
            WHERE h_number = ?
            {extra_scope}
            ORDER BY category, relative_path
            LIMIT ?
            """,
            (int(h_match.group(1)), *scope_params, limit),
        ).fetchall()
    else:
        rows = connection.execute(
            f"""
            SELECT category, h_number, relative_path, size_bytes
            FROM files
            WHERE (relative_path LIKE ? OR file_name LIKE ?)
            {extra_scope}
            ORDER BY category, COALESCE(h_number, 999999), relative_path
            LIMIT ?
            """,
            (pattern, pattern, *scope_params, limit),
        ).fetchall()
    for row in rows:
        h_number = f"h{row['h_number']}" if row["h_number"] is not None else "-"
        print(f"{h_number}\t{row['category']}\t{row['relative_path']}\t{row['size_bytes']}")
    print(f"검색결과\t{len(rows)}개")


def current_ledger_path(config: dict, root: Path) -> Path:
    filename = config.get("ledger", {}).get("current_filename")
    if not filename:
        raise SystemExit("local/config.json의 ledger.current_filename을 지정하세요.")
    if Path(filename).name != filename or Path(filename).suffix.lower() != ".xlsx":
        raise SystemExit("ledger.current_filename에는 배포 루트의 XLSX 파일명만 지정하세요.")
    candidate = (root / filename).resolve()
    if candidate.parent != root:
        raise SystemExit("현재 대장 경로가 배포 루트를 벗어났습니다.")
    if not candidate.is_file():
        raise SystemExit(f"설정된 현재 대장이 없습니다: {candidate}")
    return candidate


def next_ledger_filename(root: Path, proposed: str) -> str:
    """Return the next collision-free root ledger name without opening XLSX files.

    같은 날짜 파일은 이름 끝(확장자 앞)의 `_N`으로 구분한다. 첫 파일은 번호가 없고 이후는 `_2`, `_3`이다.
    """
    candidate = Path(proposed)
    if candidate.name != proposed or candidate.suffix.lower() != ".xlsx":
        raise SystemExit("--proposed에는 경로가 아닌 XLSX 파일명만 지정하세요.")
    date_matches = list(re.finditer(r"(?<!\d)(20\d{6})(?!\d)", candidate.stem))
    if len(date_matches) != 1:
        raise SystemExit("--proposed 파일명에는 YYYYMMDD 날짜가 정확히 하나 있어야 합니다.")
    if re.search(r"_\d+$", candidate.stem):
        raise SystemExit("--proposed 끝에 차수 번호(_N)를 넣지 마세요. 다음 번호는 자동으로 정합니다.")

    date_match = date_matches[0]
    prefix = candidate.stem[: date_match.start()]
    date_token = date_match.group(1)
    same_day = re.compile(rf"^{re.escape(prefix)}{date_token}(?!\d)(.*)$", re.IGNORECASE)
    used_sequences: list[int] = []
    for existing in root.glob("*.xlsx"):
        match = same_day.match(existing.stem)
        if match:
            tail = re.search(r"_(\d+)$", match.group(1))
            used_sequences.append(int(tail.group(1)) if tail else 1)
    if not used_sequences:
        return candidate.name
    return f"{candidate.stem}_{max(used_sequences) + 1}{candidate.suffix}"


def use_ledger(config_path: Path, root: Path, evidence_root: Path, filename: str) -> None:
    """검증을 마친 대장을 현재 대장으로 지정한다(설정과 스냅샷의 source_workbook)."""
    if Path(filename).name != filename or not (root / filename).is_file():
        raise SystemExit(f"배포 루트에 없는 대장입니다: {filename}")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config.setdefault("ledger", {})["current_filename"] = filename
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    snapshot_path = evidence_root / "_index" / "ledger_snapshot.json"
    if snapshot_path.is_file():
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        snapshot["source_workbook"] = filename
        snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"현재 대장: {filename}")


def load_ledger_snapshot(evidence_root: Path) -> dict:
    snapshot_path = evidence_root / "_index" / "ledger_snapshot.json"
    if not snapshot_path.is_file():
        raise SystemExit(f"권리 현황 스냅샷이 없습니다: {snapshot_path}")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if snapshot.get("schema_version") != 1:
        raise SystemExit("지원하지 않는 권리 현황 스냅샷 형식입니다.")
    return snapshot


def print_rights_summary(snapshot: dict) -> None:
    payload = {
        "basis_date": snapshot.get("basis_date"),
        "source_workbook": snapshot.get("source_workbook"),
        **snapshot.get("summary", {}),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def right_matches(right: dict, query: str) -> bool:
    normalized = query.casefold().strip()
    h_query = normalized.removeprefix("h")
    if h_query.isdigit() and right.get("h_number") == int(h_query):
        return True
    fields = (
        right.get("title"),
        right.get("application_number"),
        right.get("registration_number"),
        right.get("country"),
        right.get("status"),
    )
    return any(normalized in str(value).casefold() for value in fields if value not in (None, ""))


def compact_right(right: dict) -> dict:
    keys = (
        "h_number",
        "country",
        "status",
        "title",
        "application_number",
        "registration_number",
        "application_date",
        "registration_date",
        "expiration_date",
        "owner",
        "patent_grade",
        "grade_source",
        "family",
        "patentgo_relation",
        "last_confirmed",
        "review_note",
        "missing_documents",
    )
    return {key: right.get(key) for key in keys}


def print_right(snapshot: dict, query: str, limit: int) -> None:
    matches = [compact_right(right) for right in snapshot.get("rights", []) if right_matches(right, query)]
    print(json.dumps({"matches": matches[:limit], "count": len(matches)}, ensure_ascii=False, indent=2))


def print_missing(
    snapshot: dict,
    kinds: list[str],
    countries: list[str],
    statuses: list[str],
    limit: int,
) -> None:
    country_set = {value.upper() for value in countries}
    status_set = set(statuses)
    kind_set = set(kinds)
    matches = []
    for right in snapshot.get("rights", []):
        missing_documents = set(right.get("missing_documents") or [])
        if not missing_documents:
            continue
        if kind_set and missing_documents.isdisjoint(kind_set):
            continue
        if country_set and str(right.get("country", "")).upper() not in country_set:
            continue
        if status_set and right.get("status") not in status_set:
            continue
        matches.append(compact_right(right))
    payload = {
        "basis_date": snapshot.get("basis_date"),
        "filters": {
            "kinds": kinds,
            "countries": countries,
            "statuses": statuses,
        },
        "items": matches[:limit],
        "count": len(matches),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def print_duplicates(connection: sqlite3.Connection) -> None:
    groups = connection.execute(
        "SELECT sha256, COUNT(*) AS count FROM files GROUP BY sha256 HAVING COUNT(*) > 1 ORDER BY count DESC, sha256"
    ).fetchall()
    if not groups:
        print("동일 SHA-256 파일 없음")
        return
    for group in groups:
        print(f"SHA-256 {group['sha256']} ({group['count']}개)")
        for row in connection.execute("SELECT relative_path FROM files WHERE sha256 = ? ORDER BY relative_path", (group["sha256"],)):
            print(f"  {row['relative_path']}")


def audit_zips(connection: sqlite3.Connection, root: Path) -> None:
    physical_hashes = {row[0] for row in connection.execute("SELECT sha256 FROM files")}
    rows = []
    for zip_path in sorted(root.rglob("*.zip"), key=lambda item: str(item).casefold()):
        total = 0
        matched = 0
        try:
            with zipfile.ZipFile(zip_path) as archive:
                for info in archive.infolist():
                    if info.is_dir() or info.file_size == 0:
                        continue
                    total += 1
                    with archive.open(info) as stream:
                        if sha256_stream(stream) in physical_hashes:
                            matched += 1
        except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
            rows.append({"zip": str(zip_path.relative_to(root)), "error": str(exc)})
            continue
        rows.append(
            {
                "zip": str(zip_path.relative_to(root)).replace("/", "\\"),
                "entries": total,
                "matched_outside": matched,
                "unmatched": total - matched,
                "fully_redundant": total > 0 and matched == total,
            }
        )
    print(json.dumps(rows, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="특허 문서 배포 폴더의 증분 파일 카탈로그")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("refresh", help="변경된 파일만 다시 해시해 카탈로그 갱신")
    summary_parser = subparsers.add_parser("summary", help="폴더별 파일 수와 용량 요약")
    summary_parser.add_argument("--include-history", action="store_true", help="과거 루트 대장 포함")
    subparsers.add_parser("dupes", help="동일 SHA-256 파일 조회")
    find_parser = subparsers.add_parser("find", help="h번호·파일명·상대경로 검색")
    find_parser.add_argument("query")
    find_parser.add_argument("--limit", type=int, default=50)
    find_parser.add_argument("--include-history", action="store_true", help="과거 루트 대장 포함")
    subparsers.add_parser("audit-zips", help="ZIP 내부와 외부 개별 파일의 중복 감사")
    subparsers.add_parser("current-ledger", help="설정에 고정된 현재 대장 경로 확인")
    next_ledger_parser = subparsers.add_parser("next-ledger", help="같은 날 대장의 다음 파일명 확인")
    next_ledger_parser.add_argument("--proposed", required=True, help="차수 번호를 넣지 않은 원하는 XLSX 파일명")
    use_ledger_parser = subparsers.add_parser("use-ledger", help="검증을 마친 대장을 현재 대장으로 지정")
    use_ledger_parser.add_argument("filename", help="배포 루트의 대장 XLSX 파일명")
    subparsers.add_parser("rights-summary", help="엑셀을 열지 않고 현재 권리 현황 요약")
    right_parser = subparsers.add_parser("right", help="엑셀을 열지 않고 h번호·식별번호·명칭 검색")
    right_parser.add_argument("query")
    right_parser.add_argument("--limit", type=int, default=20)
    missing_parser = subparsers.add_parser("missing", help="엑셀을 열지 않고 문서 미확보 권리 조회")
    missing_parser.add_argument(
        "--kind",
        action="append",
        choices=("특허본문", "특허증", "등록원부", "출원증"),
        default=[],
        help="문서종류 필터; 여러 번 지정 가능",
    )
    missing_parser.add_argument("--country", action="append", default=[], help="출원국 필터; 여러 번 지정 가능")
    missing_parser.add_argument("--status", action="append", default=[], help="상태 필터; 여러 번 지정 가능")
    missing_parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()

    if args.command in {"current-ledger", "next-ledger", "use-ledger", "rights-summary", "right", "missing"}:
        config = load_config()
        root = configured_path(config["paths"]["deployment_root"]).resolve()
        evidence_root = configured_path(config["paths"]["evidence_root"]).resolve()
        if args.command == "current-ledger":
            print(current_ledger_path(config, root))
        elif args.command == "next-ledger":
            print(next_ledger_filename(root, args.proposed))
        elif args.command == "use-ledger":
            use_ledger(config_file_path(), root, evidence_root, args.filename)
        elif args.command == "rights-summary":
            print_rights_summary(load_ledger_snapshot(evidence_root))
        elif args.command == "right":
            print_right(load_ledger_snapshot(evidence_root), args.query, args.limit)
        elif args.command == "missing":
            print_missing(
                load_ledger_snapshot(evidence_root),
                args.kind,
                args.country,
                args.status,
                args.limit,
            )
        return 0

    connection, root, evidence_root, database_path, config = open_catalog()
    current_ledger_name = config.get("ledger", {}).get("current_filename")
    try:
        if args.command == "refresh":
            result = refresh(connection, root)
            result["database"] = str(database_path)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            ensure_populated(connection, root)
            if args.command == "summary":
                print_summary(connection, args.include_history, current_ledger_name)
            elif args.command == "dupes":
                print_duplicates(connection)
            elif args.command == "find":
                print_matches(connection, args.query, args.limit, args.include_history, current_ledger_name)
            elif args.command == "audit-zips":
                audit_zips(connection, root)
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
