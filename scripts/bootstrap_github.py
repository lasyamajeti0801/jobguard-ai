"""Bootstrap GitHub milestones, labels, and issues from docs/BACKLOG_200_TASKS.md."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKLOG_PATH = ROOT / "docs" / "BACKLOG_200_TASKS.md"

MILESTONES = [
    ("M1: Foundation & Security Identity", "Module 1 (Auth & RBAC), core security, and base CI/Docker."),
    ("M2: Ingestion, NLP & Traditional ML", "Module 2 (Job Posting Analysis), Module 3 (NLP), Module 4 (ML Pipeline)."),
    ("M3: Deep Learning, Recruiter & URL Safety", "Module 5 (BERT/DistilBERT), Module 6 (Recruiter), Module 7 (URL/Phishing)."),
    ("M4: Scam Typology, XAI & Risk Scoring", "Module 8 (Scam Detection), Module 9 (XAI), Module 10 (Scoring)."),
    ("M5: Document & Multi-Channel Inspection", "Module 11 (Document/OCR), Module 12 (Email/WhatsApp/SMS)."),
    ("M6: Role-Specific Dashboards", "Module 13 (Job Seeker), Module 14 (Recruiter), Module 15 (Admin)."),
    ("M7: Research, Evaluation & Analytics", "Module 16 (EMSCAD Research), Module 17 (Reporting & Exports)."),
    ("M8: Enterprise Hardening, QA & Release", "Module 18 (Privacy/Encryption), Module 19 (QA/E2E), Module 20 (Deployment/Docs)."),
]


def run_gh(args: list[str], input_text: str | None = None) -> str:
    proc = subprocess.run(
        ["gh", *args],
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def ensure_milestones(repo: str) -> dict[str, int]:
    existing_raw = run_gh(["api", f"repos/{repo}/milestones?state=all&per_page=100"])
    existing = {m["title"]: m["number"] for m in json.loads(existing_raw)}
    for title, desc in MILESTONES:
        if title not in existing:
            created = json.loads(
                run_gh(
                    [
                        "api",
                        "-X",
                        "POST",
                        f"repos/{repo}/milestones",
                        "-f",
                        f"title={title}",
                        "-f",
                        f"description={desc}",
                    ]
                )
            )
            existing[title] = created["number"]
            print(f"Created milestone: {title} (#{created['number']})")
    return existing


def ensure_labels(repo: str) -> None:
    existing_raw = run_gh(["api", f"repos/{repo}/labels?per_page=100"])
    existing = {lbl["name"] for lbl in json.loads(existing_raw)}
    desired = [
        (f"module-{i}", "1d76db", f"Module {i} backlog task")
        for i in range(1, 21)
    ] + [
        ("backend", "0e8a16", "Django backend implementation"),
        ("frontend", "fbca04", "React TypeScript frontend"),
        ("security", "d93f0b", "Security and RBAC"),
        ("testing", "5319e7", "Automated tests and QA"),
        ("ml-ai", "006b75", "Machine Learning, NLP, Deep Learning, XAI"),
        ("docs", "0075ca", "Documentation"),
    ]
    for name, color, desc in desired:
        if name not in existing:
            run_gh(
                [
                    "api",
                    "-X",
                    "POST",
                    f"repos/{repo}/labels",
                    "-f",
                    f"name={name}",
                    "-f",
                    f"color={color}",
                    "-f",
                    f"description={desc}",
                ]
            )
            print(f"Created label: {name}")


def parse_tasks(target_module: int | None = None) -> list[dict[str, str]]:
    lines = BACKLOG_PATH.read_text(encoding="utf-8").splitlines()
    tasks: list[dict[str, str]] = []
    mod_num = 0
    mod_name = ""
    mod_re = re.compile(r"^##\s+Module\s+(\d+):\s+(.+?)\s+\(")
    task_re = re.compile(r"^-\s+\*\*#(\d{3})\*\*\s+`([^`]+)`\s+—\s+\*\*(.+?)\*\*")
    deliv_re = re.compile(r"^\s+-\s+\*Deliverable:\*\s+(.+)$")
    ac_re = re.compile(r"^\s+-\s+\*Acceptance Criteria:\*\s+(.+)$")

    current: dict[str, str] | None = None
    for line in lines:
        m_mod = mod_re.match(line)
        if m_mod:
            mod_num = int(m_mod.group(1))
            mod_name = m_mod.group(2)
            continue
        m_task = task_re.match(line)
        if m_task:
            if current and (target_module is None or int(current["module_num"]) == target_module):
                tasks.append(current)
            current = {
                "id": m_task.group(1),
                "branch": m_task.group(2),
                "title": m_task.group(3),
                "module_num": str(mod_num),
                "module_name": mod_name,
                "deliverable": "",
                "acceptance_criteria": "",
            }
            continue
        if current:
            m_deliv = deliv_re.match(line)
            if m_deliv:
                current["deliverable"] = m_deliv.group(1)
            m_ac = ac_re.match(line)
            if m_ac:
                current["acceptance_criteria"] = m_ac.group(1)
    if current and (target_module is None or int(current["module_num"]) == target_module):
        tasks.append(current)
    return tasks


def milestone_for_module(mod_num: int) -> str:
    mapping = {
        1: "M1: Foundation & Security Identity",
        2: "M2: Ingestion, NLP & Traditional ML",
        3: "M2: Ingestion, NLP & Traditional ML",
        4: "M2: Ingestion, NLP & Traditional ML",
        5: "M3: Deep Learning, Recruiter & URL Safety",
        6: "M3: Deep Learning, Recruiter & URL Safety",
        7: "M3: Deep Learning, Recruiter & URL Safety",
        8: "M4: Scam Typology, XAI & Risk Scoring",
        9: "M4: Scam Typology, XAI & Risk Scoring",
        10: "M4: Scam Typology, XAI & Risk Scoring",
        11: "M5: Document & Multi-Channel Inspection",
        12: "M5: Document & Multi-Channel Inspection",
        13: "M6: Role-Specific Dashboards",
        14: "M6: Role-Specific Dashboards",
        15: "M6: Role-Specific Dashboards",
        16: "M7: Research, Evaluation & Analytics",
        17: "M7: Research, Evaluation & Analytics",
        18: "M8: Enterprise Hardening, QA & Release",
        19: "M8: Enterprise Hardening, QA & Release",
        20: "M8: Enterprise Hardening, QA & Release",
    }
    return mapping[mod_num]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="lasyamajeti0801/jobguard-ai")
    parser.add_argument("--module", type=int, default=1, help="Module number (1-20) or 0 for all")
    parser.add_argument("--delay", type=float, default=0.8)
    args = parser.parse_args()

    milestones = ensure_milestones(args.repo)
    ensure_labels(args.repo)

    existing_issues_raw = run_gh(["api", f"repos/{args.repo}/issues?state=all&per_page=100"])
    existing_titles = {item["title"] for item in json.loads(existing_issues_raw)}

    tasks = parse_tasks(None if args.module == 0 else args.module)
    for t in tasks:
        issue_title = f"[{t['id']}] {t['title']}"
        if issue_title in existing_titles:
            print(f"Skipping existing issue: {issue_title}")
            continue
        ms_title = milestone_for_module(int(t["module_num"]))
        ms_num = milestones[ms_title]
        body = (
            f"### Module\nModule {t['module_num']}: {t['module_name']}\n\n"
            f"### Target Branch\n`{t['branch']}`\n\n"
            f"### Deliverable\n{t['deliverable']}\n\n"
            f"### Acceptance Criteria\n- [ ] {t['acceptance_criteria']}\n"
        )
        if t["branch"].startswith("test/"):
            label = "testing"
        elif t["branch"].startswith("ml/"):
            label = "ml-ai"
        elif t["branch"].startswith("docs/"):
            label = "docs"
        else:
            label = "backend"
        created = json.loads(
            run_gh(
                [
                    "api",
                    "-X",
                    "POST",
                    f"repos/{args.repo}/issues",
                    "-f",
                    f"title={issue_title}",
                    "-f",
                    f"body={body}",
                    "-F",
                    f"milestone={ms_num}",
                    "-f",
                    f"labels[]=module-{t['module_num']}",
                    "-f",
                    f"labels[]={label}",
                ]
            )
        )
        print(f"Created issue #{created['number']}: {issue_title}")
        time.sleep(args.delay)


if __name__ == "__main__":
    main()
