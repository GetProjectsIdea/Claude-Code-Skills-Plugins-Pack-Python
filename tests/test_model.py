from conftest import PLUGIN

from skillpack.model import LISTING_CAP, load_plugin, load_skills_dir


def test_real_plugin_loads_five_skills_and_one_agent():
    p = load_plugin(PLUGIN)
    assert p.name == "campus-dev-skills" and p.version == "1.0.0"
    assert [s.name for s in p.skills] == ["commit-message", "project-report", "pytest-writer", "readme-polish", "viva-prep"]
    assert [a.name for a in p.agents] == ["code-mentor"]


def test_commit_message_is_manual_only():
    s = load_plugin(PLUGIN).skill("commit-message")
    assert not s.model_invocable and s.user_invocable


def test_description_falls_back_to_first_body_line(make_plugin):
    root = make_plugin(skills={"plain": "# Summarise the repo in three lines\n\nMore text."})
    assert load_plugin(root).skill("plain").description == "Summarise the repo in three lines"


def test_listing_text_is_capped(make_plugin):
    long = "word " * 400
    root = make_plugin(skills={"big": f"---\ndescription: {long}\nwhen_to_use: {long}\n---\nbody"})
    assert len(load_plugin(root).skill("big").listing_text) == LISTING_CAP


def test_load_skills_dir_treats_folder_as_plugin(tmp_path):
    (tmp_path / "skills" / "hello").mkdir(parents=True)
    (tmp_path / "skills" / "hello" / "SKILL.md").write_text("---\ndescription: Say hello to the user nicely\n---\nHi")
    p = load_skills_dir(tmp_path / "skills")
    assert [s.name for s in p.skills] == ["hello"]
