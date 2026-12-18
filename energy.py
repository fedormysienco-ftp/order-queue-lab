"""One service node, two power levels. The inputs are design assumptions."""
from math import isfinite


def estimate(requests, seconds=0.3, idle_w=45, busy_w=125):
    if type(requests) is not int or requests < 0:
        raise ValueError("Invalid request count")
    if any(type(x) not in (int, float) or not isfinite(x)
           for x in (seconds, idle_w, busy_w)):
        raise ValueError("Expected finite numbers")
    if seconds <= 0 or idle_w < 0 or busy_w < idle_w:
        raise ValueError("Invalid power or duration")
    hours = requests * seconds / 3600
    if hours > 24:
        raise ValueError("Single node capacity exceeded")
    return hours, (hours * busy_w + (24 - hours) * idle_w) / 1000


if __name__ == "__main__":
    print("requests  active_h  kWh/day")
    for n in (0, 12000, 24000, 48000, 288000):
        t, e = estimate(n)
        print(f"{n:>8}  {t:>8.2f}  {e:>7.3f}")
