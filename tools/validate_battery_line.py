"""Rebuild the shared parallel-line cache after 4/6/8-bolt lines pass.

For each bolt count: CHECK (static sweeps + parallel pair certificate), then
run four products continuously with live collision checks at SPEED 100%.
Asserts no alarm, four finished packs, every bolt installed per pack, and that
robots really overlapped in time (R1 tightening while R3 or R2 moves).
Writes config/battery_line_routes.json atomically after each count passes.
"""
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from robotics.cell.battery_line import BatteryLine, ROUTE_FILE, _CACHE
from robotics.core.model import RobotModel

PRODUCTS = 4
DT = .05


def run(count):
    started = time.monotonic()
    station = BatteryLine(RobotModel())
    station.command({'command': 'station_config', 'bolt_count': count})
    print(f'CHECK {count} bolts...', flush=True)
    station.command({'command': 'swap_prepare'})
    checked = time.monotonic()-started
    station.command({'command': 'pendant_ready'})
    station.command({'command': 'speed', 'value': 100})
    station.command({'command': 'swap_start'})
    overlap = {'R1+R3': 0., 'R1+R2': 0., 'R2+R3': 0.}
    simulated = 0.
    while station.cycles < PRODUCTS and simulated < 600:
        before = {r: e.q.copy() for r, e in station.line_robots().items()}
        station.tick(DT)
        simulated += DT
        if station.swap_status != 'running':
            break
        moving = {r for r, e in station.line_robots().items() if max(abs(a-b) for a, b in zip(before[r], e.q)) > 1e-9}
        for pair in overlap:
            a, b = pair.split('+')
            if a in moving and b in moving:
                overlap[pair] += DT
    assert station.swap_status == 'running', station.collision or station.warning
    assert station.cycles == PRODUCTS and station.accepted == PRODUCTS, (station.cycles, station.accepted)
    assert overlap['R1+R3'] > 0 and overlap['R1+R2'] + overlap['R2+R3'] > 0, overlap
    takt = station.takt()
    station.command({'command': 'stop'})
    print(f"PASS {count} bolts: CHECK {checked:.1f}s, {station.certificate['pairs']} concurrent segment pairs; "
          f"{PRODUCTS} packs in {station.swap_elapsed:.1f}s simulated; takt {takt['average']} s "
          f"(nominal {takt['nominal']} s, {takt['per_hour']} packs/h); overlap "
          + ', '.join(f'{k} {v:.1f}s' for k, v in overlap.items()), flush=True)
    return takt


def main():
    results = {}
    for count in (4, 6, 8):
        results[count] = run(count)
        temporary = ROUTE_FILE.with_suffix('.tmp')
        temporary.write_text(json.dumps(_CACHE, separators=(',', ':')), encoding='utf-8')
        temporary.replace(ROUTE_FILE)
    print(f'Saved {len(_CACHE)} validated schedules: {ROUTE_FILE}', flush=True)
    return results


if __name__ == '__main__':
    main()
