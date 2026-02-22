"""Game engine — tick processing pipeline."""

from __future__ import annotations

from typing import Protocol

from aurora.state import GameState


class TickProcessor(Protocol):
    def process(self, state: GameState) -> list[str]: ...


class GameEngine:
    def __init__(self):
        from aurora.simulation.extraction import ExtractionProcessor
        from aurora.simulation.refinement import RefinementProcessor
        from aurora.simulation.decay import DecayProcessor
        from aurora.simulation.economy import EconomyProcessor
        from aurora.simulation.shipyard import ShipyardProcessor
        from aurora.simulation.production import ProductionProcessor
        from aurora.simulation.trade import TradeProcessor
        from aurora.simulation.research import ResearchProcessor
        from aurora.simulation.population import PopulationProcessor

        self.processors: list[TickProcessor] = [
            ExtractionProcessor(),
            RefinementProcessor(),
            DecayProcessor(),
            EconomyProcessor(),
            ShipyardProcessor(),
            ProductionProcessor(),
            TradeProcessor(),
            ResearchProcessor(),
            PopulationProcessor(),
        ]

    def tick(self, state: GameState) -> list[str]:
        events: list[str] = []
        for proc in self.processors:
            events.extend(proc.process(state))
        state.advance_date()
        state.events = events
        return events

    def tick_n(self, state: GameState, n: int) -> list[str]:
        all_events: list[str] = []
        for _ in range(n):
            all_events.extend(self.tick(state))
        return all_events
