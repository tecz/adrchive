"""Tests for adrchive.naming."""

from datetime import date

from adrchive.naming import (
    adr_filename,
    draft_filename,
    promoted_filename,
    resolve_collision,
    slugify,
)


class TestSlugify:
    def test_simple_title(self):
        assert slugify("Use Redis for Caching") == "use-redis-for-caching"

    def test_strips_special_characters(self):
        assert slugify("Redis vs. Memcached?!") == "redis-vs-memcached"

    def test_strips_leading_trailing_hyphens(self):
        assert slugify("  --Hello World-- ") == "hello-world"

    def test_collapses_multiple_hyphens(self):
        assert slugify("Use --- Redis") == "use-redis"

    def test_handles_numbers(self):
        assert slugify("Use HTTP/2 for API") == "use-http-2-for-api"

    def test_empty_string(self):
        assert slugify("") == ""

    def test_only_special_chars(self):
        assert slugify("!!!") == ""


class TestAdrFilename:
    def test_with_date(self):
        result = adr_filename("Use Redis for Caching", date(2026, 4, 16))
        assert result == "20260416-use-redis-for-caching.md"

    def test_defaults_to_today(self):
        result = adr_filename("Use Redis")
        # Can't assert exact date, but check the format
        assert result.endswith("-use-redis.md")
        assert len(result.split("-")[0]) == 8  # YYYYMMDD


class TestDraftFilename:
    def test_basic(self):
        assert draft_filename("Use Redis for Caching") == "DRAFT-use-redis-for-caching.md"

    def test_special_chars(self):
        assert draft_filename("Redis vs. Memcached?") == "DRAFT-redis-vs-memcached.md"


class TestResolveCollision:
    def test_no_collision(self, tmp_path):
        result = resolve_collision("20260416-use-redis.md", tmp_path)
        assert result == "20260416-use-redis.md"

    def test_single_collision(self, tmp_path):
        (tmp_path / "20260416-use-redis.md").touch()
        result = resolve_collision("20260416-use-redis.md", tmp_path)
        assert result == "20260416-use-redis-2.md"

    def test_multiple_collisions(self, tmp_path):
        (tmp_path / "20260416-use-redis.md").touch()
        (tmp_path / "20260416-use-redis-2.md").touch()
        (tmp_path / "20260416-use-redis-3.md").touch()
        result = resolve_collision("20260416-use-redis.md", tmp_path)
        assert result == "20260416-use-redis-4.md"

    def test_nonexistent_directory(self):
        from pathlib import Path

        result = resolve_collision("test.md", Path("/nonexistent/path"))
        assert result == "test.md"


class TestPromotedFilename:
    def test_basic(self):
        result = promoted_filename("DRAFT-use-redis-for-caching.md", date(2026, 4, 16))
        assert result == "20260416-use-redis-for-caching.md"

    def test_strips_draft_prefix_only(self):
        result = promoted_filename("DRAFT-my-draft.md", date(2026, 1, 1))
        assert result == "20260101-my-draft.md"
