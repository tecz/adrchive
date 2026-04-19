"""Integration tests for Phase 4 — Claude Code integration."""

import json
import stat

from click.testing import CliRunner

from adrchive.cli import cli


class TestHookScript:
    def test_hook_script_exists(self):
        from pathlib import Path

        hook = Path(__file__).parent.parent / "adrchive" / "hooks" / "stop-hook.sh"
        assert hook.is_file()

    def test_hook_script_is_executable(self):
        from pathlib import Path

        hook = Path(__file__).parent.parent / "adrchive" / "hooks" / "stop-hook.sh"
        assert hook.stat().st_mode & stat.S_IXUSR

    def test_hook_script_content(self):
        from pathlib import Path

        hook = Path(__file__).parent.parent / "adrchive" / "hooks" / "stop-hook.sh"
        content = hook.read_text()
        assert "adrchive auto" in content
        assert "$CLAUDE_PROJECT_DIR" in content
        assert "/dev/stdin" in content


class TestSkillFile:
    def test_skill_file_exists(self):
        from pathlib import Path

        skill = Path(__file__).parent.parent / "adrchive" / "skill" / "SKILL.md"
        assert skill.is_file()

    def test_skill_has_frontmatter(self):
        from pathlib import Path

        skill = Path(__file__).parent.parent / "adrchive" / "skill" / "SKILL.md"
        content = skill.read_text()
        assert content.startswith("---")
        assert "name: adr" in content
        assert "disable-model-invocation: true" in content

    def test_skill_references_drafter_instructions(self):
        from pathlib import Path

        skill = Path(__file__).parent.parent / "adrchive" / "skill" / "SKILL.md"
        content = skill.read_text()
        assert "drafter-instructions.md" in content

    def test_skill_has_key_instructions(self):
        from pathlib import Path

        skill = Path(__file__).parent.parent / "adrchive" / "skill" / "SKILL.md"
        content = skill.read_text()
        assert "$ARGUMENTS" in content
        assert "adrchive index" in content
        assert "DRAFT-" in content
        assert ".adr-config.yml" in content

    def test_drafter_instructions_exists(self):
        from pathlib import Path

        instructions = (
            Path(__file__).parent.parent / "adrchive" / "skill" / "drafter-instructions.md"
        )
        assert instructions.is_file()
        content = instructions.read_text()
        assert "MADR 4.0" in content
        assert "frontmatter" in content.lower()


class TestInitWithHooksAgentMode:
    """Agent mode (default) — no API key required."""

    def test_default_mode_is_agent(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        assert result.exit_code == 0
        assert "agent mode" in result.output.lower()

        settings = tmp_path / ".claude" / "settings.json"
        config = json.loads(settings.read_text())
        hook = config["hooks"]["Stop"][0]["hooks"][0]
        assert hook["type"] == "agent"

    def test_agent_hook_has_prompt(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        config = json.loads((tmp_path / ".claude" / "settings.json").read_text())
        hook = config["hooks"]["Stop"][0]["hooks"][0]
        assert "prompt" in hook
        assert "architectural decision" in hook["prompt"].lower()
        assert hook["async"] is True

    def test_agent_mode_no_hook_script(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        # Agent mode should NOT create the shell script
        assert not (tmp_path / ".claude" / "hooks").exists()

    def test_does_not_duplicate_agent_hook(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])
        result = runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        assert "already configured" in result.output
        config = json.loads((tmp_path / ".claude" / "settings.json").read_text())
        assert len(config["hooks"]["Stop"]) == 1


class TestInitWithHooksCommandMode:
    """Command mode — requires ANTHROPIC_API_KEY."""

    def test_creates_hook_script(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(
            cli, ["init", "--project", str(tmp_path), "--hooks", "--mode", "command"]
        )

        assert result.exit_code == 0

        hook_script = tmp_path / ".claude" / "hooks" / "adrchive-stop.sh"
        assert hook_script.is_file()
        assert hook_script.stat().st_mode & stat.S_IXUSR
        assert "adrchive auto" in hook_script.read_text()

    def test_command_hook_config(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(
            cli, ["init", "--project", str(tmp_path), "--hooks", "--mode", "command"]
        )

        assert result.exit_code == 0
        assert "ANTHROPIC_API_KEY" in result.output

        settings = tmp_path / ".claude" / "settings.json"
        config = json.loads(settings.read_text())
        hook = config["hooks"]["Stop"][0]["hooks"][0]
        assert hook["type"] == "command"
        assert "adrchive" in hook["command"]
        assert hook["async"] is True

    def test_does_not_duplicate_command_hook(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks", "--mode", "command"])
        result = runner.invoke(
            cli, ["init", "--project", str(tmp_path), "--hooks", "--mode", "command"]
        )

        assert "already configured" in result.output
        config = json.loads((tmp_path / ".claude" / "settings.json").read_text())
        assert len(config["hooks"]["Stop"]) == 1


class TestInitWithHooksShared:
    """Tests that apply to both modes."""

    def test_merges_with_existing_settings(self, tmp_path):
        runner = CliRunner()

        claude_dir = tmp_path / ".claude"
        claude_dir.mkdir()
        existing = {
            "permissions": {"allow": ["Bash"]},
            "hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "echo test"}]}]},
        }
        (claude_dir / "settings.json").write_text(json.dumps(existing))

        result = runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])
        assert result.exit_code == 0

        config = json.loads((claude_dir / "settings.json").read_text())

        # Existing settings preserved
        assert config["permissions"]["allow"] == ["Bash"]
        assert "PreToolUse" in config["hooks"]

        # New hook added
        assert "Stop" in config["hooks"]

    def test_init_without_hooks_flag(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path)])

        assert result.exit_code == 0
        assert not (tmp_path / ".claude" / "hooks").exists()
        assert not (tmp_path / ".claude" / "settings.json").exists()


class TestSkillInstallation:
    def test_installs_skill_files(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        assert result.exit_code == 0

        skill_dir = tmp_path / ".claude" / "skills" / "adr"
        assert (skill_dir / "SKILL.md").is_file()
        assert (skill_dir / "drafter-instructions.md").is_file()

        skill_content = (skill_dir / "SKILL.md").read_text()
        assert "name: adr" in skill_content

    def test_does_not_overwrite_customized_skill(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        # User customizes the skill
        skill_file = tmp_path / ".claude" / "skills" / "adr" / "SKILL.md"
        skill_file.write_text("custom content")

        # Run init again
        runner.invoke(cli, ["init", "--project", str(tmp_path), "--hooks"])

        assert skill_file.read_text() == "custom content"

    def test_no_skill_without_hooks_flag(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        assert not (tmp_path / ".claude" / "skills").exists()
