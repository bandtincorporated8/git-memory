#!/usr/bin/env python3
"""
Tests for git-memory.
Run: python3 -m pytest tests/ -v
Or:  python3 tests/test_git_memory.py
"""

import os
import sys
import json
import sqlite3
import tempfile
import subprocess
import shutil
import unittest
from pathlib import Path

# Add parent dir to path so we can import git-memory as a module
SCRIPT = Path(__file__).parent.parent / "git-memory"


def run_gm(*args, cwd=None):
    """Run git-memory command and return (returncode, stdout, stderr)."""
    cmd = [sys.executable, str(SCRIPT)] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout, r.stderr


class TestGitMemory(unittest.TestCase):
    """Integration tests using a temporary git repo."""

    def setUp(self):
        """Create a temporary git repo with some commits."""
        self.tmpdir = tempfile.mkdtemp(prefix="git-memory-test-")
        self.repo = Path(self.tmpdir) / "test-repo"
        self.repo.mkdir()

        # Init git repo
        subprocess.run(["git", "init"], cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@test.com"],
                       cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"],
                       cwd=str(self.repo), capture_output=True)

        # Create some files and commits
        src = self.repo / "src"
        src.mkdir()

        # Commit 1: initial
        (self.repo / "README.md").write_text("# Test Project\n")
        subprocess.run(["git", "add", "."], cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "chore: initial commit"],
                       cwd=str(self.repo), capture_output=True)

        # Commit 2: feature
        (src / "parser.py").write_text('"""Parse input data into structured format."""\ndef parse(data): pass\n')
        subprocess.run(["git", "add", "."], cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "feat: add data parser module"],
                       cwd=str(self.repo), capture_output=True)

        # Commit 3: another feature
        (src / "api.py").write_text('"""REST API server with FastAPI."""\ndef create_app(): pass\n')
        subprocess.run(["git", "add", "."], cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "feat: REST API server with health endpoint"],
                       cwd=str(self.repo), capture_output=True)

        # Commit 4: fix
        (src / "parser.py").write_text('"""Parse input data into structured format."""\ndef parse(data):\n    if not data: return None\n    return data\n')
        subprocess.run(["git", "add", "."], cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "fix: handle empty input in parser"],
                       cwd=str(self.repo), capture_output=True)

        # Commit 5: docs
        (self.repo / "README.md").write_text("# Test Project\n\nA test project for git-memory.\n")
        subprocess.run(["git", "add", "."], cwd=str(self.repo), capture_output=True)
        subprocess.run(["git", "commit", "-m", "docs: update README with description"],
                       cwd=str(self.repo), capture_output=True)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_init(self):
        """Test git-memory init creates DB and config."""
        code, out, err = run_gm("init", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("initialized", out)
        self.assertTrue((self.repo / ".git-memory" / "memory.db").exists())
        self.assertTrue((self.repo / ".git-memory" / "config.json").exists())

        # Check gitignore updated
        gi = (self.repo / ".gitignore").read_text()
        self.assertIn(".git-memory/", gi)

    def test_sync(self):
        """Test sync imports commits and extracts features."""
        run_gm("init", cwd=str(self.repo))
        code, out, err = run_gm("sync", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("5 new commits", out)
        self.assertIn("2 new features", out)  # 2 feat: commits

    def test_query(self):
        """Test semantic search finds relevant results."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))

        code, out, err = run_gm("query", "parser", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("parser", out.lower())
        self.assertIn("FEATURE", out)

    def test_query_no_results(self):
        """Test query with no matches."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))

        code, out, err = run_gm("query", "xyznonexistent123", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("No results", out)

    def test_features(self):
        """Test listing features."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))

        code, out, err = run_gm("features", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("Features (2)", out)
        self.assertIn("data parser", out)
        self.assertIn("REST API", out)

    def test_add_decision(self):
        """Test recording a decision."""
        run_gm("init", cwd=str(self.repo))

        code, out, err = run_gm("add-decision", "Use SQLite for storage",
                                 "--importance", "high", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("recorded", out)

        code, out, err = run_gm("decisions", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("SQLite", out)
        self.assertIn("high", out)

    def test_add_anti_pattern(self):
        """Test recording an anti-pattern."""
        run_gm("init", cwd=str(self.repo))

        code, out, err = run_gm("add-anti", "Never delete the production database",
                                 "--rule", "Always backup first",
                                 "--severity", "critical", cwd=str(self.repo))
        self.assertEqual(code, 0)

        code, out, err = run_gm("anti-patterns", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("CRITICAL", out)
        self.assertIn("backup", out)

    def test_files(self):
        """Test file mapping."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", "--force", cwd=str(self.repo))

        code, out, err = run_gm("files", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("parser.py", out)
        self.assertIn("api.py", out)

    def test_file_for(self):
        """Test finding files by topic."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", "--force", cwd=str(self.repo))

        code, out, err = run_gm("file-for", "parsing data", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("parser", out.lower())

    def test_status(self):
        """Test status output."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))

        code, out, err = run_gm("status", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("commits:", out)
        self.assertIn("features:", out)
        self.assertIn("test-repo", out)

    def test_sync_if_stale_skips(self):
        """Test --if-stale skips when fresh."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))

        # Second sync should skip
        code, out, err = run_gm("sync", "--if-stale", cwd=str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("Fresh", out)

    def test_config_auto_detect(self):
        """Test config auto-detects Python files."""
        run_gm("init", cwd=str(self.repo))
        cfg = json.loads((self.repo / ".git-memory" / "config.json").read_text())
        self.assertIn(".py", cfg["file_extensions"])

    def test_not_git_repo(self):
        """Test error when not in a git repo."""
        non_git = Path(self.tmpdir) / "not-a-repo"
        non_git.mkdir()
        code, out, err = run_gm("init", cwd=str(non_git))
        self.assertEqual(code, 1)
        self.assertIn("Not inside a git", out)

    def test_idempotent_sync(self):
        """Test that syncing twice doesn't duplicate data."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))
        run_gm("sync", "--force", cwd=str(self.repo))

        code, out, err = run_gm("status", cwd=str(self.repo))
        self.assertIn("commits: 5", out)  # Still 5, not 10

    def test_commit_categorization(self):
        """Test commits are categorized correctly."""
        run_gm("init", cwd=str(self.repo))
        run_gm("sync", cwd=str(self.repo))

        db = sqlite3.connect(str(self.repo / ".git-memory" / "memory.db"))
        cats = dict(db.execute(
            "SELECT category, COUNT(*) FROM commits GROUP BY category"
        ).fetchall())
        db.close()

        self.assertEqual(cats.get("feat", 0), 2)
        self.assertEqual(cats.get("fix", 0), 1)
        self.assertEqual(cats.get("docs", 0), 1)
        self.assertEqual(cats.get("chore", 0), 1)


def _load_gm():
    """Load git-memory script as a module (no .py extension)."""
    import importlib.util
    spec = importlib.util.spec_from_loader(
        "gm", importlib.machinery.SourceFileLoader("gm", str(SCRIPT)))
    gm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gm)
    return gm


class TestBM25(unittest.TestCase):
    """Unit tests for BM25 search logic."""

    def test_synonym_expansion(self):
        """Test that synonyms are expanded."""
        gm = _load_gm()
        lookup = gm.build_synonym_lookup()
        self.assertIn("alert", lookup["notification"])
        self.assertIn("notification", lookup["alert"])

        weights = gm.expand_query(["notification"], lookup)
        self.assertEqual(weights["notification"], 1.0)
        self.assertIn("alert", weights)
        self.assertEqual(weights["alert"], 0.5)

    def test_custom_synonyms(self):
        """Test custom synonym injection."""
        gm = _load_gm()
        custom = {"pizza": ["calzone", "focaccia"]}
        lookup = gm.build_synonym_lookup(custom)
        self.assertIn("calzone", lookup["pizza"])
        self.assertIn("pizza", lookup["calzone"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
