#!/usr/bin/env python3
"""Scripted validation of a Simple Isolette ROS 2 workspace.

Usage:
  bin/validate_isolette.py <workspace> [options]

<workspace> is a generated colcon workspace, for example
HAMR-SysMLv2-ROS2-Cpp-P-DP-Example/hamr/ros. The script:

  1. optionally regenerates the workspace with HAMR (--regen; needs
     SIREUM_HOME) and checks that the user code is unchanged;
  2. builds it with colcon;
  3. launches the system with `ros2 launch --noninteractive` in a process
     group of its own, on an isolated ROS_DOMAIN_ID with DDS discovery limited
     to this host, writing all output continuously to a log file;
  4. waits until `ros2 node list` shows exactly the generated nodes, and
     checks the expected and forbidden topics (--expect-topic,
     --forbid-topic);
  5. probes each data topic with `ros2 topic echo --once`, given the topic's
     message type, under a timeout;
  6. keeps capturing until every record stream reaches the end of the
     observation window (startup and completion timeouts bound the wait), and
     checks that every node is still running;
  7. shuts the system down within bounds (SIGINT to the launch, then SIGTERM
     and SIGKILL to its process group), also on failure or interruption, and
     fails if processes survive or the launch had exited on its own;
  8. runs bin/check_isolette.py on the log.

Node names, topic names and message types are read from the generated code,
so the script does not depend on a particular Sireum release's naming. The
ros2 CLI probes run with --no-daemon, so no ROS 2 daemon is started or used.

SIGINT or SIGTERM to the validator is recorded and acted on at safe points:
the system is shut down and the validator exits 2.

Exit status: 0 when everything passes; 1 when a behavioral check fails; 2 when
the run itself fails (setup, build, readiness, probe, capture, shutdown, an
unreadable or malformed log) or is interrupted.

Known limits: the isolation settings apply to DDS, not to Zenoh; a process
group holding only zombies that the system has not reaped yet is reported as
surviving; the log must stay a regular, line-oriented file during the run.
"""
import argparse
import hashlib
import math
import os
import random
import re
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check_isolette.py"
REC = re.compile(r"\[(\w+)\]: REC dispatch=(\d+) mono_ns=(\d+)")
STREAMS = ("temp_sensor_temp_sensor", "thermostat_thermostat",
           "operator_interface_operator_interface")
# Variables that select or widen DDS discovery; set after sourcing so setup hooks cannot override them
ISOLATION_UNSET = ("ROS_LOCALHOST_ONLY", "ROS_STATIC_PEERS")
SAMPLE_END = re.compile(r"\S.*\n---[ \t]*$", re.M | re.S)  # sample content, then a line of its own: ---

pending_signal = None  # set by the signal handler; acted on at safe points


class RunFailure(Exception):
    """A failure of the run itself (not of a behavioral check)."""


class Interrupted(Exception):
    """The validator received SIGINT or SIGTERM."""


def on_signal(signum, _frame):
    global pending_signal
    pending_signal = pending_signal or signal.Signals(signum).name


def check_interrupt():
    if pending_signal:
        raise Interrupted(pending_signal)


def say(msg, prefix="[validate] "):
    """Best-effort status output: a closed stdout must not stop the run, its cleanup, or the
    exit status. After the first failed write, output goes to /dev/null (so that the final
    flush at exit cannot fail either)."""
    try:
        print(f"{prefix}{msg}", flush=True)
    except (OSError, ValueError):
        try:
            sys.stdout = open(os.devnull, "w")
        except OSError:
            pass


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill_group(pgid, proc=None, grace_term_s=5.0, grace_kill_s=5.0):
    """SIGTERM then SIGKILL a process group; return True when it is gone.

    proc, the group's leader if it is our child, is reaped throughout: a killed
    but unreaped child stays a zombie member of the group."""
    def reap():
        if proc is not None:
            proc.poll()
    for sig, grace in ((signal.SIGTERM, grace_term_s), (signal.SIGKILL, grace_kill_s)):
        reap()
        if not group_alive(pgid):
            break
        try:
            os.killpg(pgid, sig)
        except ProcessLookupError:
            break
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline and group_alive(pgid):
            reap()
            time.sleep(0.1)
    reap()
    return not group_alive(pgid)


def run_bounded(cmd, env, timeout_s, cwd=None, capture=True):
    """Run a command in its own process group, bounded in time and interruptible.

    Returns (returncode or None on timeout, stdout, stderr). On return or
    raise, the command has been reaped and its process group is gone. Raises
    Interrupted (after cleaning up) if a signal arrived while it ran."""
    deadline = time.monotonic() + max(timeout_s, 0.1)
    pipe = subprocess.PIPE if capture else None
    p = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.DEVNULL,
                         stdout=pipe, stderr=pipe, start_new_session=True)
    pgid = p.pid
    rc, out, err, finished = None, b"", b"", False
    try:
        while not finished and not pending_signal and time.monotonic() < deadline:
            try:
                out, err = p.communicate(timeout=min(1.0, max(0.05, deadline - time.monotonic())))
                rc, finished = p.returncode, True
            except subprocess.TimeoutExpired:
                pass  # communicate keeps what it has read and continues on the next call
    finally:
        gone = kill_group(pgid, p)
        if not finished:
            try:
                out, err = p.communicate(timeout=5)  # all output so far, from the killed command
            except (subprocess.TimeoutExpired, ValueError):
                p.kill()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
    if not gone:
        raise RunFailure(f"could not stop {cmd[0]} (process group {pgid})")
    check_interrupt()
    return rc, (out or b"").decode(errors="replace"), (err or b"").decode(errors="replace")


def sourced_env(scripts, base_env, timeout_s=60):
    """The environment after sourcing the given setup scripts in bash.

    The paths are passed as arguments (no shell quoting), and the scripts'
    own output goes to stderr so that it cannot corrupt the env -0 listing."""
    prog = 'for s in "$@"; do source "$s" 1>&2 || exit 1; done; env -0'
    rc, out, err = run_bounded(["bash", "-c", prog, "bash"] + [str(s) for s in scripts],
                               base_env, timeout_s)
    if rc != 0:
        raise RunFailure(f"sourcing {', '.join(map(str, scripts))} failed (exit {rc}): {err.strip()[-500:]}")
    return dict(kv.split("=", 1) for kv in out.split("\0") if "=" in kv)


def isolate(env, domain):
    env = dict(env)
    for k in ISOLATION_UNSET:
        env.pop(k, None)
    env["ROS_DOMAIN_ID"] = str(domain)
    env["ROS_AUTOMATIC_DISCOVERY_RANGE"] = "LOCALHOST"
    return env


def generated_layout(ws):
    """Nodes, data topics (name -> ROS type) and launch file, from the generated code."""
    src = ws / "src"
    runners = sorted(src.glob("*/src/base_code/*_runner.cpp"))
    if not runners:
        raise RunFailure(f"no generated runners under {src}/*/src/base_code")
    nodes = sorted(r.name[:-len("_runner.cpp")] for r in runners)
    topics = {}
    pub = re.compile(r"create_publisher\s*<\s*(\w+)::msg::(\w+)\s*>\s*\(\s*\"([^\"]+)\"", re.S)
    for f in sorted(src.glob("*/src/base_code/*_base_src.cpp")):
        text = f.read_text()
        found = pub.findall(text)
        if len(re.findall(r"create_publisher\s*<", text)) != len(found):
            raise RunFailure(f"{f.name}: could not read every create_publisher call")
        for pkg, typ, topic in found:
            name, ros_type = "/" + topic, f"{pkg}/msg/{typ}"
            if topics.get(name, ros_type) != ros_type:
                raise RunFailure(f"topic {name} is published with two types: {topics[name]} and {ros_type}")
            topics[name] = ros_type
    if not topics:
        raise RunFailure("no publishers found in the generated base code")
    launches = sorted(src.glob("*_bringup/launch/*.launch.py"))
    if len(launches) != 1:
        raise RunFailure(f"expected one *.launch.py in a *_bringup package, found {len(launches)}")
    return nodes, topics, launches[0]


def user_code_digest(ws):
    h = hashlib.sha256()
    files = sorted(list(ws.glob("src/*/src/user_code/*")) +
                   list(ws.glob("src/*/include/*/user_headers/*")))
    for f in files:
        h.update(str(f.relative_to(ws)).encode())
        h.update(f.read_bytes())
    return h.hexdigest(), len(files)


def read_records(log_path, state, budget_s=2.0):
    """Read complete new log lines (bounded in time); record each stream's records."""
    deadline = time.monotonic() + budget_s
    with open(log_path, "rb") as f:
        f.seek(state["offset"])
        while time.monotonic() < deadline:
            line = f.readline(65536)
            if not line or not line.endswith(b"\n"):
                break  # no complete line yet (or an over-long one); retry on the next pass
            state["offset"] = f.tell()
            m = REC.search(line.decode(errors="replace"))
            if m and m.group(1) in STREAMS:
                state["records"].setdefault(m.group(1), []).append((int(m.group(2)), int(m.group(3))))


def list_names(kind, env, deadline):
    """`ros2 <kind> list` within the deadline: (names or None, error or None)."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return None, None
    # not `node list -a`: that also lists the CLI's own hidden node (/_ros2cli_<pid>)
    extra = [] if kind == "node" else ["--include-hidden-topics"]
    cmd = ["ros2", kind, "list", "--no-daemon", "--spin-time", "2"] + extra
    rc, out, err = run_bounded(cmd, env, min(15.0, remaining))
    if time.monotonic() > deadline:
        return None, None  # a result that arrives after the deadline does not count
    if rc != 0:
        return None, f"`{' '.join(cmd)}` {'timed out' if rc is None else f'exited {rc}'}: {err.strip()[-300:]}"
    return sorted({l.strip() for l in out.splitlines() if l.startswith("/")}), None


def poll_until(kind, env, deadline_s, done):
    """Retry `ros2 <kind> list` until done(names) or the deadline.

    Returns (done?, last successful listing, last CLI error, every name seen)."""
    deadline = time.monotonic() + deadline_s
    last, last_error, seen_any = None, None, set()
    while True:
        names, error = list_names(kind, env, deadline)
        if names is not None:
            last = names
            seen_any |= set(names)
            if done(names):
                return True, last, last_error, seen_any
        if error:
            last_error = error
        if time.monotonic() >= deadline:
            return False, last, last_error, seen_any
        check_interrupt()
        time.sleep(min(2.0, max(0.0, deadline - time.monotonic())))
        check_interrupt()


def shutdown(launch, pgid, int_grace_s=10, term_grace_s=5, kill_grace_s=5):
    """Bounded shutdown of the launch's process group; returns survivors' description or None."""
    phases = ((signal.SIGINT, int_grace_s, "SIGINT to the launch"),
              (signal.SIGTERM, term_grace_s, "SIGTERM to the process group"),
              (signal.SIGKILL, kill_grace_s, "SIGKILL to the process group"))
    for sig, grace, what in phases:
        launch.poll()
        if not group_alive(pgid):
            break
        try:
            if sig == signal.SIGINT:
                launch.send_signal(sig)
            else:
                os.killpg(pgid, sig)
        except ProcessLookupError:
            pass
        say(f"shutdown: {what}")
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline and group_alive(pgid):
            launch.poll()  # reap the launch itself once it exits
            time.sleep(0.2)
    try:
        launch.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    if group_alive(pgid):
        try:
            out = subprocess.run(["ps", "-o", "pid=,stat=,args=", "-g", str(pgid)],
                                 capture_output=True, text=True, timeout=10).stdout.strip()
        except (subprocess.TimeoutExpired, OSError):
            out = ""
        return out or f"process group {pgid}"
    return None


def positive_finite(text):
    v = float(text)
    if not math.isfinite(v) or v <= 0:
        raise argparse.ArgumentTypeError("must be a positive finite number")
    return v


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--domain-id", type=int, default=None,
                    help="ROS_DOMAIN_ID (1-101); default: random. Overlapping runs on one host need distinct values")
    ap.add_argument("--ros-distro", default=os.environ.get("ROS_DISTRO", "jazzy"))
    ap.add_argument("--regen", action="store_true",
                    help="regenerate with sysmlv2/bin/run-hamr.cmd first and check user code is unchanged")
    ap.add_argument("--no-build", action="store_true", help="skip colcon build")
    ap.add_argument("--expect-topic", action="append", default=[], help="topic that must exist")
    ap.add_argument("--forbid-topic", action="append", default=[], help="topic that must not exist")
    ap.add_argument("--window-s", type=positive_finite, default=300.0, help="observation window (default 300)")
    ap.add_argument("--period-s", type=positive_finite, default=1.0, help="dispatch period (default 1)")
    ap.add_argument("--readiness-s", type=positive_finite, default=60.0,
                    help="deadline for the node graph, and separately for the topics (default 60)")
    ap.add_argument("--startup-s", type=positive_finite, default=60.0, help="deadline for every stream's dispatch 1 (default 60)")
    ap.add_argument("--completion-s", type=positive_finite, default=120.0, help="grace after the window end (default 120)")
    ap.add_argument("--probe-s", type=positive_finite, default=10.0, help="timeout per topic probe (default 10)")
    ap.add_argument("--log", type=Path, default=None,
                    help="log file (default: <workspace>/log/validate-<time>-<pid>.log)")
    a = ap.parse_args()
    if a.domain_id is not None and not 1 <= a.domain_id <= 101:
        ap.error("--domain-id must be 1-101")
    return a


def norm(t):
    return t if t.startswith("/") else "/" + t


def validate(a, cleanup):
    """The run up to the checker. Raises RunFailure or Interrupted; registers cleanups as children start."""
    ws = a.workspace.resolve()
    if not (ws / "src").is_dir():
        raise RunFailure(f"{ws} is not a colcon workspace (no src/)")
    domain = a.domain_id if a.domain_id is not None else random.randint(1, 101)
    ros_setup = Path(f"/opt/ros/{a.ros_distro}/setup.bash")
    log_path = (a.log or ws / "log" / time.strftime(f"validate-%Y%m%d-%H%M%S-{os.getpid()}.log")).resolve()
    if log_path.exists() and not stat.S_ISREG(log_path.stat().st_mode):
        raise RunFailure(f"--log {log_path} exists and is not a regular file")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    base_env = isolate(os.environ, domain)
    say(f"workspace {ws}; ROS_DOMAIN_ID={domain} (DDS discovery on localhost only); log {log_path}")
    if not ros_setup.exists():
        raise RunFailure(f"{ros_setup} not found (set --ros-distro)")

    if a.regen:
        project = ws.parent.parent
        script = project / "sysmlv2" / "bin" / "run-hamr.cmd"
        if not script.exists():
            raise RunFailure(f"{script} not found")
        before = user_code_digest(ws)
        say(f"regenerating with {script.relative_to(project)}")
        # run-hamr.cmd is a combined sh/batch script without a shebang, so run it with bash
        rc, out, err = run_bounded(["bash", str(script)], base_env, 900, cwd=project)
        if rc != 0:
            raise RunFailure(f"code generation failed (exit {rc}):\n{(out + err)[-2000:]}")
        after = user_code_digest(ws)
        if after != before:
            raise RunFailure("regeneration changed the user code (user_code/ or user_headers/)")
        say(f"regeneration left {after[1]} user files unchanged")

    ros_env = isolate(sourced_env([ros_setup], base_env), domain)
    if not a.no_build:
        say("building with colcon")
        rc, out, err = run_bounded(["colcon", "build"], ros_env, 1800, cwd=ws)
        if rc != 0:
            raise RunFailure(f"colcon build failed (exit {rc}):\n{(out + err)[-3000:]}")
    env = isolate(sourced_env([ros_setup, ws / "install" / "setup.bash"], base_env), domain)

    nodes, topics, launch_file = generated_layout(ws)
    bringup = launch_file.parent.parent.name
    say(f"{len(nodes)} nodes, {len(topics)} data topics; launching {bringup} {launch_file.name}")

    log = open(log_path, "w")
    cleanup.append(log.close)
    if not stat.S_ISREG(os.fstat(log.fileno()).st_mode):
        raise RunFailure(f"--log {log_path} is not a regular file")
    check_interrupt()
    t_launch = time.monotonic_ns()
    launch = subprocess.Popen(
        ["ros2", "launch", "--noninteractive", bringup, launch_file.name],
        env=env, cwd=ws, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
        start_new_session=True)
    pgid = launch.pid  # start_new_session makes the launch the leader of a new group

    def stop_launch():
        status_before = launch.poll()  # before any signal: did the launch exit on its own?
        survivors = shutdown(launch, pgid)
        if survivors:
            raise RunFailure(f"shutdown: processes survived SIGKILL:\n{survivors}")
        if status_before is not None:
            raise RunFailure(f"shutdown: ros2 launch had already exited on its own (status {status_before})")
        say("shutdown: process group gone")
    cleanup.append(stop_launch)  # registered right after the launch starts; signals only set a flag
    check_interrupt()

    # ---- readiness: the node graph
    want = sorted("/" + n for n in nodes)
    ok, last, error, _ = poll_until("node", env, a.readiness_s, lambda names: names == want)
    if not ok:
        raise RunFailure(f"readiness: after {a.readiness_s:g} s the node graph is {last} "
                         f"(expected {want}){'; last error: ' + error if error else ''}")
    say(f"readiness: nodes {', '.join(last)}")

    # ---- topics: retry discovery before concluding; a forbidden topic seen on any attempt counts
    expect = {norm(t) for t in a.expect_topic} | set(topics)
    forbid = {norm(t) for t in a.forbid_topic}
    ok, last, error, seen_any = poll_until("topic", env, a.readiness_s, lambda names: expect <= set(names))
    if not ok:
        raise RunFailure(f"topics: missing {sorted(expect - set(last or []))} after {a.readiness_s:g} s"
                         f"{'; last error: ' + error if error else ''}")
    if forbid & seen_any:
        raise RunFailure(f"topics: present but forbidden: {sorted(forbid & seen_any)}")
    say(f"topics: {len(expect)} expected present{', ' + str(len(forbid)) + ' forbidden absent' if forbid else ''}")

    # ---- probes: one sample from each data topic
    for topic, typ in sorted(topics.items()):
        rc, out, err = run_bounded(["ros2", "topic", "echo", "--once", "--no-daemon", topic, typ],
                                   env, a.probe_s)
        if rc is None:
            raise RunFailure(f"probe: no sample on {topic} ({typ}) within {a.probe_s:g} s")
        if rc != 0 or not SAMPLE_END.search(out):
            raise RunFailure(f"probe: {topic} ({typ}) exited {rc} without a sample: {(out + err).strip()[:300]}")
        say(f"probe: {topic} -> {' '.join(out.split())[:80]}")

    # ---- capture until every stream reaches the window end
    state = {"offset": 0, "records": {}}
    startup_deadline = t_launch + int(a.startup_s * 1e9)
    window_end = completion_deadline = None
    while True:
        check_interrupt()
        read_records(log_path, state)
        recs = state["records"]
        for s, rs in recs.items():
            number, mono = rs[0]
            if number != 1:
                raise RunFailure(f"capture: {s}: first record is dispatch {number}, not 1")
            if not t_launch <= mono <= startup_deadline:
                raise RunFailure(f"capture: {s}: dispatch 1 at {(mono - t_launch) / 1e9:.1f} s after launch "
                                 f"(must be within 0..{a.startup_s:g} s)")
        now = time.monotonic_ns()
        missing = [s for s in STREAMS if s not in recs]
        if missing:
            if now > startup_deadline:
                raise RunFailure(f"capture: no dispatch records within {a.startup_s:g} s of launch from {', '.join(missing)}")
        else:
            if window_end is None:
                window_end = max(recs[s][0][1] for s in STREAMS) + int(a.window_s * 1e9)
                completion_deadline = window_end + int(a.completion_s * 1e9)
                say(f"capture: all streams started; observing {a.window_s:g} s")
            # only records within the completion deadline count
            behind = [s for s in STREAMS
                      if not any(window_end <= m <= completion_deadline for _, m in recs[s])]
            if not behind:
                break
            if now > completion_deadline:
                def where(s):
                    last_mono = recs[s][-1][1]
                    if last_mono < window_end:
                        return f"{s} (last record {(window_end - last_mono) / 1e9:.1f} s before the end)"
                    return f"{s} (first record after the end came {(last_mono - completion_deadline) / 1e9:.1f} s too late)"
                raise RunFailure(f"capture: streams did not reach the window end within {a.completion_s:g} s: " +
                                 ", ".join(where(s) for s in behind))
        if launch.poll() is not None:
            raise RunFailure(f"capture: ros2 launch exited early (status {launch.returncode})")
        time.sleep(1)
    # every node, including the heat source (which writes no records), must still be running;
    # whether the launch itself is still running is checked when shutdown starts
    ok, last, error, _ = poll_until("node", env, 15, lambda names: names == want)
    if not ok:
        raise RunFailure(f"capture: at the end, the node graph is {last} (expected {want})"
                         f"{'; last error: ' + error if error else ''}")
    say("capture: every stream reached the window end; all nodes still running")
    return log_path


def run_checker(a, log_path):
    """Run bin/check_isolette.py (bounded, interruptible); return the exit status for main."""
    say(f"checking {log_path}")
    try:
        rc, out, err = run_bounded([sys.executable, "-I", str(CHECKER), str(log_path),
                                    "--window-s", str(a.window_s), "--period-s", str(a.period_s)],
                                   os.environ, 300)
        # relay the checker's report through the best-effort printer
        for line in (out + err).rstrip("\n").splitlines():
            say(line, prefix="")
    except Interrupted as e:
        say(f"FAIL (interrupted): by {e} while checking")
        return 2
    except (RunFailure, OSError) as e:
        say(f"FAIL (checker): {e}")
        return 2
    if rc == 0:
        say("PASS")
        return 0
    if rc == 1:
        say("FAIL (behavioral checks)")
        return 1
    say(f"FAIL (checker): {'timed out' if rc is None else f'exited {rc}'}")
    return 2


def main():
    a = parse_args()
    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    cleanup, problems, log_path = [], [], None
    try:
        log_path = validate(a, cleanup)
    except RunFailure as e:
        problems.append(("run", str(e)))
    except Interrupted as e:
        problems.append(("interrupted", f"by {e}; cleaned up"))
    except Exception as e:  # anything unexpected is a failure of the run, not of the system
        problems.append(("run", f"unexpected {type(e).__name__}: {e}"))
    finally:
        # Cleanups run in reverse order of registration, each even if another fails.
        # Signals only set a flag, so they cannot cut a cleanup short.
        for c in reversed(cleanup):
            try:
                c()
            except Exception as e:
                problems.append(("cleanup", str(e)))
    if pending_signal and not any(k == "interrupted" for k, _ in problems):
        problems.append(("interrupted", f"by {pending_signal}; cleaned up"))
    if problems:
        for kind, msg in problems:
            say(f"FAIL ({kind}): {msg}")
        return 2
    return run_checker(a, log_path)


if __name__ == "__main__":
    sys.exit(main())
