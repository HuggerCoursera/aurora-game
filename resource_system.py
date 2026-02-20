"""
Stellar Flux Economy - Resource System for Aurora-Inspired 4X Game

Core mechanics:
- Resources have RAW and REFINED states
- Some refined resources decay over time (volatility)
- Extraction has environmental side effects
- Processing chains create strategic choices
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ResourceType(Enum):
    """The 6 core resources in the game"""
    STELLARIUM = "stellarium"  # Energy metal (decays when refined)
    CRYONITE = "cryonite"      # Exotic ice (counteracts heat)
    BIOMASS = "biomass"        # Organic matter (renewable)
    GRAVITIC_ORE = "gravitic_ore"  # Heavy construction material
    NOVAGAS = "novagas"        # Volatile stellar plasma
    REGOLITH = "regolith"      # Common minerals


class ResourceState(Enum):
    """Whether resource is raw or processed"""
    RAW = "raw"
    REFINED = "refined"


@dataclass
class ResourceProperties:
    """Static properties of each resource type"""
    name: str
    description: str
    decay_rate_per_turn: float  # 0.0 = stable, 0.02 = 2% loss per turn
    extraction_heat: float  # Habitability penalty per 100 units extracted
    is_renewable: bool  # Can be regenerated from colonies
    transport_weight: float  # Relative cost to move (1.0 = normal)

    # Processing chain
    refined_name: Optional[str] = None  # Name when refined
    refining_efficiency: float = 0.9  # Raw → Refined conversion (0.9 = 10% waste)


# Resource definitions
RESOURCE_DATA = {
    ResourceType.STELLARIUM: ResourceProperties(
        name="Stellarium Ore",
        description="Radioactive metal that powers fusion reactors",
        decay_rate_per_turn=0.0,  # Ore is stable
        extraction_heat=1.0,  # Mining generates significant heat
        is_renewable=False,
        transport_weight=1.0,
        refined_name="Fuel Cells",
        refining_efficiency=0.85  # 15% waste in refining
    ),
    ResourceType.CRYONITE: ResourceProperties(
        name="Cryonite Crystals",
        description="Exotic ice with heat-absorbing properties",
        decay_rate_per_turn=0.0,
        extraction_heat=-0.5,  # Actually cools the environment
        is_renewable=False,
        transport_weight=0.8,
        refined_name="Coolant",
        refining_efficiency=0.95
    ),
    ResourceType.BIOMASS: ResourceProperties(
        name="Biomass",
        description="Organic matter from colonies and garden worlds",
        decay_rate_per_turn=0.01,  # 1% spoilage per turn
        extraction_heat=0.0,
        is_renewable=True,
        transport_weight=0.5,
        refined_name="Food/Polymers",  # Choice at processing time
        refining_efficiency=0.90
    ),
    ResourceType.GRAVITIC_ORE: ResourceProperties(
        name="Gravitic Ore",
        description="Dense mineral with graviton-rich lattice structure",
        decay_rate_per_turn=0.0,
        extraction_heat=0.3,
        is_renewable=False,
        transport_weight=2.5,  # Very heavy to transport
        refined_name="Hull Plating",
        refining_efficiency=0.80  # Significant waste
    ),
    ResourceType.NOVAGAS: ResourceProperties(
        name="Novagas",
        description="Plasma harvested from gas giants and stars",
        decay_rate_per_turn=0.10,  # 10% loss per turn (highly volatile!)
        extraction_heat=0.2,
        is_renewable=False,
        transport_weight=0.3,
        refined_name="Exotic Fuel",
        refining_efficiency=0.70  # Very wasteful process
    ),
    ResourceType.REGOLITH: ResourceProperties(
        name="Silicate Regolith",
        description="Common minerals found on most worlds",
        decay_rate_per_turn=0.0,
        extraction_heat=0.1,
        is_renewable=False,
        transport_weight=1.2,
        refined_name="Components",
        refining_efficiency=0.95
    ),
}

# Refined resource decay rates (override when refined)
REFINED_DECAY_RATES = {
    ResourceType.STELLARIUM: 0.02,  # Fuel cells decay 2%/turn
    ResourceType.CRYONITE: 0.0,     # Coolant is stable
    ResourceType.BIOMASS: 0.05,     # Food spoils faster (5%/turn)
    ResourceType.GRAVITIC_ORE: 0.0, # Hull plating is stable
    ResourceType.NOVAGAS: 0.10,     # Still volatile even when refined
    ResourceType.REGOLITH: 0.0,     # Components are stable
}


@dataclass
class ResourceDeposit:
    """A deposit of raw resources on a celestial body"""
    resource_type: ResourceType
    quantity: float  # Total extractable amount
    accessibility: float  # 0.0 to 1.0, affects extraction rate
    depletion_rate: float = 0.01  # How fast it depletes per extraction

    def extract(self, amount: float) -> float:
        """
        Extract resources from deposit.
        Returns actual amount extracted (limited by accessibility)
        """
        max_extractable = amount * self.accessibility
        actual = min(max_extractable, self.quantity)
        self.quantity -= actual
        return actual


@dataclass
class ResourceStockpile:
    """Storage for a single resource type in one location"""
    resource_type: ResourceType
    state: ResourceState
    quantity: float = 0.0

    def apply_decay(self) -> float:
        """
        Apply per-turn decay. Returns amount lost.
        """
        if self.state == ResourceState.RAW:
            decay_rate = RESOURCE_DATA[self.resource_type].decay_rate_per_turn
        else:  # REFINED
            decay_rate = REFINED_DECAY_RATES[self.resource_type]

        loss = self.quantity * decay_rate
        self.quantity -= loss
        return loss

    def add(self, amount: float):
        """Add resources to stockpile"""
        self.quantity += amount

    def remove(self, amount: float) -> float:
        """Remove resources. Returns actual amount removed."""
        actual = min(amount, self.quantity)
        self.quantity -= actual
        return actual


@dataclass
class ProcessingFacility:
    """A facility that converts raw resources to refined"""
    resource_type: ResourceType
    efficiency_bonus: float = 0.0  # Added to base refining_efficiency
    throughput_per_turn: float = 100.0

    # Biomass choice: what to produce
    biomass_output_choice: Optional[str] = None  # "food" or "polymers"

    def process(self, raw_stockpile: ResourceStockpile,
                refined_stockpile: ResourceStockpile,
                amount: float) -> float:
        """
        Process raw resources into refined.
        Returns amount of refined resources produced.
        """
        # Limit by throughput
        to_process = min(amount, self.throughput_per_turn)

        # Check availability
        available = raw_stockpile.remove(to_process)

        # Apply efficiency
        base_eff = RESOURCE_DATA[self.resource_type].refining_efficiency
        total_eff = min(1.0, base_eff + self.efficiency_bonus)

        produced = available * total_eff
        refined_stockpile.add(produced)

        return produced


@dataclass
class ColonyResourceSystem:
    """Complete resource system for a colony"""
    stockpiles: dict[tuple[ResourceType, ResourceState], ResourceStockpile] = field(
        default_factory=dict
    )
    deposits: list[ResourceDeposit] = field(default_factory=list)
    facilities: list[ProcessingFacility] = field(default_factory=list)

    habitability: float = 1.0  # Affected by extraction heat

    def get_stockpile(self, resource_type: ResourceType,
                     state: ResourceState) -> ResourceStockpile:
        """Get or create stockpile for a resource"""
        key = (resource_type, state)
        if key not in self.stockpiles:
            self.stockpiles[key] = ResourceStockpile(resource_type, state)
        return self.stockpiles[key]

    def mine_resources(self, resource_type: ResourceType, amount: float) -> float:
        """
        Extract raw resources from deposits.
        Updates habitability based on extraction heat.
        """
        total_extracted = 0.0

        for deposit in self.deposits:
            if deposit.resource_type == resource_type:
                extracted = deposit.extract(amount - total_extracted)
                total_extracted += extracted

                if total_extracted >= amount:
                    break

        if total_extracted > 0:
            # Add to raw stockpile
            stockpile = self.get_stockpile(resource_type, ResourceState.RAW)
            stockpile.add(total_extracted)

            # Apply heat penalty
            heat = RESOURCE_DATA[resource_type].extraction_heat
            heat_impact = (total_extracted / 100.0) * heat
            self.habitability -= heat_impact * 0.01  # Scale factor

        return total_extracted

    def process_turn(self):
        """
        Run end-of-turn processing:
        - Apply decay to all stockpiles
        - Regenerate biomass based on habitability
        """
        # Apply decay
        for stockpile in self.stockpiles.values():
            stockpile.apply_decay()

        # Regenerate biomass (renewable resource)
        if self.habitability > 0:
            biomass_growth = self.habitability * 10.0  # 10 units at 100% habitability
            biomass_stockpile = self.get_stockpile(
                ResourceType.BIOMASS, ResourceState.RAW
            )
            biomass_stockpile.add(biomass_growth)


# Example usage and testing
if __name__ == "__main__":
    # Create a colony with some deposits
    colony = ColonyResourceSystem()

    # Add resource deposits
    colony.deposits.append(ResourceDeposit(
        resource_type=ResourceType.STELLARIUM,
        quantity=10000.0,
        accessibility=0.8
    ))
    colony.deposits.append(ResourceDeposit(
        resource_type=ResourceType.CRYONITE,
        quantity=5000.0,
        accessibility=0.6
    ))
    colony.deposits.append(ResourceDeposit(
        resource_type=ResourceType.GRAVITIC_ORE,
        quantity=15000.0,
        accessibility=0.7
    ))

    # Add processing facilities
    colony.facilities.append(ProcessingFacility(
        resource_type=ResourceType.STELLARIUM,
        efficiency_bonus=0.05,
        throughput_per_turn=100.0
    ))

    print("=== Turn 1: Mining ===")
    print(f"Initial habitability: {colony.habitability:.2f}")

    # Mine some stellarium
    extracted = colony.mine_resources(ResourceType.STELLARIUM, 200.0)
    print(f"Mined {extracted:.1f} Stellarium Ore")
    print(f"Habitability after mining: {colony.habitability:.3f}")

    # Check stockpile
    stellarium_raw = colony.get_stockpile(ResourceType.STELLARIUM, ResourceState.RAW)
    print(f"Raw Stellarium stockpile: {stellarium_raw.quantity:.1f}")

    print("\n=== Turn 2: Processing ===")
    # Process some stellarium
    stellarium_refined = colony.get_stockpile(
        ResourceType.STELLARIUM, ResourceState.REFINED
    )
    facility = colony.facilities[0]
    produced = facility.process(stellarium_raw, stellarium_refined, 100.0)
    print(f"Processed 100 ore → {produced:.1f} Fuel Cells")
    print(f"Refined stockpile: {stellarium_refined.quantity:.1f}")

    print("\n=== Turn 3: Decay ===")
    # Apply decay
    colony.process_turn()
    print(f"After decay, Fuel Cells: {stellarium_refined.quantity:.2f}")
    print(f"Biomass regenerated: {colony.get_stockpile(ResourceType.BIOMASS, ResourceState.RAW).quantity:.1f}")

    print("\n=== Turn 4: More decay ===")
    colony.process_turn()
    print(f"After 2nd decay, Fuel Cells: {stellarium_refined.quantity:.2f}")

    print("\n=== Resource Properties Summary ===")
    for res_type, props in RESOURCE_DATA.items():
        print(f"\n{props.name}:")
        print(f"  Refined as: {props.refined_name}")
        print(f"  Decay (raw): {props.decay_rate_per_turn*100:.1f}% per turn")
        print(f"  Decay (refined): {REFINED_DECAY_RATES[res_type]*100:.1f}% per turn")
        print(f"  Extraction heat: {props.extraction_heat:+.1f}")
        print(f"  Transport weight: {props.transport_weight:.1f}x")
        print(f"  Refining efficiency: {props.refining_efficiency*100:.0f}%")
