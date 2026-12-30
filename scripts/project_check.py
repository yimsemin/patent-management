#!/usr/bin/env python3
"""로컬 설정을 검증하고 공개 저장소의 민감정보를 점검한다."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "local" / "config.json"
IGNORED = {".git", ".task-tmp", ".venv", "venv", "__pycache__", "local", "원본조회자료", "참고자료"}
RISKY = {".pdf", ".zip", ".xlsx", ".xls", ".docx", ".pptx", ".hwp", ".hwpx",
         ".pfx", ".p12", ".pem", ".key", ".cer", ".crt", ".der", ".jks", ".kdbx"}
TEXT = {"", ".md", ".txt", ".py", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg"}
SECRET_KEYS = {"password", "passwd", "secret", "token", "api_key", "apikey", "private_key", "certificate_path"}
REQUIRED = (".gitignore", ".gitattributes", "AGENTS.md", "PROJECT.md", "README.md", "LICENSE",
            "config/local.example.json", "scripts/project_check.py", "scripts/sync_claude_skills.py", "CLAUDE.md")


def config_path() -> Path:
    raw = os.environ.get("PATENT_OPS_CONFIG")
    if not raw:
        return DEFAULT_CONFIG
    path = Path(os.path.expandvars(os.path.expanduser(raw)))
    return path if path.is_absolute() else ROOT / path


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"설정 파일이 없습니다: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"설정 JSON 오류: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("설정 최상위 값은 JSON 객체여야 합니다.")
    return value


def resolve_path(raw: Any) -> Path | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    path = Path(os.path.expandvars(os.path.expanduser(raw.strip())))
    return (path if path.is_absolute() else ROOT / path).resolve()


def within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def walk_keys(value: Any, prefix: str = ""):
    if isinstance(value, dict):
        for key, child in value.items():
            location = f"{prefix}.{key}" if prefix else str(key)
            yield location
            yield from walk_keys(child, location)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_keys(child, f"{prefix}[{index}]")


def validate_config(data: dict[str, Any]) -> tuple[list[str], dict[str, Path]]:
    errors: list[str] = []
    paths: dict[str, Path] = {}
    if data.get("configured") is not True:
        errors.append("configured를 true로 바꾸세요.")
    org = data.get("organization")
    if not isinstance(org, dict) or not isinstance(org.get("name"), str) or not org["name"].strip():
        errors.append("organization.name을 입력하세요.")
    terms = org.get("owner_match_terms") if isinstance(org, dict) else None
    if not isinstance(terms, list) or not terms or not all(isinstance(x, str) and x.strip() for x in terms):
        errors.append("organization.owner_match_terms에 문자열을 하나 이상 넣으세요.")
    raw_paths = data.get("paths")
    for key in ("deployment_root", "evidence_root", "reference_root"):
        path = resolve_path(raw_paths.get(key)) if isinstance(raw_paths, dict) else None
        if path is None:
            errors.append(f"paths.{key}를 입력하세요.")
        else:
            paths[key] = path
    deploy = paths.get("deployment_root")
    if deploy and within(deploy, ROOT):
        errors.append("deployment_root는 공개 저장소 밖에 두세요.")
    local_root = ROOT / "local"
    for key in ("evidence_root", "reference_root"):
        path = paths.get(key)
        if path and within(path, ROOT) and not within(path, local_root):
            errors.append(f"{key}는 저장소 밖 또는 local/ 아래여야 합니다.")
    patentgo = data.get("patentgo", {})
    segments = patentgo.get("customer_number_segments") if isinstance(patentgo, dict) else None
    if segments is not None and (not isinstance(segments, list) or len(segments) != 4 or
                                 not all(isinstance(x, str) and x.isdigit() for x in segments)):
        errors.append("customer_number_segments는 null 또는 숫자 문자열 4개여야 합니다.")
    for location in walk_keys(data):
        leaf = location.rsplit(".", 1)[-1].split("[", 1)[0].lower().replace("-", "_")
        if leaf in SECRET_KEYS:
            errors.append(f"비밀정보 키를 설정에 두지 마세요: {location}")
    release = data.get("public_release", {})
    forbidden = release.get("forbidden_terms", []) if isinstance(release, dict) else []
    if not isinstance(forbidden, list) or not all(isinstance(x, str) for x in forbidden):
        errors.append("public_release.forbidden_terms는 문자열 배열이어야 합니다.")
    return errors, paths


def setup(create_dirs: bool) -> int:
    try:
        data = load_json(config_path())
    except ValueError as exc:
        print(f"[설정 오류] {exc}", file=sys.stderr)
        print("config/local.example.json을 local/config.json으로 복사해 작성하세요.", file=sys.stderr)
        return 1
    errors, paths = validate_config(data)
    if errors:
        for error in errors:
            print(f"[설정 오류] {error}", file=sys.stderr)
        return 1
    if create_dirs:
        deploy = paths["deployment_root"]
        for folder in (deploy, *(deploy / name for name in (
                "1. 등록원부", "2. 특허본문", "3. 등록증", "4. 출원증", "5. 상표",
                "6. 출원·심사·권리변경", "7. 비용·위임·발명자", "8. 기술이전", "9. 분석·제출자료")),
                       paths["evidence_root"], paths["reference_root"]):
            folder.mkdir(parents=True, exist_ok=True)
    print("설정 검증을 통과했습니다.")
    print(f"- 조직: {data['organization']['name']}")
    print(f"- 최종 배포 폴더: {paths['deployment_root']}")
    print(f"- 비공개 증빙 폴더: {paths['evidence_root']}")
    print(f"- 비공개 참고 폴더: {paths['reference_root']}")
    if create_dirs:
        print("필요한 폴더를 생성했습니다.")
    return 0


def public_files() -> list[Path]:
    files = []
    for folder, subdirs, names in ROOT.walk():
        subdirs[:] = [name for name in subdirs if name not in IGNORED]
        for name in names:
            path = folder / name
            if name not in IGNORED and path.is_file():
                files.append(path)
    return files


def read_text(path: Path) -> str | None:
    if path.suffix.lower() not in TEXT and path.name not in {".gitignore", ".gitattributes"}:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def forbidden_terms() -> list[str]:
    path = config_path()
    if not path.exists():
        return []
    try:
        data = load_json(path)
    except ValueError:
        return []
    result: list[str] = []
    org = data.get("organization", {})
    if isinstance(org, dict):
        if isinstance(org.get("name"), str):
            result.append(org["name"])
        if isinstance(org.get("owner_match_terms"), list):
            result.extend(x for x in org["owner_match_terms"] if isinstance(x, str))
    patentgo = data.get("patentgo", {})
    segments = patentgo.get("customer_number_segments") if isinstance(patentgo, dict) else None
    if isinstance(segments, list) and all(isinstance(x, str) for x in segments):
        result.append("".join(segments))
    release = data.get("public_release", {})
    extra = release.get("forbidden_terms", []) if isinstance(release, dict) else []
    if isinstance(extra, list):
        result.extend(x for x in extra if isinstance(x, str))
    return sorted({x for x in result if x}, key=lambda x: (-len(x), x))


# 접수번호(1-1-…)·발송번호(9-5-…)와 특허로 저장 파일명(MP_숫자). 일련번호가 0000000인 예시는 제외한다.
DOCUMENT_NUMBER = re.compile(r"(?<![\d-])[1-9]-[1-9]-20\d\d-(?!0{7})\d{7}-\d\d(?![\d-])|MP_\d{12,}")


def ledger_numbers() -> list[str]:
    """로컬 대장 스냅샷의 출원·등록번호. 설정이나 스냅샷이 없으면 빈 목록이다."""
    try:
        data = load_json(config_path())
        evidence = resolve_path(data.get("paths", {}).get("evidence_root"))
        rights = load_json(evidence / "_index" / "ledger_snapshot.json")["rights"] if evidence else []
    except (ValueError, KeyError):
        return []
    result: set[str] = set()
    for right in rights:
        for key in ("application_number", "registration_number"):
            number = re.sub(r"-00-00$", "", str(right.get(key) or "").strip())
            compact = re.sub(r"\D", "", number)
            if len(compact) >= 7:
                result.add(number)
                if len(compact) >= 9:
                    result.add(compact)
    return sorted(result)


def contains_number(text: str, number: str) -> bool:
    """더 긴 숫자의 일부는 같은 번호로 보지 않는다."""
    return re.search(rf"(?<!\d){re.escape(number)}(?!\d)", text) is not None


def validate_skill(folder: Path) -> list[str]:
    result: list[str] = []
    rel = folder.relative_to(ROOT)
    skill = folder / "SKILL.md"
    if not skill.is_file():
        return [f"{rel}: SKILL.md 없음"]
    content = skill.read_text(encoding="utf-8")
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return [f"{rel}: frontmatter 없음"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return [f"{rel}: frontmatter 종료 없음"]
    fields = {}
    for line in lines[1:end]:
        match = re.match(r"^([\w-]+):\s*(.*)$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip().strip('"').strip("'")
    if set(fields) != {"name", "description"}:
        result.append(f"{rel}: frontmatter에는 name과 description만 허용")
    if fields.get("name") != folder.name:
        result.append(f"{rel}: name과 폴더명 불일치")
    if not fields.get("description"):
        result.append(f"{rel}: description 없음")
    ui = folder / "agents" / "openai.yaml"
    if not ui.is_file():
        result.append(f"{rel}: agents/openai.yaml 없음")
    elif fields.get("name") and f"${fields['name']}" not in ui.read_text(encoding="utf-8"):
        result.append(f"{rel}: 기본 프롬프트에 ${fields['name']} 없음")
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
        if target.startswith(("http://", "https://", "#")):
            continue
        local = target.split("#", 1)[0]
        if local and not (folder / local).exists():
            result.append(f"{rel}: 링크 대상 없음: {target}")
    return result


def validate_policy_layout() -> list[str]:
    """Keep policy canonical in AGENTS.md and ensure every skill is routed."""
    result: list[str] = []
    nested_agents = [path for path in ROOT.rglob("AGENTS.md") if path.resolve() != (ROOT / "AGENTS.md").resolve()]
    result.extend(f"프로젝트 루트 외 AGENTS.md 금지: {path.relative_to(ROOT)}" for path in nested_agents)

    skill_root = ROOT / ".agents" / "skills"
    project_text = (ROOT / "PROJECT.md").read_text(encoding="utf-8")
    if skill_root.exists():
        for folder in sorted(path for path in skill_root.iterdir() if path.is_dir()):
            if f"`{folder.name}`" not in project_text:
                result.append(f"PROJECT.md 작업 라우터에 스킬 누락: {folder.name}")
            skill_path = folder / "SKILL.md"
            if skill_path.is_file() and "AGENTS.md" not in skill_path.read_text(encoding="utf-8"):
                result.append(f"{skill_path.relative_to(ROOT)}: 정책 정본 AGENTS.md 참조 없음")
    return result


def tracked_local() -> list[str]:
    if not (ROOT / ".git").exists():
        return []
    run = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=False)
    if run.returncode:
        return ["git ls-files 실행 실패"]
    result = []
    for raw in run.stdout.split(b"\0"):
        name = raw.decode("utf-8", errors="replace").replace("\\", "/")
        if name == "local" or name.startswith("local/"):
            result.append(f"Git이 비공개 경로를 추적함: {name}")
    return result


def public_audit() -> int:
    findings = [f"필수 공개 파일 없음: {name}" for name in REQUIRED if not (ROOT / name).is_file()]
    findings += [f"레거시 경로를 정리하세요: {name}/" for name in ("원본조회자료", "참고자료") if (ROOT / name).exists()]
    windows_user = re.compile(r"[A-Za-z]:" + r"[\\/]" + "Users" + r"[\\/][^\\/\s]+", re.I)
    mac_user = re.compile("/" + "Users" + r"/[^/\s]+")
    credential_assignment = re.compile(
        r"(?im)^\s*(password|passwd|secret|token|api[_-]?key|private[_-]?key)\s*[:=]\s*[^\s#]+"
    )
    private_key_markers = (
        "-----BEGIN " + "PRIVATE KEY-----",
        "-----BEGIN RSA " + "PRIVATE KEY-----",
    )
    terms = forbidden_terms()
    numbers = ledger_numbers()
    for path in public_files():
        rel = path.relative_to(ROOT).as_posix()
        for term in terms:
            if term in rel:
                findings.append(f"금지 문자열 {term!r}이 경로에 있음: {rel}")
        if DOCUMENT_NUMBER.search(rel) or any(contains_number(rel, number) for number in numbers):
            findings.append(f"사건 번호가 경로에 있음: {rel}")
        if path.suffix.lower() in RISKY:
            findings.append(f"공개 금지 가능 형식: {rel}")
        content = read_text(path)
        if content is None:
            continue
        if windows_user.search(content) or mac_user.search(content):
            findings.append(f"사용자별 절대경로: {rel}")
        if any(marker in content for marker in private_key_markers):
            findings.append(f"개인키 블록: {rel}")
        if credential_assignment.search(content):
            findings.append(f"비밀정보로 보이는 할당: {rel}")
        if DOCUMENT_NUMBER.search(content):
            findings.append(f"접수·발송번호로 보이는 값: {rel}")
        for term in terms:
            if term in content:
                findings.append(f"금지 문자열 {term!r}: {rel}")
        for number in numbers:
            if contains_number(content, number):
                findings.append(f"대장의 사건 번호 {number!r}: {rel}")
    skill_root = ROOT / ".agents" / "skills"
    if skill_root.exists():
        for folder in sorted(path for path in skill_root.iterdir() if path.is_dir()):
            findings.extend(validate_skill(folder))
    findings.extend(validate_policy_layout())
    findings.extend(tracked_local())
    findings = sorted(set(findings))
    if findings:
        print(f"공개 점검에서 {len(findings)}개 문제를 찾았습니다.", file=sys.stderr)
        for finding in findings:
            print(f"- {finding}", file=sys.stderr)
        return 1
    print("공개 점검을 통과했습니다.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup_parser = commands.add_parser("setup")
    setup_parser.add_argument("--create-dirs", action="store_true")
    commands.add_parser("public")
    args = parser.parse_args()
    return setup(args.create_dirs) if args.command == "setup" else public_audit()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
