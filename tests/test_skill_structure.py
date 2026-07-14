from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "auditable-synthetic-data"


def test_skill_metadata_and_progressive_disclosure() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    _, frontmatter, body = text.split("---", 2)
    metadata = yaml.safe_load(frontmatter)

    assert set(metadata) == {"name", "description"}
    assert metadata["name"] == "auditable-synthetic-data"
    assert "synthetic" in metadata["description"].lower()
    assert "references/source-verification.md" in body
    assert "references/data-contract.md" in body
    assert not (SKILL / "README.md").exists()


def test_openai_interface_matches_skill() -> None:
    metadata = yaml.safe_load((SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"))
    interface = metadata["interface"]

    assert interface["display_name"] == "Auditable Synthetic Data"
    assert 25 <= len(interface["short_description"]) <= 64
    assert "$auditable-synthetic-data" in interface["default_prompt"]
