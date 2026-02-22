"""Tests for GameState save/load."""

import os
import json
import tempfile
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.state import GameState


class TestGameState(unittest.TestCase):
    def test_save_load_roundtrip(self):
        state = create_new_game(seed=42)
        with tempfile.TemporaryDirectory() as tmpdir:
            state.save("test_save", save_dir=tmpdir)
            path = os.path.join(tmpdir, "test_save.json")
            self.assertTrue(os.path.exists(path))

            loaded = GameState.load("test_save", save_dir=tmpdir)
            self.assertEqual(loaded.system.name, state.system.name)
            self.assertEqual(len(loaded.colonies), len(state.colonies))
            self.assertEqual(loaded.current_date, state.current_date)
            self.assertEqual(loaded.tick_days, state.tick_days)
            self.assertEqual(loaded.turn, state.turn)

            # Check colony preservation
            c1 = state.colonies[0]
            c2 = loaded.colonies[0]
            self.assertEqual(c1.name, c2.name)
            self.assertAlmostEqual(c1.demographics.total(), c2.demographics.total())
            self.assertAlmostEqual(c1.morale.value, c2.morale.value)
            self.assertAlmostEqual(c1.habitability, c2.habitability)
            self.assertEqual(
                c1.private_sector.total_installations(),
                c2.private_sector.total_installations(),
            )

            # Check tech tree
            self.assertEqual(
                len(loaded.tech_tree.technologies),
                len(state.tech_tree.technologies),
            )

    def test_load_nonexistent_raises(self):
        with self.assertRaises(FileNotFoundError):
            GameState.load("nonexistent_save_xyz", save_dir=".")

    def test_advance_date(self):
        state = create_new_game(seed=42)
        old_date = state.current_date
        old_turn = state.turn
        state.advance_date()
        self.assertEqual(state.turn, old_turn + 1)
        self.assertGreater(state.current_date, old_date)

    def test_save_creates_directory(self):
        state = create_new_game(seed=42)
        with tempfile.TemporaryDirectory() as tmpdir:
            subdir = os.path.join(tmpdir, "newsaves")
            state.save("test", save_dir=subdir)
            self.assertTrue(os.path.exists(os.path.join(subdir, "test.json")))


if __name__ == "__main__":
    unittest.main()
