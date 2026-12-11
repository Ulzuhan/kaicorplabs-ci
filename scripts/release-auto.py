#!/usr/bin/env python3
"""Decisión, preparación y verificación de releases automáticas para KaiCorp Labs."""

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SEMVER_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
SEMVER_VAL = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
PREPARE_SUBJECT = re.compile(r"^Preparar v(\d+\.\d+\.\d+)(?: \(#\d+\))?$")


def parse_semver(raw):
    m = SEMVER_VAL.fullmatch(raw.strip())
    if not m:
        raise ValueError(f"versión semver no válida: {raw!r}")
    return tuple(int(x) for x in m.groups())


def bump_patch(version):
    major, minor, patch = parse_semver(version)
    return f"{major}.{minor}.{patch + 1}"


def load_config(root):
    cfg_path = root / "release/config.json"
    cfg = {
        "version_file": "VERSION",
        "changelog_file": "CHANGELOG.md",
        "persistence": [],
        "outside_image": [],
    }
    if cfg_path.is_file():
        cfg.update(json.loads(cfg_path.read_text(encoding="utf-8")))
    return cfg


def read_version(root, version_file):
    p = root / version_file
    if version_file.endswith(".json"):
        return parse_semver(json.loads(p.read_text(encoding="utf-8"))["version"])
    return parse_semver(p.read_text(encoding="utf-8"))


def format_version(ver_tuple):
    return f"{ver_tuple[0]}.{ver_tuple[1]}.{ver_tuple[2]}"


def is_eligible_commit(commit, opt_in_label="release-auto-ok"):
    author = (commit.get("author") or "").lower()
    labels = {lbl.lower() for lbl in (commit.get("labels") or [])}
    if opt_in_label.lower() in labels:
        return True
    if "renovate" in author or "seguridad" in labels or "security" in labels:
        return True
    return False


def decide_release(*, current_version, commits, security_rebuild=False,
                   cve_count=0, rebuild_cve_count=1, opt_in_label="release-auto-ok"):
    cur_str = format_version(parse_semver(current_version))
    next_str = bump_patch(cur_str)
    if security_rebuild:
        if commits:
            return {
                "result": "skip",
                "current_version": cur_str,
                "next_version": next_str,
                "reason": "hay commits nuevos en main; usar ciclo normal de release",
                "commits": commits,
            }
        if cve_count <= 0:
            return {
                "result": "skip",
                "current_version": cur_str,
                "next_version": next_str,
                "reason": "la imagen publicada no tiene CVEs accionables",
                "commits": [],
            }
        if rebuild_cve_count != 0:
            return {
                "result": "skip",
                "current_version": cur_str,
                "next_version": next_str,
                "reason": f"el rebuild --no-cache mantiene {rebuild_cve_count} CVEs",
                "commits": [],
            }
        return {
            "result": "release",
            "current_version": cur_str,
            "next_version": next_str,
            "reason": f"security rebuild ({cve_count} CVEs resueltos sin caché)",
            "commits": [],
        }

    if not commits:
        return {
            "result": "skip",
            "current_version": cur_str,
            "next_version": next_str,
            "reason": "sin commits desde el último tag",
            "commits": [],
        }

    ineligible = [c for c in commits if not is_eligible_commit(c, opt_in_label=opt_in_label)]
    if ineligible:
        return {
            "result": "skip",
            "current_version": cur_str,
            "next_version": next_str,
            "reason": f"{len(ineligible)} commits manuales sin etiqueta {opt_in_label}",
            "commits": commits,
        }

    return {
        "result": "release",
        "current_version": cur_str,
        "next_version": next_str,
        "reason": f"{len(commits)} commits elegibles de Renovate/seguridad/opt-in",
        "commits": commits,
    }


def collect_git_commits(root, base_tag=None):
    rev = f"{base_tag}..HEAD" if base_tag else "HEAD"
    out = subprocess.check_output(
        ["git", "-C", str(root), "log", "--reverse", "--format=%H\t%an\t%s", rev],
        text=True,
    )
    commits = []
    for line in out.splitlines():
        if not line.strip():
            continue
        sha, author, subject = (line.split("\t", 2) + ["", ""])[:3]
        commits.append({"sha": sha, "author": author, "subject": subject, "labels": []})
    return commits


def latest_tag(root):
    out = subprocess.check_output(
        ["git", "-C", str(root), "for-each-ref", "refs/tags/v*", "--sort=-v:refname", "--format=%(refname:short)"],
        text=True,
    )
    for line in out.splitlines():
        if SEMVER_TAG.fullmatch(line.strip()):
            return line.strip()
    return None


def prepare_files(root, *, next_version, reason, release_day=None):
    cfg = load_config(root)
    vf = root / cfg["version_file"]
    if cfg["version_file"].endswith(".json"):
        data = json.loads(vf.read_text(encoding="utf-8"))
        data["version"] = next_version
        vf.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    else:
        vf.write_text(next_version + "\n", encoding="utf-8")

    cf = root / cfg["changelog_file"]
    day = release_day or date.today().isoformat()
    entry = f"## {next_version} — {day}\n\n- {reason}.\n\n"
    existing = cf.read_text(encoding="utf-8") if cf.is_file() else "# Changelog\n\n"
    if existing.startswith("# "):
        head, _, tail = existing.partition("\n\n")
        cf.write_text(f"{head}\n\n{entry}{tail.lstrip()}", encoding="utf-8")
    else:
        cf.write_text(entry + existing, encoding="utf-8")


def check_tag_commit(root, commit="HEAD"):
    cfg = load_config(root)
    subject = subprocess.check_output(
        ["git", "-C", str(root), "log", "-1", "--format=%s", commit],
        text=True,
    ).strip()
    m = PREPARE_SUBJECT.fullmatch(subject)
    if not m:
        raise ValueError(f"el commit {commit[:7]} no empieza por 'Preparar vX.Y.Z': {subject!r}")
    ver = format_version(read_version(root, cfg["version_file"]))
    if ver != m[1]:
        raise ValueError(f"versión en {cfg['version_file']} ({ver}) != commit ({m[1]})")
    return ver


def emit_outputs(decision):
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            fh.write(f"result={decision['result']}\n")
            fh.write(f"next_version={decision['next_version']}\n")
            fh.write(f"reason={decision['reason']}\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_dec = sub.add_parser("decide")
    p_dec.add_argument("--root", type=Path, default=Path("."))
    p_dec.add_argument("--out", type=Path, required=True)
    p_dec.add_argument("--security-rebuild", action="store_true")
    p_dec.add_argument("--cve-count", type=int, default=0)
    p_dec.add_argument("--rebuild-cve-count", type=int, default=1)
    p_dec.add_argument("--opt-in-label", default="release-auto-ok")

    p_prep = sub.add_parser("prepare")
    p_prep.add_argument("--root", type=Path, default=Path("."))
    p_prep.add_argument("--decision", type=Path, required=True)

    p_chk = sub.add_parser("check-tag")
    p_chk.add_argument("--root", type=Path, default=Path("."))
    p_chk.add_argument("commit", nargs="?", default="HEAD")

    args = parser.parse_args(argv)
    if args.cmd == "decide":
        cfg = load_config(args.root)
        cur = format_version(read_version(args.root, cfg["version_file"]))
        tag = latest_tag(args.root)
        commits = collect_git_commits(args.root, tag)
        dec = decide_release(
            current_version=cur,
            commits=commits,
            security_rebuild=args.security_rebuild,
            cve_count=args.cve_count,
            rebuild_cve_count=args.rebuild_cve_count,
            opt_in_label=args.opt_in_label,
        )
        args.out.write_text(json.dumps(dec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        emit_outputs(dec)
        print(json.dumps(dec, ensure_ascii=False))
        return 0
    if args.cmd == "prepare":
        dec = json.loads(args.decision.read_text(encoding="utf-8"))
        prepare_files(args.root, next_version=dec["next_version"], reason=dec["reason"])
        return 0
    if args.cmd == "check-tag":
        ver = check_tag_commit(args.root, args.commit)
        gh_out = os.environ.get("GITHUB_OUTPUT")
        if gh_out:
            with open(gh_out, "a", encoding="utf-8") as fh:
                fh.write(f"version={ver}\n")
        print(ver)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
