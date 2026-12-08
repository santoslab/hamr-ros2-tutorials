#!/usr/bin/env python3
"""Behavioral checker for the Simple Isolette ROS 2 examples.

Usage: bin/check_isolette.py <launch-log> [--window-s 300] [--period-s 1]

<launch-log> is the output of `ros2 launch` (or of the nodes), captured from
before the launch. The checker reads the one-line `REC` records the sensor,
thermostat and operator interface log on each dispatch (plus the thermostat's
single `init` record) and applies these checks:

  0. Complete logs: each of the three streams is non-empty; its dispatch
     numbers start at 1 and increase by exactly 1; consecutive records are at
     most 2 periods apart (monotonic `mono_ns` time); the thermostat has exactly
     one `init` record, before its dispatch 1; and every stream reaches the end
     of the observation window, which starts at the latest dispatch 1 of the
     three streams and lasts --window-s seconds.
  1. Controller: the `init` command is Off (REQ_THERM_1); each step's `last`
     equals the previous command; the checker recomputes the GUMBO assumptions
     from the logged inputs and the `assm` flag must agree; steps whose
     assumptions hold satisfy REQ_THERM_2-4; steps whose assumptions do not hold
     keep `last`, and are allowed only before the first step whose assumptions
     hold.
  2. Safety: every published temperature is within 95..104 (ASSM_CT_Range).
  3. Coverage: at least 3 heater transitions in each direction, counted on the
     thermostat's published commands starting from the `init` Off.
  4. Operator interface: the set points, by dispatch number, equal the Rust
     simulation's sequence with its upper-trajectory bug fixed, and
     lower <= upper on every step (ASSM_LDT_LE_UDT).

Exits 0 when every check passes; prints each failure and exits 1 when a check
fails; exits 2 when the log cannot be read or a record is malformed (so callers
can tell a broken run from a behavioral failure).
"""
import os
import re
import sys
import traceback


class Malformed(ValueError):
    """A record in the log that does not have the expected structure."""


def _internal_error(exc_type, exc, tb):
    if issubclass(exc_type, (Malformed, OSError)):
        print(f"ERROR: {exc}")
    else:
        traceback.print_exception(exc_type, exc, tb)
    print("ERROR: the log could not be checked (unreadable file or malformed record)")
    sys.stdout.flush()
    os._exit(2)


sys.excepthook = _internal_error

LO, HI = 95, 104  # ASSM_CT_Range: Temp_Lower_Bound() .. Temp_Upper_Bound()
REC = re.compile(r"\[(\w+)\]: REC (.*)$")

args = sys.argv[1:]
log = args[0]
window_s = float(args[args.index("--window-s") + 1]) if "--window-s" in args else 300.0
period_s = float(args[args.index("--period-s") + 1]) if "--period-s" in args else 1.0

# Fields each record must carry; a record that lacks one is a malformed log (exit 2), not a failure
REQUIRED = {
    ("temp_sensor_temp_sensor", "dispatch"): ("dispatch", "mono_ns", "x", "pub", "heat"),
    ("thermostat_thermostat", "dispatch"): ("dispatch", "mono_ns", "ct", "lower", "upper", "last", "cmd", "assm"),
    ("thermostat_thermostat", "init"): ("mono_ns", "cmd"),
    ("operator_interface_operator_interface", "dispatch"): ("dispatch", "mono_ns", "lower", "upper"),
}
INTS = {k: tuple(f for f in v if f in ("dispatch", "mono_ns", "pub", "ct", "lower", "upper"))
        for k, v in REQUIRED.items()}


def malformed(lineno, why):
    raise Malformed(f"line {lineno}: malformed record: {why}")


streams = {"temp_sensor_temp_sensor": [], "thermostat_thermostat": [],
           "operator_interface_operator_interface": []}
inits = []
for lineno, line in enumerate(open(log, errors="replace"), 1):
    m = REC.search(line.rstrip("\n"))
    if not m or m.group(1) not in streams:
        continue
    node, body = m.group(1), m.group(2)
    words = body.split()
    rec = {"line": lineno, "kind": words[0] if words else ""}
    rec.update(dict(w.split("=", 1) for w in words[1:] if "=" in w))
    kind = "init" if rec["kind"] == "init" else "dispatch" if rec["kind"].startswith("dispatch=") else None
    if kind == "dispatch":
        rec["dispatch"] = rec["kind"].split("=", 1)[1]
    if kind is None or (kind == "init" and node != "thermostat_thermostat"):
        malformed(lineno, f"unknown record kind {rec['kind']!r} from {node}")
    for k in REQUIRED[(node, kind)]:
        if k not in rec:
            malformed(lineno, f"{node} {kind} record lacks {k}=")
    for k in INTS[(node, kind)]:
        if not re.fullmatch(r"-?\d+", rec[k]):
            malformed(lineno, f"{k}={rec[k]} is not an integer")
    for k in ("cmd", "last", "heat"):
        if k in rec and rec[k] not in ("On", "Off"):
            malformed(lineno, f"{k}={rec[k]} is not On or Off")
    if "assm" in rec and rec["assm"] not in ("ok", "not_met"):
        malformed(lineno, f"assm={rec['assm']} is not ok or not_met")
    if kind == "init":
        inits.append((node, rec))
    else:
        streams[node].append(rec)

fails = []
def fail(check, msg):
    fails.append(f"check {check}: {msg}")

def ival(r, k):
    return int(r[k])

# ---- check 0: complete logs
first_mono = {}
for node, recs in streams.items():
    if not recs:
        fail(0, f"{node}: no dispatch records")
        continue
    for i, r in enumerate(recs):
        if ival(r, "dispatch") != i + 1:
            fail(0, f"{node}: line {r['line']}: dispatch {r['dispatch']}, expected {i + 1}")
            break
    for a, b in zip(recs, recs[1:]):
        gap = (ival(b, "mono_ns") - ival(a, "mono_ns")) / 1e9
        if gap > 2 * period_s:
            fail(0, f"{node}: lines {a['line']}-{b['line']}: gap {gap:.3f} s > {2 * period_s} s")
    first_mono[node] = ival(recs[0], "mono_ns")
thermo_inits = [r for n, r in inits if n == "thermostat_thermostat"]
if len(thermo_inits) != 1:
    fail(0, f"thermostat: {len(thermo_inits)} init records, expected exactly 1")
elif streams["thermostat_thermostat"] and thermo_inits[0]["line"] > streams["thermostat_thermostat"][0]["line"]:
    fail(0, "thermostat: init record is not before dispatch 1")
if len(first_mono) == 3:
    start = max(first_mono.values())
    end = start + int(window_s * 1e9)
    for node, recs in streams.items():
        last = ival(recs[-1], "mono_ns")
        if last < end:
            fail(0, f"{node}: last record {(last - start) / 1e9:.1f} s into the window, before its end ({window_s:.0f} s)")

# ---- check 1: controller
th = streams["thermostat_thermostat"]
if thermo_inits:
    init = thermo_inits[0]
    if init.get("cmd") != "Off":
        fail(1, f"line {init['line']}: init command {init.get('cmd')}, expected Off (REQ_THERM_1)")
    prev = init.get("cmd")
    seen_valid = False
    for r in th:
        ct, lo, up = ival(r, "ct"), ival(r, "lower"), ival(r, "upper")
        holds = LO <= ct <= HI and LO <= lo <= HI and LO <= up <= HI and lo <= up
        if r["last"] != prev:
            fail(1, f"line {r['line']}: last={r['last']}, but the previous command was {prev}")
        if (r["assm"] == "ok") != holds:
            fail(1, f"line {r['line']}: flag assm={r['assm']} disagrees with the logged inputs")
        if holds:
            seen_valid = True
            want = "Off" if ct > up else "On" if ct < lo else r["last"]
            if r["cmd"] != want:
                fail(1, f"line {r['line']}: ct={ct} lower={lo} upper={up} last={r['last']}: cmd={r['cmd']}, expected {want}")
        else:
            if r["cmd"] != r["last"]:
                fail(1, f"line {r['line']}: assumptions not met, but cmd={r['cmd']} != last={r['last']}")
            if seen_valid:
                fail(1, f"line {r['line']}: assumptions not met after startup")
        prev = r["cmd"]

# ---- check 2: safety
for r in streams["temp_sensor_temp_sensor"]:
    p = ival(r, "pub")
    if not LO <= p <= HI:
        fail(2, f"line {r['line']}: published temperature {p} outside {LO}..{HI}")

# ---- check 3: coverage
on = off = 0
prev = thermo_inits[0].get("cmd") if thermo_inits else "Off"
for r in th:
    if r["cmd"] != prev:
        if r["cmd"] == "On":
            on += 1
        else:
            off += 1
    prev = r["cmd"]
if on < 3 or off < 3:
    fail(3, f"{on} Off->On and {off} On->Off transitions, need at least 3 each")

# ---- check 4: operator interface (Rust simulation with the upper-trajectory fix)
lower, upper, lt, ut, until = 98, 101, -1, 1, 5
for r in streams["operator_interface_operator_interface"]:
    if until > 0:
        until -= 1
    else:
        lower += lt
        lt = -1 if lower >= 99 else (1 if lower <= 97 else lt)
        upper += ut
        ut = -1 if upper >= 102 else (1 if upper <= 99 else ut)
        until = 5
    lo, up = ival(r, "lower"), ival(r, "upper")
    if (lo, up) != (lower, upper):
        fail(4, f"line {r['line']}: dispatch {r['dispatch']}: set points {lo}/{up}, expected {lower}/{upper}")
    if lo > up:
        fail(4, f"line {r['line']}: lower {lo} > upper {up} (ASSM_LDT_LE_UDT)")

# ---- summary
temps = [ival(r, "pub") for r in streams["temp_sensor_temp_sensor"]]
xs = [float(r["x"]) for r in streams["temp_sensor_temp_sensor"]]
guarded = sum(1 for r in th if r["assm"] != "ok")
print(f"records: sensor {len(streams['temp_sensor_temp_sensor'])}, thermostat {len(th)} (+{len(thermo_inits)} init), "
      f"operator interface {len(streams['operator_interface_operator_interface'])}")
if temps:
    print(f"published temperature: min {min(temps)}, max {max(temps)}; internal: min {min(xs):.2f}, max {max(xs):.2f}")
print(f"heater transitions: {on} Off->On, {off} On->Off; startup steps with assumptions not met: {guarded}")
for f in fails[:40]:
    print("FAIL", f)
if len(fails) > 40:
    print(f"... and {len(fails) - 40} more failures")
print("PASS" if not fails else f"FAILED ({len(fails)} failures)")
sys.exit(0 if not fails else 1)
