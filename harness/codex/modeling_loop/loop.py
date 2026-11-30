"""Advance the saved plan and candidate through development and final review."""

from pathlib import Path
import tempfile

from . import transport
from .contracts import FINAL, PLAN, REVIEW, SOLUTION, LoopError
from .contracts import opened_reserved_evidence, passed, validate_audit, validate_plan
from .memory import update_project_memory
from .storage import hash_artifacts, load_json, new_state, run_lock, save_json


class Loop:
    def __init__(self, workspace, name, maximum, timeout, web_search=None):
        self.workspace = workspace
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
        try:
            with run_lock(self.root.parent / "project-memory.lock", wait=True, busy="Project memory is busy."):
                update_project_memory(self.workspace, self.root, self.state)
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

    def start(self, brief_path, resume):
        self.root.mkdir(parents=True, exist_ok=True)
        with run_lock(self.root / "run.lock"):
            if resume:
                if not self.state_path.is_file():
                    raise LoopError("No saved run was found. Start with --brief.")
                self.state = load_json(self.state_path)
            else:
                if self.state_path.exists():
                    raise LoopError("This run already exists. Use --resume or choose a different --name.")
                self.state = new_state(brief_path)
                save_json(self.state_path, self.state)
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
        audit = self.request(
            "final" if final else "review", FINAL if final else REVIEW, self.root / entry["folder"],
            plan=plan, candidate=candidate, artifacts=list(entry["artifacts"]),
            incumbent=incumbent, prior_development_feedback=self.state["feedback"],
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
        solution = self.request(
            "solve", SOLUTION, folder, round_number=len(self.state["rounds"]) + 1, plan=plan,
            candidate=candidate.relative_to(self.workspace).as_posix(), incumbent=incumbent,
            feedback=self.state["feedback"], stale_rounds=self.state["stale_rounds"],
        )
        if solution["status"] == "blocked":
            self.set_status("blocked", solution["summary"])
            return None
        if candidate.resolve() != candidate:
            raise LoopError("The candidate directory must remain in its original location.")
        return {"folder": folder.name, "artifacts": hash_artifacts(candidate, solution["artifacts"])}

    def finalize(self, entry, plan):
        audit = self.audit(entry, plan, final=True)
        used_reserved = opened_reserved_evidence(audit, plan)
        if audit["status"] == "pass":
            self.state.update(accepted=entry, pending_final=None)
            path = self.checked_candidate(entry)
            summary = "Final checks passed." if used_reserved else audit["summary"]
            return self.set_status("complete", f"{summary} Deliverables: {path}")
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
        if self.state["accepted"]:
            path = self.checked_candidate(self.state["accepted"])
            return self.set_status("complete", f"Reviewed deliverables: {path}")
        if self.state["status"] == "final_unverified":
            return self.set_status("final_unverified", self.state["summary"])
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
