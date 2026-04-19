"""Tests for subtitle generation logic."""
import pytest

from src.types.pipeline import WordTiming, SubtitleGroup


class TestWordTiming:
    def test_basic_creation(self):
        wt = WordTiming(word="Bonjour", start_ms=0, end_ms=500)
        assert wt.word == "Bonjour"
        assert wt.start_ms == 0
        assert wt.end_ms == 500

    def test_timing_conversion_from_seconds(self):
        """Whisper returns seconds; we convert to ms."""
        start_s, end_s = 1.25, 1.75
        wt = WordTiming(
            word="test",
            start_ms=int(start_s * 1000),
            end_ms=int(end_s * 1000),
        )
        assert wt.start_ms == 1250
        assert wt.end_ms == 1750


class TestSubtitleGrouping:
    def _make_words(self, count: int) -> list[WordTiming]:
        return [
            WordTiming(word=f"word{i}", start_ms=i * 500, end_ms=(i + 1) * 500)
            for i in range(count)
        ]

    def _group_words(
        self, words: list[WordTiming], group_size: int = 4
    ) -> list[SubtitleGroup]:
        """Replicate the grouping logic from subtitles.py."""
        groups = []
        for i in range(0, len(words), group_size):
            chunk = words[i : i + group_size]
            groups.append(
                SubtitleGroup(
                    words=chunk,
                    start_ms=chunk[0].start_ms,
                    end_ms=chunk[-1].end_ms,
                )
            )
        return groups

    def test_even_grouping(self):
        words = self._make_words(8)
        groups = self._group_words(words, group_size=4)
        assert len(groups) == 2
        assert len(groups[0].words) == 4
        assert len(groups[1].words) == 4

    def test_uneven_grouping(self):
        words = self._make_words(10)
        groups = self._group_words(words, group_size=4)
        assert len(groups) == 3
        assert len(groups[0].words) == 4
        assert len(groups[1].words) == 4
        assert len(groups[2].words) == 2  # remainder

    def test_group_timing_bounds(self):
        words = self._make_words(8)
        groups = self._group_words(words, group_size=4)
        # First group: word0 (0ms) to word3 (2000ms)
        assert groups[0].start_ms == 0
        assert groups[0].end_ms == 2000
        # Second group: word4 (2000ms) to word7 (4000ms)
        assert groups[1].start_ms == 2000
        assert groups[1].end_ms == 4000

    def test_single_word(self):
        words = self._make_words(1)
        groups = self._group_words(words, group_size=4)
        assert len(groups) == 1
        assert len(groups[0].words) == 1

    def test_find_active_group(self):
        """Test finding active subtitle group at a given time."""
        words = self._make_words(8)
        groups = self._group_words(words, group_size=4)

        time_ms = 1200  # Should be in first group, word2 (1000-1500ms)
        active_group = None
        active_word_idx = None
        for group in groups:
            if group.start_ms <= time_ms <= group.end_ms:
                active_group = group
                for wi, word in enumerate(group.words):
                    if word.start_ms <= time_ms <= word.end_ms:
                        active_word_idx = wi
                        break
                break

        assert active_group is not None
        assert active_group == groups[0]
        assert active_word_idx == 2  # word2


class TestTimeFmt:
    def test_ms_to_timestamp(self):
        from src.utils.time_fmt import ms_to_timestamp

        assert ms_to_timestamp(0) == "00:00:00.000"
        assert ms_to_timestamp(1500) == "00:00:01.500"
        assert ms_to_timestamp(61000) == "00:01:01.000"
        assert ms_to_timestamp(3661500) == "01:01:01.500"

    def test_seconds_to_human(self):
        from src.utils.time_fmt import seconds_to_human

        assert seconds_to_human(5.2) == "5.2s"
        assert seconds_to_human(90.5) == "1m30.5s"
