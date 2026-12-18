"""The ai-team command line: the command table and the entry point.

Only ``argparse`` and ``sys`` are imported here. A command's module is imported
after the arguments are parsed, so ``--help``, ``--version`` and a usage error
load no command.
"""

from __future__ import annotations

import argparse
import sys

DEVELOPMENT_WARNING = (
    "Warning: ai-team is under development. Please report issues at "
    "https://github.com/aurora-firmware/the-ai-team/issues"
)


class CliError(Exception):
    """A command failed: *message* goes to stderr and *code* is the exit code."""

    def __init__(self, message: str, code: int = 1) -> None:
        super().__init__(message)
        self.code = code


def _group(commands, name: str, summary: str):
    """Add the command group *name* and return where its commands are added."""
    parser = commands.add_parser(
        name, help=summary, description=summary, allow_abbrev=False, color=False
    )
    return parser.add_subparsers(title="commands", metavar="COMMAND", required=True)


def _command(commands, name: str, run: str, summary: str, description: str = ""):
    """Add the command *name*, run by ``<module>:<function>`` of ``ai_team.commands``."""
    parser = commands.add_parser(
        name,
        help=summary,
        description=description or summary,
        allow_abbrev=False,
        color=False,
    )
    parser.set_defaults(run=run)
    return parser


def _json(parser) -> None:
    parser.add_argument(
        "--json", dest="as_json", action="store_true", help="Emit JSON output."
    )


def build_parser() -> argparse.ArgumentParser:
    """Return the parser of every command, argument and flag of ``ai-team``."""
    try:
        from ai_team._version import __version__
    except ImportError:
        # The build writes _version.py; an editable install that uv took from
        # its cache has none, and the installed metadata holds the version.
        from importlib.metadata import version

        __version__ = version("ai-team")

    parser = argparse.ArgumentParser(
        prog="ai-team",
        description="Manage AI-team artifacts: specs, tasks, bugs, and ADRs.",
        allow_abbrev=False,
        color=False,
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=__version__,
        help="Print the ai-team version and exit.",
    )
    commands = parser.add_subparsers(title="commands", metavar="COMMAND", required=True)

    adr = _group(commands, "adr", "Create and manage ADR artifacts.")
    new = _command(
        adr,
        "new",
        "adr:new_adr",
        "Create a new ADR artifact from the bundled template.",
    )
    new.add_argument("title", metavar="TITLE")
    new.add_argument(
        "--status",
        choices=["proposed", "accepted", "superseded"],
        default="accepted",
        help="Initial status; pass 'proposed' when the decision awaits the product "
        "owner. (default: accepted)",
    )
    new.add_argument("--supersedes")
    _json(new)

    bug = _group(commands, "bug", "Create and manage bug artifacts.")
    new = _command(
        bug,
        "new",
        "bug:new_bug",
        "Create a new open bug in the tracker from the bundled template.",
    )
    new.add_argument("title", metavar="TITLE")
    new.add_argument(
        "--severity",
        choices=["critical", "high", "medium", "low"],
        default="medium",
        help="(default: medium)",
    )
    new.add_argument("--task")
    _json(new)
    _command(
        bug,
        "start",
        "bug:start_bug",
        "Claim an open bug: check out its branch and set it to in-progress.",
        "Claim an open bug: check out its branch and set it to in-progress. "
        "A bug whose task is on a plan branch that still exists is claimed on that "
        "branch. Any other bug gets a branch of its own from the integration branch. "
        "The branch and its base commit are recorded.",
    ).add_argument("bug_id", metavar="BUG_ID")
    _command(
        bug, "resolve", "bug:resolve_bug", "Set an in-progress bug to resolved."
    ).add_argument("bug_id", metavar="BUG_ID")
    _command(
        bug,
        "unblock",
        "bug:unblock_bug",
        "Set a blocked bug back to the status it had before it was blocked.",
    ).add_argument("bug_id", metavar="BUG_ID")
    block = _command(
        bug,
        "block",
        "bug:block_bug",
        "Set a bug to blocked and record the blocking reason in its Work Log.",
    )
    block.add_argument("bug_id", metavar="BUG_ID")
    block.add_argument("--reason", required=True)

    change_request = _group(
        commands, "change-request", "Create and manage change-request artifacts."
    )
    new = _command(
        change_request,
        "new",
        "change_request:new_change_request",
        "Create a new change-request in the tracker from the bundled template.",
    )
    new.add_argument("title", metavar="TITLE")
    _json(new)
    set_status = _command(
        change_request,
        "set-status",
        "change_request:set_change_request_status",
        "Set a change-request to pending, approved, or rejected.",
    )
    set_status.add_argument("cr_id", metavar="CR_ID")
    set_status.add_argument("status", choices=["pending", "approved", "rejected"])

    _command(
        commands,
        "check-layout",
        "check_layout:default",
        "Check the repository layout and report actionable findings.",
        "Run all repository layout checks without changing the repository, "
        "and report actionable findings.",
    )

    listing = _group(commands, "list", "List tasks, bugs, specs, and change requests.")
    tasks = _command(listing, "tasks", "list:tasks", "List tasks from the tracker.")
    tasks.add_argument("--state", help="Filter by task status.")
    tasks.add_argument("--plan", help="Filter by the plan (spec or change-request ID).")
    _json(tasks)
    bugs = _command(listing, "bugs", "list:bugs", "List bugs from the tracker.")
    bugs.add_argument("--state", help="Filter by bug status.")
    _json(bugs)
    specs = _command(
        listing, "specs", "list:specs", "List specs from the project specs folder."
    )
    specs.add_argument("--state", help="Filter by spec status.")
    _json(specs)
    change_requests = _command(
        listing,
        "change-requests",
        "list:change_requests",
        "List change requests from the tracker.",
    )
    change_requests.add_argument("--state", help="Filter by change-request status.")
    _json(change_requests)

    log = _command(
        commands,
        "log",
        "log:default",
        "Append a dated entry to a task or bug file.",
        "Append the text under the entry's heading and record the stage it leads "
        "to. The text is read from stdin, or from --file. A missing section is "
        "created. Headings inside the text are pushed below the entry's own, so the "
        "text cannot end the section it is appended to.",
    )
    log.add_argument("item_id", metavar="ITEM_ID", help="Task or bug ID.")
    log.add_argument(
        "entry",
        metavar="ENTRY",
        help="One of: session, diagnosis, guidance, amendment, spec-amendment, "
        "deviation, escalation, note",
    )
    log.add_argument(
        "--file",
        metavar="PATH",
        help="Read the entry text from this file instead of stdin.",
    )
    log.add_argument(
        "--re-review",
        action="store_true",
        help="Mark a guidance entry as needing a new review.",
    )

    following = _group(commands, "next", "Pick the next work item a loop works on.")
    _json(
        _command(
            following,
            "items",
            "next:items",
            "Pick the next work item across tasks and bugs.",
            "Pick the next work item across tasks and bugs: an in-progress one to "
            "resume, else the one with the highest priority or severity, a bug "
            "before a task of the same rank, then the oldest.",
        )
    )
    _json(
        _command(
            following,
            "tasks",
            "next:tasks",
            "Pick the next task.",
            "Pick the next task: an in-progress one to resume, else the pending "
            "task with the highest priority, then the oldest, that waits for "
            "nothing: its depends-on tasks are completed, its plan has no blocked "
            "task, and no dependency is in another plan that is still open.",
        )
    )
    _json(
        _command(
            following,
            "bugs",
            "next:bugs",
            "Pick the next bug.",
            "Pick the next bug: an in-progress one to resume, else the open bug "
            "with the highest severity, then the oldest.",
        )
    )

    plan = _group(
        commands, "plan", "Work on the task plan of a spec or change-request."
    )
    _command(
        plan,
        "activate",
        "plan:activate",
        "Set every planned task of a plan to pending, and print their IDs.",
    ).add_argument(
        "plan_id", metavar="PLAN_ID", help="Spec or change-request ID of the plan."
    )

    report = _command(
        commands,
        "report",
        "report:default",
        "Write a Gate 5 progress report.",
        "Write a Gate 5 progress report from the bundled template, and print its path.",
    )
    report.add_argument("--out", metavar="PATH", help="Override destination path.")

    _command(
        commands,
        "review-package",
        "review_package:default",
        "Write the review package of a task or bug branch.",
        "Write the review package for the checked-out work item branch and print "
        "its path. The package holds the commits, the changed files and the diff of "
        "the item's own change, plus the diff since the previous package when there "
        "was one. On a plan branch the change starts at the item's base commit, so "
        "the earlier tasks of the plan are left out; on a branch of its own it is "
        "the diff against the integration branch. It lives in the tracker and is "
        "never committed.",
    ).add_argument("item_id", metavar="ITEM_ID", help="Task or bug ID.")

    show = _command(
        commands,
        "show",
        "show:default",
        "Show an artifact by identifier.",
        "Show an artifact file by ID or slug fragment.",
    )
    show.add_argument("identifier", metavar="IDENTIFIER")
    _json(show)

    spec = _group(commands, "spec", "Create and manage specification artifacts.")
    new = _command(
        spec,
        "new",
        "spec:new_spec",
        "Create a new specification artifact from the bundled template.",
    )
    new.add_argument(
        "title",
        metavar="TITLE",
        nargs="?",
        help="Spec title. Optional with --overview or --bootstrap.",
    )
    new.add_argument("--author", default="planner", help="(default: planner)")
    new.add_argument(
        "--status",
        choices=["draft", "review", "approved", "superseded", "withdrawn"],
        default="draft",
        help="(default: draft)",
    )
    new.add_argument(
        "--overview",
        action="store_true",
        help="Create the S-000 system overview from the system-overview template.",
    )
    new.add_argument(
        "--bootstrap",
        action="store_true",
        help="Create the project bootstrap spec from the bootstrap template.",
    )
    _json(new)

    stage = _command(
        commands,
        "stage",
        "stage:default",
        "Read or record the review-cycle stage of a task or bug.",
        "Print the stage of a work item, or record a new one. The stage is where a "
        "loop re-enters the cycle when it resumes the item.",
    )
    stage.add_argument("item_id", metavar="ITEM_ID", help="Task or bug ID.")
    stage.add_argument(
        "stage",
        metavar="STAGE",
        nargs="?",
        help="Stage to record, one of: diagnose, implement, review, verdict, integrate",
    )

    _json(
        _command(commands, "status", "status:default", "Show a Gate 5 status summary.")
    )

    task = _group(commands, "task", "Create and manage task artifacts.")
    new = _command(
        task,
        "new",
        "task:new_task",
        "Create a new task in the tracker from the bundled template.",
    )
    new.add_argument("title", metavar="TITLE")
    new.add_argument(
        "--priority",
        choices=["critical", "high", "medium", "low"],
        default="medium",
        help="(default: medium)",
    )
    new.add_argument(
        "--assigned-role", default="unassigned", help="(default: unassigned)"
    )
    new.add_argument("--spec", help="Source spec or change-request ID.")
    new.add_argument(
        "--plan", help="Spec or change-request ID of the plan that introduces the task."
    )
    new.add_argument(
        "--status",
        choices=["planned", "pending"],
        default="pending",
        help="'planned' keeps the task out of /dev-loop until its plan passes "
        "Gate 2. (default: pending)",
    )
    new.add_argument(
        "--depends-on",
        action="append",
        help="ID of a task that must be completed first; repeat for several.",
    )
    new.add_argument(
        "--tier",
        choices=["cheap", "standard", "top"],
        help="Model tier the Developer runs on. A task with none runs on 'standard'.",
    )
    _json(new)
    _command(
        task,
        "start",
        "task:start_task",
        "Claim a pending task: check out its branch and set it to in-progress.",
        "Claim a pending task: check out its branch and set it to in-progress. "
        "A task with a plan is claimed on its plan's branch, feature/<plan>, which "
        "is created from the integration branch when the plan has none. Any other "
        "task gets a branch of its own. The branch and its base commit are recorded.",
    ).add_argument("task_id", metavar="TASK_ID")
    _command(
        task, "complete", "task:complete_task", "Set an in-progress task to completed."
    ).add_argument("task_id", metavar="TASK_ID")
    _command(
        task,
        "unblock",
        "task:unblock_task",
        "Set a blocked task back to the status it had before it was blocked.",
    ).add_argument("task_id", metavar="TASK_ID")
    block = _command(
        task,
        "block",
        "task:block_task",
        "Set a task to blocked and record the blocking reason in its Work Log.",
    )
    block.add_argument("task_id", metavar="TASK_ID")
    block.add_argument("--reason", required=True)
    set_status = _command(
        task, "set-status", "task:set_task_status", "Set a task to any allowed status."
    )
    set_status.add_argument("task_id", metavar="TASK_ID")
    set_status.add_argument(
        "status",
        choices=[
            "planned",
            "pending",
            "in-progress",
            "blocked",
            "completed",
            "cancelled",
        ],
    )
    set_status.add_argument("--reason", help="Recorded as a Work Log entry.")

    tracker = _group(commands, "tracker", "Inspect the local work-item tracker.")
    _json(
        _command(
            tracker,
            "path",
            "tracker:tracker_path",
            "Print the absolute tracker folder shared by every worktree of this "
            "repository.",
        )
    )

    validate = _command(
        commands,
        "validate",
        "validate:default",
        "Validate artifact metadata, cross-references, and feature-spec structure.",
    )
    validate.add_argument("--specs", action="store_true", help="Validate specs only.")
    validate.add_argument(
        "--plan",
        help="Check the task plan of this spec or change-request instead: "
        "dependencies, shared files, placeholder text and verification methods.",
    )
    _json(validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command *argv* names (``sys.argv[1:]`` when None); return its exit code.

    Help, the version and a usage error leave through ``SystemExit``, as
    ``argparse`` raises it (0, 0 and 2).
    """
    sys.stderr.write(DEVELOPMENT_WARNING + "\n")
    args = build_parser().parse_args(argv)

    from importlib import import_module

    from ai_team.core.config import ProjectSettingError
    from ai_team.core.frontmatter import FrontmatterError

    module, function = args.run.split(":")
    try:
        command = getattr(import_module(f"ai_team.commands.{module}"), function)
        return command(args) or 0
    except CliError as exc:
        sys.stderr.write(f"{exc}\n")
        return exc.code
    except (ProjectSettingError, FrontmatterError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1
