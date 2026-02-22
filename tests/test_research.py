"""Tests for research processor."""

import random
import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.research import ResearchProcessor
from aurora.models.colony import InstallationType
from aurora.models.research import ResearchProject


class TestResearchProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = ResearchProcessor()

    def test_ip_accumulates(self):
        colony = self.state.colonies[0]
        colony.active_research = "efficient_extraction"
        colony.state_installations[InstallationType.RESEARCH_LAB] = 10

        random.seed(999)  # avoid accidents
        self.processor.process(self.state)

        proj = self.state.tech_tree.projects.get("efficient_extraction")
        self.assertIsNotNone(proj)
        self.assertGreater(proj.discovery_progress, 0)

    def test_discovery_at_threshold(self):
        colony = self.state.colonies[0]
        colony.active_research = "efficient_extraction"
        colony.state_installations[InstallationType.RESEARCH_LAB] = 100  # many labs

        # Pre-load progress close to discovery
        tech = self.state.tech_tree.get_tech("efficient_extraction")
        self.state.tech_tree.projects["efficient_extraction"] = ResearchProject(
            tech_id="efficient_extraction",
            discovery_progress=tech.discovery_cost - 0.1,
        )

        random.seed(999)
        self.processor.process(self.state)

        proj = self.state.tech_tree.projects["efficient_extraction"]
        self.assertTrue(proj.is_discovered)
        self.assertEqual(proj.refinement_level, 0)

    def test_refinement_increases(self):
        colony = self.state.colonies[0]
        colony.active_research = "efficient_extraction"
        colony.state_installations[InstallationType.RESEARCH_LAB] = 20

        self.state.tech_tree.projects["efficient_extraction"] = ResearchProject(
            tech_id="efficient_extraction",
            discovery_progress=500,
            is_discovered=True,
            refinement_level=0,
        )

        random.seed(999)
        # Run several ticks to accumulate refinement
        for _ in range(50):
            self.processor.process(self.state)

        proj = self.state.tech_tree.projects["efficient_extraction"]
        self.assertGreater(proj.refinement_level, 0)

    def test_prerequisites_enforced(self):
        colony = self.state.colonies[0]
        # cryogenic_processing requires advanced_metallurgy
        colony.active_research = "cryogenic_processing"
        colony.state_installations[InstallationType.RESEARCH_LAB] = 10

        random.seed(999)
        self.processor.process(self.state)

        proj = self.state.tech_tree.projects.get("cryogenic_processing")
        self.assertIsNone(proj)  # should not have started

    def test_breakthrough_seeded(self):
        colony = self.state.colonies[0]
        colony.active_research = "efficient_extraction"
        colony.state_installations[InstallationType.RESEARCH_LAB] = 10

        self.state.tech_tree.projects["efficient_extraction"] = ResearchProject(
            tech_id="efficient_extraction",
            is_discovered=True,
            refinement_level=10,
            breakthrough_risk=0.99,  # almost guaranteed
        )

        random.seed(1)
        events = self.processor.process(self.state)
        # Should have triggered either breakthrough or accident
        has_event = any("Breakthrough" in e or "accident" in e for e in events)
        self.assertTrue(has_event)

    def test_no_labs_no_research(self):
        colony = self.state.colonies[0]
        colony.active_research = "efficient_extraction"
        colony.state_installations[InstallationType.RESEARCH_LAB] = 0

        random.seed(999)
        self.processor.process(self.state)
        proj = self.state.tech_tree.projects.get("efficient_extraction")
        self.assertIsNone(proj)


if __name__ == "__main__":
    unittest.main()
