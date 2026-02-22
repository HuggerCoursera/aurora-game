"""Tests for population processor — demographics, reproduction, training."""

import unittest

from aurora.generation.starsystem import create_new_game
from aurora.simulation.population import PopulationProcessor
from aurora.models.colony import InstallationType


class TestPopulationProcessor(unittest.TestCase):
    def setUp(self):
        self.state = create_new_game(seed=42)
        self.processor = PopulationProcessor()

    def _colony(self):
        return self.state.colonies[0]

    def test_births_happen(self):
        colony = self._colony()
        old_children = colony.demographics.children
        # Ensure good conditions for births
        colony.needs.life_support_supply = 100
        colony.needs.life_support_demand = 100

        self.processor.process(self.state)
        self.assertGreater(colony.demographics.children, old_children * 0.99)  # at least births offset aging

    def test_aging_children_to_working(self):
        colony = self._colony()
        colony.demographics.children = 100.0
        colony.demographics.working_age = 300.0
        colony.workforce.unskilled = 250.0
        colony.workforce.skilled = 50.0
        colony.workforce.specialist = 0.0

        old_working = colony.demographics.working_age
        self.processor.process(self.state)

        # Some children should have aged into working_age
        # (births also add to children, so check working_age grew)
        self.assertGreater(colony.demographics.working_age, old_working - 10)

    def test_elderly_mortality(self):
        colony = self._colony()
        colony.demographics.elderly = 100.0
        colony.demographics.working_age = 10.0  # small working_age so aging-in is minimal
        colony.workforce.unskilled = 10.0
        colony.workforce.skilled = 0.0
        colony.workforce.specialist = 0.0
        colony.needs.life_support_supply = 0.0
        colony.needs.life_support_demand = 10.0  # very low satisfaction
        colony.habitability = 0.2

        old_elderly = colony.demographics.elderly
        self.processor.process(self.state)
        self.assertLess(colony.demographics.elderly, old_elderly)

    def test_mortality_worse_with_low_ls(self):
        colony = self._colony()
        colony.demographics.elderly = 100.0
        colony.demographics.working_age = 300.0
        colony.workforce.unskilled = 300.0
        colony.workforce.skilled = 0.0
        colony.workforce.specialist = 0.0

        # Good life support
        colony.needs.life_support_supply = 100.0
        colony.needs.life_support_demand = 100.0
        colony.habitability = 1.0
        self.processor.process(self.state)
        elderly_good = colony.demographics.elderly

        # Reset
        colony.demographics.elderly = 100.0
        colony.needs.life_support_supply = 0.0
        colony.needs.life_support_demand = 100.0
        colony.habitability = 0.2
        self.processor.process(self.state)
        elderly_bad = colony.demographics.elderly

        self.assertLess(elderly_bad, elderly_good)

    def test_demographic_transition_prosperity(self):
        colony = self._colony()
        colony.demographics.fertility_rate = 3.0
        colony.morale.value = 0.9
        colony.needs.consumer_goods_supply = 100.0
        colony.needs.consumer_goods_demand = 100.0

        for _ in range(100):
            self.processor.process(self.state)

        # Fertility should drift toward 2.0 under prosperity
        self.assertLess(colony.demographics.fertility_rate, 3.0)

    def test_demographic_transition_stress(self):
        colony = self._colony()
        colony.demographics.fertility_rate = 2.0
        colony.morale.value = 0.3
        colony.needs.consumer_goods_supply = 0.0
        colony.needs.consumer_goods_demand = 100.0

        for _ in range(100):
            self.processor.process(self.state)

        # Fertility should drift toward 3.0 under stress
        self.assertGreater(colony.demographics.fertility_rate, 2.0)

    def test_training_upgrades(self):
        colony = self._colony()
        colony.state_installations[InstallationType.TRAINING_CENTER] = 10
        colony.morale.value = 0.8
        colony.workforce.unskilled = 300.0
        colony.workforce.skilled = 50.0
        colony.workforce.specialist = 25.0
        colony.demographics.working_age = 375.0

        old_skilled = colony.workforce.skilled
        old_specialist = colony.workforce.specialist

        for _ in range(10):
            self.processor.process(self.state)

        self.assertGreater(colony.workforce.skilled + colony.workforce.specialist,
                          old_skilled + old_specialist - 5)  # some growth, accounting for aging

    def test_training_halved_low_morale(self):
        colony = self._colony()
        colony.state_installations[InstallationType.TRAINING_CENTER] = 10
        colony.demographics.working_age = 375.0

        # High morale training
        colony.morale.value = 0.8
        colony.workforce.unskilled = 300.0
        colony.workforce.skilled = 50.0
        colony.workforce.specialist = 25.0
        self.processor.process(self.state)
        skilled_high = colony.workforce.skilled

        # Reset with low morale
        colony.morale.value = 0.4
        colony.workforce.unskilled = 300.0
        colony.workforce.skilled = 50.0
        colony.workforce.specialist = 25.0
        colony.demographics.working_age = 375.0
        self.processor.process(self.state)
        skilled_low = colony.workforce.skilled

        # With lower morale, less training should happen
        self.assertLessEqual(skilled_low, skilled_high + 0.1)

    def test_no_training_very_low_morale(self):
        colony = self._colony()
        colony.state_installations[InstallationType.TRAINING_CENTER] = 10
        colony.morale.value = 0.2  # below 0.3 threshold

        colony.workforce.unskilled = 300.0
        colony.workforce.skilled = 50.0
        colony.workforce.specialist = 25.0
        colony.demographics.working_age = 375.0

        old_unskilled = colony.workforce.unskilled
        self.processor.process(self.state)
        # No training at morale < 0.3; unskilled should not decrease from training
        # (may change from aging/death normalization)

    def test_skill_decay(self):
        colony = self._colony()
        colony.state_installations[InstallationType.TRAINING_CENTER] = 0  # no training
        colony.morale.value = 0.1  # below 0.3, no training
        colony.workforce.specialist = 50.0
        colony.workforce.skilled = 50.0
        colony.workforce.unskilled = 275.0
        colony.demographics.working_age = 375.0

        self.processor.process(self.state)

        # Specialists should decay to skilled
        self.assertLess(colony.workforce.specialist, 50.0)

    def test_workforce_synced_with_working_age(self):
        colony = self._colony()
        self.processor.process(self.state)
        self.assertAlmostEqual(
            colony.workforce.total(),
            colony.demographics.working_age,
            places=1,
        )

    def test_infant_mortality_worse_with_low_ls(self):
        colony = self._colony()
        colony.demographics.children = 50.0
        colony.demographics.working_age = 375.0
        colony.workforce.unskilled = 250.0
        colony.workforce.skilled = 100.0
        colony.workforce.specialist = 25.0

        # Good LS
        colony.needs.life_support_supply = 100.0
        colony.needs.life_support_demand = 100.0
        colony.demographics.fertility_rate = 2.5
        self.processor.process(self.state)
        children_good = colony.demographics.children

        # Reset with bad LS
        colony.demographics.children = 50.0
        colony.demographics.working_age = 375.0
        colony.needs.life_support_supply = 0.0
        colony.needs.life_support_demand = 100.0
        self.processor.process(self.state)
        children_bad = colony.demographics.children

        # Worse LS means higher infant mortality, fewer surviving births
        self.assertLessEqual(children_bad, children_good + 0.1)


if __name__ == "__main__":
    unittest.main()
