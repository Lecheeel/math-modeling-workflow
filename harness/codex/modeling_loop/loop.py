"""Advance the saved plan and candidate through development and final review."""

from pathlib import Path
import tempfile

from . import transport
from .contracts import FINAL, FULL_SOLUTION, INTAKE, PLAN, REVIEW, SOLUTION, LoopError
from .contracts import opened_reserved_evidence, passed, validate_audit, validate_plan
from .delivery import check_submission, publish
from .intake import check_project
from .memory import update_project_memory
from .storage import hash_artifacts, load_json, new_state, run_lock, save_json


FULL_BRIEF = (
    "Complete the single selected modeling problem from workspace intake to locally reviewed delivery. "
    "Use the original statement and applicable competition rules to determine the requirements, language, "
    "format and permitted scope. Produce all requested deliverables within the allowed scope. Preserve "
    "sources and any existing work. Do not submit to an external destination."
)


class Loop:
    def __init__(self, workspace, name, maximum, timeout, web_search=None):
        self.workspace = workspace
        self.project = workspace
        self.root = workspace / ".modeling-loop" / name
        if not self.root.resolve().is_relative_to(workspace):
            raise LoopError("The run directory must resolve inside the workspace.")
        self.maximum = maximum
        self.timeout = timeout
        self.state_path = self.root / "state.json"
        self.web_search = web_search
        self.reported_memory_error = False

    def checkpoint(self):
        save_json(self.state_path, self.state)
        if self.project is None:
            return
        try:
            with run_lock(self.root.parent / "project-memory.lock", wait=True, busy="Project memory is busy."):
                update_project_memory(self.project, self.root, self.state)
        except (LoopError, OSError, ValueError) as exc:
            if not self.reported_memory_error:
                print(f"Project memory could not be updated: {exc}", flush=True)
                self.reported_memory_error = True

    def set_status(self, status, summary):
        self.state.update(status=status, summary=summary)
        self.checkpoint()
        print(f"{status}: {summary}", flush=True)
        if status not in {"complete", "error"} and self.state["best"]:
            print(f"Best development candidate: {self.root / self.state['best']['folder'] / 'candidate'}")
        return 0 if status == "complete" else 1

    def start(self, brief_path, resume, *, full=False, problem=None):
        self.root.mkdir(parents=True, exist_ok=True)
        with run_lock(self.root / "run.lock"):
            if resume or (full and self.state_path.is_file()):
                if not self.state_path.is_file():
                    raise LoopError("No saved run was found. Start with --full or --brief.")
                self.state = load_json(self.state_path)
                if full and not self.state.get("full"):
                    raise LoopError("This is an existing brief-based run. Use --resume or another --name.")
                if problem is not None:
                    if self.state.get("intake") and problem != self.state.get("problem_hint"):
                        raise LoopError("The problem is fixed for this run. Use another --name to change it.")
                    self.state["problem_hint"] = problem
            else:
                if self.state_path.exists():
                    raise LoopError("This run already exists. Use --resume or choose a different --name.")
                brief = FULL_BRIEF if full else brief_path.read_text(encoding="utf-8-sig")
                self.state = new_state(brief)
                if full:
                    self.state.update(full=True, problem_hint=problem)
                save_json(self.state_path, self.state)
            self.project = None if self.state.get("full") else self.workspace
            self.web_search = self.web_search or self.state.get("web_search", "auto")
            self.state["web_search"] = self.web_search
            try:
                return self.advance()
            except KeyboardInterrupt:
                self.set_status("interrupted", "Use --resume to continue from saved progress.")
                return 130
            except (OSError, ValueError, LoopError) as exc:
                self.set_status("error", str(exc))
                return 2

    def request(self, phase, schema, folder, **context):
        self.state.update(status="running", phase=phase)
        self.checkpoint()
        if self.state.get("intake"):
            context["project"] = self.state["intake"]
        result = transport.request(
            phase, schema, folder, self.workspace, self.state["brief"], self.web_search, self.timeout, context,
        )
        if phase != "final":
            research = result["research"]
            self.state["research"] = {
                "status": research["status"], "note": research["note"], "phase": phase,
            }
            sources = self.state.setdefault("sources", {})
            for source in research["sources"]:
                sources.pop(source["url"], None)
                sources[source["url"]] = source
        return result

    def prepare_project(self):
        if self.state.get("intake"):
            project, digest = check_project(self.workspace, self.state["intake"])
            if self.state["statement_sha256"] != digest:
                raise LoopError("The original statement changed. Use another --name for the new version.")
            self.project = project
            return True
        with run_lock(self.root.parent / "intake.lock", busy="Another run is arranging this workspace."):
            result = self.request("intake", INTAKE, self.root, problem_hint=self.state["problem_hint"])
            if result["status"] == "blocked":
                self.set_status("blocked", result["summary"])
                return False
            if len(result["projects"]) != 1:
                raise LoopError("Intake must select exactly one project.")
            record = result["projects"][0]
            project, digest = check_project(self.workspace, record)
            self.project = project
            self.state.update(intake=record, statement_sha256=digest)
            self.checkpoint()
        return True

    def checked_candidate(self, entry):
        candidate = (self.root / entry["folder"] / "candidate").resolve()
        if not candidate.is_relative_to(self.root.resolve()):
            raise LoopError("The candidate directory is outside this run.")
        if hash_artifacts(candidate, entry["artifacts"]) != entry["artifacts"]:
            raise LoopError(f"Previously reviewed artifacts have changed in {candidate}.")
        return candidate.relative_to(self.workspace).as_posix()

    def audit(self, entry, plan, *, final=False):
        candidate = self.checked_candidate(entry)
        best = self.state["best"]
        incumbent = self.checked_candidate(best) if best else None
        context = {"submission": entry["submission"]} if self.state.get("full") else {}
        audit = self.request(
            "final" if final else "review", FINAL if final else REVIEW, self.root / entry["folder"],
            plan=plan, candidate=candidate, artifacts=list(entry["artifacts"]),
            incumbent=incumbent, prior_development_feedback=self.state["feedback"], **context,
        )
        self.checked_candidate(entry)
        if best:
            self.checked_candidate(best)
        validate_audit(audit, plan, final=final, has_incumbent=best is not None)
        return audit

    def solve(self, plan, incumbent):
        folder = Path(tempfile.mkdtemp(prefix="round-", dir=self.root))
        candidate = folder / "candidate"
        candidate.mkdir()
        full = self.state.get("full")
        solution = self.request(
            "solve", FULL_SOLUTION if full else SOLUTION, folder, round_number=len(self.state["rounds"]) + 1, plan=plan,
            candidate=candidate.relative_to(self.workspace).as_posix(), incumbent=incumbent,
            feedback=self.state["feedback"], stale_rounds=self.state["stale_rounds"],
        )
        if solution["status"] == "blocked":
            self.set_status("blocked", solution["summary"])
            return None
        if candidate.resolve() != candidate:
            raise LoopError("The candidate directory must remain in its original location.")
        entry = {"folder": folder.name, "artifacts": hash_artifacts(candidate, solution["artifacts"])}
        if full:
            check_submission(entry["artifacts"], solution["submission"])
            entry["submission"] = solution["submission"]
        return entry

    def finish(self, summary):
        entry = self.state["accepted"]
        path = self.checked_candidate(entry)
        if self.state.get("full"):
            self.state["phase"] = "delivery"
            self.checkpoint()
            delivery = publish(self.project, self.root.name, self.workspace / path, entry)
            path = delivery.relative_to(self.workspace).as_posix()
            self.state["delivery"] = path
        return self.set_status("complete", f"{summary} Deliverables: {path}")

    def finalize(self, entry, plan):
        audit = self.audit(entry, plan, final=True)
        used_reserved = opened_reserved_evidence(audit, plan)
        if audit["status"] == "pass":
            self.state.update(accepted=entry, pending_final=None)
            summary = "Final checks passed." if used_reserved else audit["summary"]
            return self.finish(summary)
        if used_reserved:
            return self.set_status("final_unverified", "Final checks after opening reserved evidence did not pass.")
        if audit["status"] == "blocked":
            return self.set_status("blocked", audit["summary"])
        feedback = {key: value for key, value in audit.items() if key != "research"}
        self.state.update(pending_final=None, feedback=feedback)
        self.checkpoint()
        return None

    def review_round(self, plan):
        best = self.state["best"]
        incumbent = self.checked_candidate(best) if best else None
        entry = self.state["pending_review"]
        if entry is None:
            entry = self.solve(plan, incumbent)
            if entry is None:
                return 1
            self.state["pending_review"] = entry
            self.checkpoint()
        review = self.audit(entry, plan)
        entry["review"] = review
        self.state["rounds"].append(entry)
        previous_passed = passed(best["review"]) if best else set()
        current_passed = passed(review)
        improved = not best or (
            review["comparison"] != "worse" and previous_passed <= current_passed
            and (review["comparison"] == "better" or previous_passed < current_passed)
        )
        if improved:
            self.state["best"] = entry
            self.state["stale_rounds"] = 0
        else:
            self.state["stale_rounds"] += 1
        self.state.update(feedback=review, pending_review=None)
        if review["status"] == "pass":
            self.state["pending_final"] = entry
        self.checkpoint()
        if review["status"] == "blocked":
            return self.set_status("blocked", review["summary"])
        return None

    def advance(self):
        if self.state["status"] == "final_unverified":
            return self.set_status("final_unverified", self.state["summary"])
        if self.state.get("full") and not self.prepare_project():
            return 1
        if self.state["accepted"]:
            return self.finish("Final checks passed.")
        if self.state["status"] == "stalled":
            self.state["stale_rounds"] = 0
        plan = self.state["plan"]
        if plan is None:
            plan = self.request("plan", PLAN, self.root)
            if plan["status"] == "blocked":
                return self.set_status("blocked", plan["summary"])
            validate_plan(plan)
            self.state["plan"] = plan
            self.checkpoint()

        while self.state["pending_final"] or len(self.state["rounds"]) < self.maximum:
            entry = self.state["pending_final"]
            result = self.finalize(entry, plan) if entry else self.review_round(plan)
            if result is not None:
                return result
            if not self.state["pending_final"] and self.state["stale_rounds"] >= 2:
                return self.set_status("stalled", "Two reviewed rounds without an improved checkpoint.")
        return self.set_status("round_limit", f"Completed {len(self.state['rounds'])} development reviews.")
