# Research System Design - Aurora Game

## Core Concept: Insight-Driven Research with Paradigm Shifts

Instead of simple RP accumulation, research uses **Insight Points** generated from multiple sources and spent on **Research Approaches**. Each technology can be researched through different approaches with trade-offs, and breakthroughs can unlock paradigm shifts.

---

## Mechanical Design

### 1. Core Resources

**Insight Points (IP)** - Generated per turn from:
- Scientists (base generation)
- Completed research (residual insights)
- Research accidents (sometimes)
- Analyzing alien artifacts/wrecks (burst generation)
- Observing phenomena (e.g., hostile weapon impacts on your ships)

**Research Approaches** - Different methods to research the same tech:
- **Theoretical**: Slow, safe, unlocks deeper understanding (enables paradigm shifts)
- **Experimental**: Fast, risky, may cause accidents or breakthroughs
- **Reverse Engineering**: Requires samples, fast but no paradigm access
- **Brute Force**: Expensive in resources, guaranteed but inefficient

### 2. Research Progress Mechanics

Each technology has:
- **Complexity**: Total progress needed (100-1000 points)
- **Stability**: How prone to accidents/breakthroughs (0-100)
- **Paradigm Depth**: Unlock threshold for paradigm shifts (0-3 levels)

Progress is NOT linear:
```
Progress = IP_spent × Approach_multiplier × (1 / Diminishing_Returns_factor)

Diminishing Returns = 1 + (current_progress / complexity)^1.5
```

This means:
- Early progress is fast
- Late progress slows down significantly
- Switching approaches mid-research resets diminishing returns partially
- Sometimes abandoning nearly-complete research for a different approach is optimal

### 3. Breakthroughs & Accidents

Each turn you invest in **Experimental** research:
- Roll d100 against (100 - Stability + Accumulated_Risk)
- **Breakthrough** (roll ≤ 10): Instant 20-40% progress + bonus insight
- **Accident** (roll ≥ 90): Lose 10-30% progress, possible consequences
  - Minor: Wasted resources
  - Major: Scientist injured (reduced IP generation)
  - Critical: Facility damage, research locked for N turns
- **Serendipity** (roll 45-55): Gain progress in random adjacent tech

**Theoretical** research has lower breakthrough chance but unlocks **Paradigms**.

### 4. Paradigm Shifts

When you complete a tech via **Theoretical** approach with sufficient depth:
- Unlock a **Paradigm** (persistent research modifier)
- Paradigms affect entire tech branches
- Mutually exclusive choices create strategic divergence

**Examples**:
- *Energy Weapons Paradigm*:
  - "Beam Coherence Focus" → +20% weapon range, -10% damage
  - "Thermal Saturation" → +30% damage vs armor, but can't research railguns

- *Propulsion Paradigm*:
  - "Reaction Mass Efficiency" → Conventional drives 40% better, locks fusion drives
  - "Exotic Matter Theory" → Unlocks warp research, conventional drives 20% worse

### 5. Research Synergies & Prerequisites

Technologies have:
- **Hard Prerequisites**: Must complete first (traditional tech tree)
- **Soft Synergies**: Having related tech gives bonus progress (up to +50%)
- **Anti-Synergies**: Some paradigms make other techs harder/impossible

---

## Initial Tech Tree (v0.1)

### Propulsion Branch
1. **Chemical Rockets** (Starting tech, free)
   - Complexity: 0
   - Unlocks: Basic ship movement

2. **Ion Drives**
   - Complexity: 200
   - Prerequisites: Chemical Rockets
   - Approaches: Theoretical, Experimental
   - Paradigm: "Efficient Thrust Vector Control" → All drives +15% fuel efficiency

3. **Fusion Torch Drives**
   - Complexity: 500
   - Prerequisites: Ion Drives, Nuclear Fusion
   - Approaches: Theoretical, Experimental
   - Paradigm Choice:
     - "Magnetic Confinement Mastery" → +30% thrust, enables advanced fusion
     - "Inertial Confinement Path" → +20% efficiency, enables pulse drives

### Weapons Branch
4. **Railgun Technology**
   - Complexity: 300
   - Prerequisites: Advanced Materials
   - Approaches: Theoretical, Experimental, Brute Force
   - Paradigm: "Electromagnetic Acceleration" → Unlocks coilguns, mass drivers

5. **Laser Weapons**
   - Complexity: 350
   - Prerequisites: None
   - Approaches: Theoretical, Experimental
   - Paradigm Choice:
     - "Continuous Wave Doctrine" → Better vs shields, worse vs armor
     - "Pulse Laser Doctrine" → Better vs armor, worse vs shields

### Defense Branch
6. **Composite Armor**
   - Complexity: 250
   - Prerequisites: None
   - Approaches: Theoretical, Experimental, Reverse Engineering
   - Paradigm: "Ablative Design Philosophy" → Armor regenerates slowly between battles

7. **Energy Shields**
   - Complexity: 600
   - Prerequisites: Advanced Physics
   - Approaches: Theoretical, Experimental
   - Anti-Synergy: Conflicts with "Ablative Design Philosophy"

### Science Branch
8. **Advanced Physics**
   - Complexity: 400
   - Prerequisites: None
   - Approaches: Theoretical only
   - Paradigm: "Unified Field Theory Foundation" → +25% IP generation, unlocks exotic tech

9. **Sensor Technology**
   - Complexity: 200
   - Prerequisites: None
   - Approaches: Theoretical, Experimental, Brute Force
   - Synergy: +30% progress if Advanced Physics complete

### Infrastructure Branch
10. **Advanced Materials**
    - Complexity: 180
    - Prerequisites: None
    - Approaches: Theoretical, Experimental, Brute Force
    - Paradigm: "Nanostructure Engineering" → All construction 10% faster

11. **Nuclear Fusion**
    - Complexity: 450
    - Prerequisites: Advanced Physics
    - Approaches: Theoretical, Experimental
    - Paradigm: "Civilian Fusion Economy" → +50% energy production, -20% military reactor efficiency

12. **Automated Manufacturing**
    - Complexity: 380
    - Prerequisites: Advanced Materials
    - Approaches: Theoretical, Brute Force
    - Paradigm Choice:
      - "Full Automation" → Build faster, but maintenance costs +30%
      - "Human-Machine Collaboration" → Build slower, maintenance costs -20%

---

## Data Structure Sketches

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

class ResearchApproach(Enum):
    THEORETICAL = "theoretical"
    EXPERIMENTAL = "experimental"
    REVERSE_ENGINEERING = "reverse_engineering"
    BRUTE_FORCE = "brute_force"

class ParadigmType(Enum):
    CHOICE = "choice"  # Player picks one option
    AUTOMATIC = "automatic"  # Single paradigm granted

@dataclass
class Paradigm:
    """A permanent research modifier unlocked by completing tech theoretically"""
    id: str
    name: str
    description: str
    effects: dict[str, float]  # e.g., {"fusion_drive_efficiency": 0.2}
    locks_techs: list[str] = field(default_factory=list)  # Tech IDs now impossible
    unlocks_techs: list[str] = field(default_factory=list)  # Tech IDs now available

@dataclass
class Technology:
    """A researchable technology"""
    id: str
    name: str
    description: str
    complexity: int  # Total progress needed
    stability: int  # 0-100, higher = more stable
    paradigm_depth: int  # 0-3, depth of paradigm unlock

    # Prerequisites
    hard_prereqs: list[str] = field(default_factory=list)  # Must have these
    soft_synergies: dict[str, float] = field(default_factory=dict)  # tech_id: bonus_multiplier

    # Available research approaches
    allowed_approaches: list[ResearchApproach] = field(default_factory=list)

    # Paradigm unlocked (if researched theoretically)
    paradigm_type: Optional[ParadigmType] = None
    paradigm_options: list[Paradigm] = field(default_factory=list)

    # For reverse engineering
    requires_sample: bool = False
    sample_types: list[str] = field(default_factory=list)  # e.g., ["alien_wreck", "artifact"]

@dataclass
class ResearchProject:
    """An active research effort"""
    tech_id: str
    approach: ResearchApproach
    progress: float  # 0 to tech.complexity
    accumulated_risk: int  # For experimental, increases accident chance
    ip_invested: int  # Total IP spent
    turns_active: int

    # Diminishing returns tracking
    last_efficiency: float = 1.0
    approach_switches: int = 0  # How many times approach changed

@dataclass
class Scientist:
    """A scientist generating insights"""
    id: str
    name: str
    specialty: str  # Field they excel in
    base_ip_generation: int  # IP per turn
    current_ip_generation: int  # Modified by injuries, etc.
    injured: bool = False
    injury_recovery_turns: int = 0

    # Experience grows with completed research
    completed_projects: int = 0
    experience_bonus: float = 0.0  # +X% IP generation

@dataclass
class GameResearchState:
    """Player's research state"""
    total_ip: int  # Unspent insight points
    active_projects: list[ResearchProject]
    completed_techs: set[str]
    unlocked_paradigms: list[Paradigm]
    available_techs: set[str]  # Techs that can be started
    locked_techs: set[str]  # Techs locked by paradigm choices

    scientists: list[Scientist]

    # For reverse engineering
    available_samples: dict[str, int]  # sample_type: quantity
```

---

## What Makes Choices Interesting

### 1. **Approach Trade-offs**
- Experimental: Fast but risky. Do you gamble on a breakthrough or play it safe?
- Theoretical: Slower but unlocks paradigms. Worth the investment?
- Reverse Engineering: Requires finding alien tech first. Opportunistic path.
- Brute Force: Guaranteed but expensive. Good for critical-path techs.

### 2. **Paradigm Exclusivity**
- Choosing "Fusion Economy" locks you out of military fusion reactors
- "Full Automation" gives speed but costs maintenance
- These aren't reversible - you're committing to a strategic direction

### 3. **Diminishing Returns Create Pivots**
- A tech at 80% completion might be worth abandoning for a fresh start with a better approach
- Switching approaches mid-research is sometimes optimal
- "Do I push through or restart with new intel?"

### 4. **Risk Management**
- Experimental approach builds accumulated risk
- Do you stop before an accident, or push for a breakthrough?
- Scientists can be injured, reducing your IP generation

### 5. **Synergy Sequencing**
- Research order matters: getting Advanced Physics before Sensors gives bonus
- But Advanced Physics takes longer - do you rush it or go direct?

### 6. **Sample-Driven Opportunism**
- You find an alien wreck with advanced shields
- Do you pause your current research to reverse-engineer it?
- Or save it for later when you have theoretical foundation?

### 7. **Resource Scarcity**
- Limited IP generation means real opportunity costs
- Can't research everything
- Paradigm locks mean some tech becomes permanently unavailable
- Forces specialization and asymmetric strategies

---

## CLI Interface Examples

### Research Status Screen
```
=== RESEARCH STATUS ===
Insight Points: 145 IP
IP Generation: +23 per turn (3 scientists)

Active Projects:
[1] Ion Drives (Experimental)
    Progress: 156/200 (78%) | Risk: 45% | Efficiency: 62%
    Est. completion: 2-3 turns (or breakthrough!)

[2] Advanced Physics (Theoretical)
    Progress: 89/400 (22%) | Paradigm Depth: 3
    Est. completion: 18 turns
    Synergy: Will boost Sensor Tech by +30%

Available Technologies:
[3] Laser Weapons (350 complexity)
[4] Composite Armor (250 complexity)
[5] Sensor Technology (200 complexity) +30% if Advanced Physics complete
...

Commands: [s]tart new, [c]hange approach, [a]bandon, [i]nvest IP
```

### Research Decision
```
Start new research project:
Technology: Fusion Torch Drives (500 complexity)
Prerequisites: Ion Drives (78% complete), Nuclear Fusion (not started)

⚠ Warning: Ion Drives incomplete. Start anyway? (y/n)

Choose approach:
[1] Theoretical - Slow, unlocks paradigm choice:
    - "Magnetic Confinement Mastery" (+30% thrust)
    - "Inertial Confinement Path" (+20% efficiency)

[2] Experimental - Fast, 35% stability (moderate risk)
    - Breakthrough: +25% progress boost
    - Accident: Scientist injury possible

[3] Brute Force - Costs 50 minerals/turn, guaranteed 15 progress/turn
```

### Breakthrough Event
```
🔬 RESEARCH BREAKTHROUGH! 🔬

Scientist Elena Volkov achieved a breakthrough in Ion Drives research!
- Progress: 156 → 200 (COMPLETE!)
- Bonus: +34 Insight Points gained
- Serendipity: +15 progress in Fusion Torch Drives

Paradigm Unlocked: "Efficient Thrust Vector Control"
Effect: All drive systems +15% fuel efficiency

Research complete in 1 turn ahead of schedule!
```

### Paradigm Choice
```
=== PARADIGM CHOICE ===

Fusion Torch Drives research complete (Theoretical approach)

Choose your research paradigm:

[1] Magnetic Confinement Mastery
    + All fusion drives: +30% thrust
    + Unlocks: Advanced Fusion Reactor tech
    - Locks: Pulse Drive variants

[2] Inertial Confinement Path
    + All fusion drives: +20% fuel efficiency
    + Unlocks: Pulse Drive tech tree
    - Locks: Advanced Fusion Reactor
    - Synergy: +40% progress on Laser Weapons (similar physics)

This choice is PERMANENT. Choose wisely.
```

---

## Implementation Phases

### Phase 1 (v0.1 - Minimal Viable)
- Basic IP generation and spending
- 12 initial technologies
- Simple progress tracking
- Theoretical vs Experimental approaches
- Basic breakthrough/accident system

### Phase 2 (v0.2 - Depth)
- Paradigm system
- Synergy calculations
- Diminishing returns mechanics
- Scientist system with injuries

### Phase 3 (v0.3 - Complexity)
- Reverse engineering with samples
- Research accidents with consequences
- Multi-project management
- Research priorities and automation

### Phase 4 (v0.4 - Polish)
- AI for research strategy
- Historical research log
- Tech tree visualization
- Balance tuning based on playtesting

---

## Why This System Works

1. **Not Just Accumulation**: Progress varies based on approach, paradigms, and random events
2. **Meaningful Choices**: Paradigms lock paths permanently; approaches have real trade-offs
3. **Emergent Gameplay**: Synergies and samples create opportunistic decision points
4. **CLI-Friendly**: All mechanics translate to simple prompts and status displays
5. **Simple Data**: No complex graphs or relationships, just dicts and lists
6. **Scales Well**: Easy to add more techs, paradigms, and mechanics later

The core tension: **Do you play it safe and slow, or gamble for breakthroughs while risking setbacks?** And once you unlock paradigms, you're committing to a strategic direction that shapes your entire game.
