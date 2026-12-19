import ast
import pathlib
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SKILL_DIR = REPO_ROOT / "skills" / "local-project-management"
SCRIPT = SKILL_DIR / "scripts" / "planning.py"
ASSETS = SKILL_DIR / "assets"
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


def run_cli(*args: str, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


class ValidateTests(unittest.TestCase):
    def test_happy_path_exits_zero_with_no_output(self) -> None:
        root = FIXTURES / "happy-path" / "planning"
        result = run_cli("validate", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_duplicate_id_names_both_files(self) -> None:
        root = FIXTURES / "duplicate-id" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("T-12", result.stderr)
        self.assertIn("0012-branch-a.md", result.stderr)
        self.assertIn("0012-branch-b.md", result.stderr)

    def test_broken_link_reports_target_and_file(self) -> None:
        root = FIXTURES / "broken-link" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("D-7", result.stderr)
        self.assertIn("0000-broken.md", result.stderr)

    def test_missing_goal_field_and_empty_why_section_both_reported(self) -> None:
        root = FIXTURES / "missing-goal-and-why" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("0000-no-goal.md", result.stderr)
        self.assertIn("goal", result.stderr)
        self.assertIn("0000-empty-why.md", result.stderr)
        self.assertIn("## Why", result.stderr)

    def test_unknown_task_status_rejected(self) -> None:
        root = FIXTURES / "unknown-status" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("0000-doing.md", result.stderr)
        self.assertIn("doing", result.stderr)

    def test_rejected_decision_status_is_valid(self) -> None:
        root = FIXTURES / "rejected-decision" / "planning"
        result = run_cli("validate", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_filename_and_folder_mismatch_both_reported(self) -> None:
        root = FIXTURES / "filename-and-folder-mismatch" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("0003-foo.md", result.stderr)
        self.assertIn("0000-misplaced.md", result.stderr)

    def test_frontmatter_subset_errors_include_line_numbers(self) -> None:
        root = FIXTURES / "subset-errors" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("0000-nested.md:", result.stderr)
        self.assertRegex(result.stderr, r"0000-nested\.md:\d+:")
        self.assertIn("0001-multiline.md:", result.stderr)
        self.assertRegex(result.stderr, r"0001-multiline\.md:\d+:")

    def test_supersession_mismatch_reported(self) -> None:
        root = FIXTURES / "supersession-mismatch" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("D-1", result.stderr)
        self.assertIn("0002-new.md", result.stderr)

    def test_supersession_consistent_pair_is_valid(self) -> None:
        root = FIXTURES / "supersession-valid" / "planning"
        result = run_cli("validate", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_missing_readme_reported(self) -> None:
        root = FIXTURES / "missing-readme" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("README.md", result.stderr)

    def test_wrong_format_version_reported(self) -> None:
        root = FIXTURES / "wrong-version" / "planning"
        result = run_cli("validate", str(root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("README.md", result.stderr)
        self.assertIn("format_version", result.stderr)

    def test_filled_templates_pass_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "planning"
            (root / "tasks").mkdir(parents=True)
            (root / "decisions").mkdir(parents=True)

            (root / "README.md").write_text(
                (ASSETS / "README.md").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            task_text = (ASSETS / "task.md").read_text(encoding="utf-8")
            for token, value in [
                ("__ID__", "T-0"),
                ("__TITLE__", "Initial setup"),
                ("__STATUS__", "todo"),
                ("__DATE__", "2026-12-19"),
                ("__GOAL__", "Establish initial project structure"),
                ("__GOAL_BODY__", "All base repository files exist and validate cleanly."),
                ("__STEP__", "Copy templates"),
            ]:
                task_text = task_text.replace(token, value)
            (root / "tasks" / "0000-initial-setup.md").write_text(task_text, encoding="utf-8")

            decision_text = (ASSETS / "decision.md").read_text(encoding="utf-8")
            for token, value in [
                ("__ID__", "D-0"),
                ("__TITLE__", "Keep planning local"),
                ("__STATUS__", "accepted"),
                ("__DATE__", "2026-12-19"),
                ("__WHY__", "Keep planning versioned alongside source code"),
                ("__SITUATION__", "Work tracking needs to work offline."),
                ("__OPTION__", "Local markdown files vs hosted tracker"),
                ("__REASON__", "Local files can be indexed with code."),
                ("__CONSEQUENCES__", "Tasks live under planning/tasks/."),
            ]:
                decision_text = decision_text.replace(token, value)
            (root / "decisions" / "0000-keep-planning-local.md").write_text(
                decision_text, encoding="utf-8"
            )

            result = run_cli("validate", str(root))
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr, "")


class NextIdTests(unittest.TestCase):
    def test_missing_planning_folder_returns_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = pathlib.Path(tmp) / "planning"
            result = run_cli("next-id", "task", str(missing))
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertEqual(result.stdout.strip(), "0")

    def test_sequential_tasks_returns_highest_plus_one(self) -> None:
        root = FIXTURES / "next-id-seq" / "planning"
        result = run_cli("next-id", "task", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout.strip(), "5")

    def test_gapped_tasks_returns_highest_plus_one(self) -> None:
        root = FIXTURES / "next-id-gap" / "planning"
        result = run_cli("next-id", "task", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout.strip(), "4")

    def test_missing_decisions_subfolder_returns_zero(self) -> None:
        root = FIXTURES / "next-id-gap" / "planning"
        result = run_cli("next-id", "decision", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stdout.strip(), "0")


class ListTests(unittest.TestCase):
    def test_list_open_groups_in_progress_ready_blocked_and_omits_closed(self) -> None:
        root = FIXTURES / "list-ordering" / "planning"
        result = run_cli("list", str(root), "--open")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        out = result.stdout

        # Closed items are omitted with --open
        self.assertNotIn("T-0 [", out)
        self.assertNotIn("T-5 [", out)
        self.assertNotIn("D-1 [", out)

        # Open items appear with ID, status, title, and goal/why
        self.assertIn("T-1", out)
        self.assertIn("Finish active work", out)
        self.assertIn("T-3", out)
        self.assertIn("T-4", out)
        self.assertIn("T-2", out)
        self.assertIn("D-0", out)
        self.assertIn("Decide storage backend", out)

        # Ordering: in-progress (T-1) before ready todo by ID (T-3 then T-4) before blocked (T-2)
        pos_in_progress = out.index("T-1")
        pos_ready_low = out.index("T-3")
        pos_ready_high = out.index("T-4")
        pos_blocked_header = out.index("Blocked")
        pos_blocked_task = out.index("T-2")

        self.assertLess(pos_in_progress, pos_ready_low)
        self.assertLess(pos_ready_low, pos_ready_high)
        self.assertLess(pos_ready_high, pos_blocked_header)
        self.assertLess(pos_blocked_header, pos_blocked_task)

    def test_list_without_open_includes_closed_documents(self) -> None:
        root = FIXTURES / "list-ordering" / "planning"
        result = run_cli("list", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        out = result.stdout
        self.assertIn("T-0 [", out)
        self.assertIn("T-5 [", out)
        self.assertIn("D-1 [", out)

    def test_list_accepts_open_flag_before_root(self) -> None:
        root = FIXTURES / "list-ordering" / "planning"
        result = run_cli("list", "--open", str(root))
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertNotIn("T-0 [", result.stdout)
        self.assertIn("T-1 [", result.stdout)

    def test_default_root_uses_cwd_planning(self) -> None:
        fixture_parent = FIXTURES / "happy-path"
        result = run_cli("validate", cwd=fixture_parent)
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        next_result = run_cli("next-id", "task", cwd=fixture_parent)
        self.assertEqual(next_result.returncode, 0, msg=next_result.stderr)
        self.assertEqual(next_result.stdout.strip(), "2")


class StdlibOnlyTests(unittest.TestCase):
    def test_script_uses_only_python_stdlib(self) -> None:
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        non_stdlib = imported - sys.stdlib_module_names
        self.assertEqual(non_stdlib, set(), msg=f"Non-stdlib imports found: {non_stdlib}")


if __name__ == "__main__":
    unittest.main()
