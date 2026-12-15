"""Generate or synchronize docs/PROGRESS_TRACKER.md from docs/BACKLOG_200_TASKS.md."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
BACKLOG_PATH = ROOT / "docs" / "BACKLOG_200_TASKS.md"
TRACKER_PATH = ROOT / "docs" / "PROGRESS_TRACKER.md"


def parse_backlog() -> list[dict[str, str]]:
    tasks: list[dict[str, str]] = []
    current_module = ""
    module_re = re.compile(r"^##\s+(Module\s+\d+:\s+.+?)\s+\(")
    task_re = re.compile(r"^-\s+\*\*#(\d{3})\*\*\s+`([^`]+)`\s+—\s+\*\*(.+?)\*\*")

    for line in BACKLOG_PATH.read_text(encoding="utf-8").splitlines():
        m_mod = module_re.match(line)
        if m_mod:
            current_module = m_mod.group(1)
            continue
        m_task = task_re.match(line)
        if m_task:
            tasks.append(
                {
                    "issue": f"#{m_task.group(1)}",
                    "module": current_module,
                    "branch": m_task.group(2),
                    "task": m_task.group(3),
                }
            )
    return tasks


def main() -> None:
    tasks = parse_backlog()
    lines = [
        "# Implementation Progress Tracker",
        "## JobGuard AI (200-Task Engineering Log)",
        "",
        f"**Total Tasks Tracked:** {len(tasks)} | **Merged/Closed PRs:** 0 | **Open/Pending PRs:** 0 | **Planned:** {len(tasks)}",
        "",
        "| Issue # | Module | Task | Branch | Commit | PR # | Review Status | Test Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for item in tasks:
        lines.append(
            f"| {item['issue']} | {item['module']} | {item['task']} | `{item['branch']}` | - | - | Planned | Pending |"
        )
    lines.append("")
    TRACKER_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {TRACKER_PATH} with {len(tasks)} tasks.")


if __name__ == "__main__":
    main()
