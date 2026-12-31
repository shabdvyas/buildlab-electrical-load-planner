"""Home electrical load planner. Stdlib only."""
import math
from dataclasses import dataclass, field

@dataclass
class Appliance:
    name: str
    watts: float
    qty: int = 1
    hours_per_day: float = 4.0
    demand_factor: float = 0.8

    def connected(self):
        return self.watts * self.qty

    def demand(self):
        return self.connected() * self.demand_factor

    def monthly_kwh(self):
        return self.connected() * self.hours_per_day * 30 / 1000

@dataclass
class Home:
    voltage: float = 230.0
    power_factor: float = 0.9
    items: list = field(default_factory=list)

    def add(self, item):
        if item.watts <= 0 or item.qty <= 0:
            raise ValueError("watts and qty must be positive")
        if not 0 < item.demand_factor <= 1:
            raise ValueError("demand factor must be in (0, 1]")
        self.items.append(item)
        return self

    def connected_kw(self):
        return sum(i.connected() for i in self.items) / 1000

    def demand_kw(self):
        return sum(i.demand() for i in self.items) / 1000

    def current_a(self):
        return self.demand_kw() * 1000 / (self.voltage * self.power_factor)

    def breaker_a(self):
        needed = self.current_a() * 1.25  # continuous-load margin
        for size in (6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100):
            if size >= needed:
                return size
        return None

    def monthly_kwh(self):
        return sum(i.monthly_kwh() for i in self.items)

def wire_hint(current_a):
    """Indicative copper wire size for a current (short runs, in conduit)."""
    table = [(10, "1.0 sq mm"), (16, "1.5 sq mm"), (22, "2.5 sq mm"),
             (32, "4 sq mm"), (45, "6 sq mm"), (63, "10 sq mm")]
    for limit, size in table:
        if current_a <= limit:
            return size
    return "16 sq mm or larger - consult electrician"

def bill_estimate(kwh):
    """Simple slab estimate (INR): 0-100 @3, 101-300 @5, above @7, +fixed 120."""
    if kwh < 0:
        raise ValueError("kwh cannot be negative")
    first = min(kwh, 100) * 3
    second = min(max(kwh - 100, 0), 200) * 5
    rest = max(kwh - 300, 0) * 7
    return first + second + rest + 120

def main():
    print("=== BuildLab Electrical Load Planner ===")
    home = Home()
    for item in [Appliance("LED lights", 12, 10, 6, 0.9),
                 Appliance("Ceiling fans", 75, 4, 12, 0.9),
                 Appliance("AC 1.5 ton", 1500, 2, 8, 0.85),
                 Appliance("Refrigerator", 180, 1, 24, 0.6),
                 Appliance("Geyser", 2000, 1, 1.5, 0.5),
                 Appliance("Washing machine", 500, 1, 1, 0.4),
                 Appliance("TV + router", 160, 1, 6, 0.9),
                 Appliance("Water pump", 750, 1, 1, 0.5)]:
        home.add(item)
    print(f"{'Appliance':<20}{'Qty':>4}{'Watts':>8}{'kWh/mo':>9}")
    for i in home.items:
        print(f"{i.name:<20}{i.qty:>4}{i.connected():>8.0f}{i.monthly_kwh():>9.1f}")
    print(f"\nConnected load : {home.connected_kw():.2f} kW")
    print(f"Demand load    : {home.demand_kw():.2f} kW")
    print(f"Demand current : {home.current_a():.1f} A at {home.voltage:.0f} V")
    print(f"Main breaker   : {home.breaker_a()} A, wire hint {wire_hint(home.current_a())}")
    kwh = home.monthly_kwh()
    print(f"Monthly energy : {kwh:.0f} kWh, indicative bill Rs {bill_estimate(kwh):,.0f}")
    print(f"Suggested sanctioned load: {math.ceil(home.demand_kw())} kW")
    print("\nNote: indicative only; final wiring must follow local code.")

if __name__ == "__main__":
    main()
