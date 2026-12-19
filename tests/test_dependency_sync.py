"""Guard against drift between requirements.txt and pyproject.toml base deps.

requirements.txt is a convenience mirror of the canonical [project] dependencies;
this test fails as soon as someone changes one file without the other.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _pyproject_base_deps() -> list[str]:
	text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
	match = re.search(r"^dependencies = \[(.*?)^\]", text, re.M | re.S)
	assert match, "could not find [project] dependencies in pyproject.toml"
	return sorted(re.findall(r'"([^"]+)"', match.group(1)))


def _requirements_deps() -> list[str]:
	lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
	return sorted(
		line.strip()
		for line in lines
		if line.strip() and not line.strip().startswith("#")
	)


class DependencySyncTests(unittest.TestCase):
	def test_requirements_mirror_pyproject_base_deps(self):
		self.assertEqual(_pyproject_base_deps(), _requirements_deps())


if __name__ == "__main__":
	unittest.main()