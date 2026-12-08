from backend.config import REPO_ROOT


def test_every_requirement_is_pinned_to_an_exact_version():
    lines = [l.strip() for l in (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()]
    requirements = [l for l in lines if l and not l.startswith("#")]
    assert requirements and all("==" in r for r in requirements)
