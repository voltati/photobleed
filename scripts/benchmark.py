"""Compare two local CPU executables. Python 3.10+ and Pillow are required."""
import argparse
from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import tempfile
import time

from PIL import Image, ImageChops, __version__ as pillow_version

PROGRAMS = ("photobleed", "photocraft")
EDITS = {
    "invert": ("image.adjustments.invert", {}),
    "levels": ("image.adjustments.levels", {"inBlack": 10, "inWhite": 241, "gamma": 1}),
    "brightness": ("image.adjustments.brightnessContrast", {"brightness": 22, "contrast": 14}),
    "rotate90": ("image.imageRotation.90cw", {}),
    "half": ("image.imageSize", {"percent": 50, "resample": "bilinear"}),
    "duplicate": ("layer.duplicate", {"name": "Copy"}),
    "gaussian3": ("filter.blur.gaussianBlur", {"radius": 3}),
}
JOBS = {
    "cli.invert": ["invert"],
    "cli.brightness_rotate": ["brightness", "rotate90"],
    "cli.nine_adjustments": ["levels", "brightness", "invert"] * 3,
}
SEED = 761096
THREAD_VARS = ("RAYON_NUM_THREADS", "BLOOD_THREADS", "OMP_NUM_THREADS",
               "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "BLOOD_JOBS", "BLOOD_JOBSERVER_SLOTS")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def fingerprint(path):
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return {"bytes": path.stat().st_size, "sha256": digest.hexdigest()}


def cpu_name():
    with open("/proc/cpuinfo") as info:
        for line in info:
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.machine()


def temporary_storage(directory):
    # Btrfs subvolumes can report a different device number via stat.
    path = Path(directory).resolve()
    filesystem = "unknown"
    depth = 0
    with open("/proc/self/mountinfo") as mounts:
        for line in mounts:
            parts = line.split()
            mount = Path(parts[4].replace(r"\040", " "))
            if path.is_relative_to(mount) and len(mount.parts) > depth:
                depth = len(mount.parts)
                filesystem = parts[parts.index("-") + 1]
    return {"parent": str(path.parent), "filesystem": filesystem}


def generate(path, width, height):
    # Correlated color channels, both smooth regions and high frequency texture.
    rng = random.Random(SEED)

    def field(scale):
        size = (max(2, width // scale), max(2, height // scale))
        noise = Image.frombytes("L", size, rng.randbytes(size[0] * size[1]))
        return noise.resize((width, height), Image.Resampling.BICUBIC)

    base = Image.blend(field(125), field(14), 0.30)
    texture = Image.blend(base, field(2), 0.09)
    channels = [Image.blend(texture, field(scale), 0.31) for scale in (85, 110, 97)]
    Image.merge("RGB", channels).save(path, compress_level=3)


def pixels(path):
    with Image.open(path) as im:
        require(im.format == "PNG", f"Expected PNG at {path}")
        return im.convert("RGBA")


def compare(first, second, tolerance=0):
    a, b = pixels(first), pixels(second)
    require(a.size == b.size, f"Size mismatch for {first}: {a.size} vs {b.size}")
    delta = ImageChops.difference(a, b)
    maximum = max(hi for _, hi in delta.getextrema())
    mean = sum((i % 256) * count for i, count in enumerate(delta.histogram())) / (4 * a.width * a.height)
    return {"size": a.size, "max_abs_channel": maximum, "mean_abs_channel": mean,
            "tolerance": tolerance, "ok": maximum <= tolerance}


def timed(fn, *args, **kwargs):
    start = time.perf_counter_ns()
    result = fn(*args, **kwargs)
    return (time.perf_counter_ns() - start) / 1e6, result


@contextmanager
def server(exe, root, env):
    command = [exe, "serve", "--no-gpu", "--automation-read-root", root, "--automation-write-root", root]
    proc = subprocess.Popen(command, cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def exchange(data):
        proc.stdin.write(data)
        proc.stdin.flush()
        return proc.stdout.readline()

    def request(method, **params):
        data = json.dumps({"id": 1, "method": method, "params": params}).encode() + b"\n"
        ms, reply = timed(exchange, data)
        require(reply, f"{exe} exited during {method}")
        parsed = json.loads(reply)
        require(parsed.get("ok") and parsed.get("id") == 1, (method, parsed))
        return ms, parsed["result"]

    try:
        yield request
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise
        finally:
            proc.stdout.close()
    require(proc.returncode == 0, f"{exe} exited with status {proc.returncode}")


def run_round(name, exe, root, env, request, size, validate):
    times, sizes = {}, {}

    def execute(command, params):
        return request("engine.execute", command=command, params=params, wait=True)[0]

    def destination(label):
        out = root / (label + ".png")
        out.unlink(missing_ok=True)
        return out

    def save(label):
        out = destination(label)
        elapsed = request("doc.save", path=out.name)[0]
        sizes[label] = out.stat().st_size
        return elapsed

    # Each operation except Undo starts on the same pixels. Read back the
    # results in a separate validation pass, never in the measured rounds.
    times["serve.open"], opened = request("doc.open", path="input.png")
    require((opened["width"], opened["height"]) == size, opened)
    if validate:
        save("serve.open")
    for label, args in EDITS.items():
        key = "serve." + label
        times[key] = execute(*args)
        if validate:
            save(key)
            if label == "duplicate":
                layers = request("doc.inspect")[1]["layers"]
                require((len(layers) if isinstance(layers, list) else layers) == 2, layers)
        undo = execute("edit.undo", {})
        if label == "invert":
            times["serve.undo"] = undo
            if validate:
                save("serve.undo")
            times["serve.redo"] = execute("edit.redo", {})
            if validate:
                save("serve.redo")
            execute("edit.undo", {})
    times["serve.export"] = save("serve.export")
    request("doc.close")

    def launch(args):
        elapsed, reply = timed(subprocess.run, [exe, *args], env=env, cwd=root, capture_output=True, timeout=90)
        require(reply.returncode == 0, (args, reply.stderr[-1000:]))
        require(reply.stdout or reply.stderr, f"No response for {args}")
        return elapsed, reply.stdout

    times["cli.help"], _ = launch(["--help"])
    for key, steps in JOBS.items():
        out = destination(key)
        command = ["run", "input.png"]
        if name == "photocraft":
            command.append("--no-gpu")
        for step in steps:
            op, params = EDITS[step]
            command += ["--cmd", op, "--params", json.dumps(params)]
        times[key], response = launch([*command, "--out", out])
        executed = [json.loads(line)["command"] for line in response.splitlines()]
        require(executed == [EDITS[step][0] for step in steps], executed)
        sizes[key] = out.stat().st_size
    return {"milliseconds": times, "png_bytes": sizes}


def validate_outputs(roots, sizes):
    checks = {}
    a, b = (roots[name] for name in PROGRAMS)
    for key in sizes:
        filename = key + ".png"
        checks[key] = compare(a / filename, b / filename, 1 if key == "serve.gaussian3" else 0)
        if key in ("serve.open", "serve.undo", "serve.export", "serve.duplicate"):
            for name, root in roots.items():
                checks[name + "." + key] = compare(root / filename, root / "input.png")
        elif key == "serve.redo":
            for name, root in roots.items():
                checks[name + "." + key] = compare(root / filename, root / "serve.invert.png")
    return checks


def summarize(rounds):
    summary = {}
    for key in rounds[0][PROGRAMS[0]]["milliseconds"]:
        samples = {p: [r[p]["milliseconds"][key] for r in rounds] for p in PROGRAMS}
        a, b = (statistics.median(samples[p]) for p in PROGRAMS)
        summary[key] = {"photobleed_ms": a, "photocraft_ms": b, "photocraft_over_photobleed": b / a,
                        "range_ms": {p: [min(xs), max(xs)] for p, xs in samples.items()},
                        "png_bytes": {p: rounds[-1][p]["png_bytes"][key] for p in PROGRAMS
                                      if key in rounds[-1][p]["png_bytes"]}}
    return summary


def history(clients, roots, source, rounds, warmups):
    """Measure consecutive RPC round trips and the first write to a copy."""
    from PIL import ImageOps

    expected = ImageOps.invert(pixels(source).convert("RGB")).convert("RGBA").tobytes()

    def verify(name, request):
        out = roots[name] / "result.png"
        out.unlink(missing_ok=True)
        request("doc.save", path=out.name)
        require(pixels(out).tobytes() == expected, f"{name} produced incorrect pixels")

    def execute(request, command, **params):
        return request("engine.execute", command=command, params=params, wait=True)[0]

    results = {name: {"duplicate_edit_ms": []} for name in PROGRAMS}
    for i in range(-warmups, rounds):
        for name in PROGRAMS[::-1] if i % 2 else PROGRAMS:
            request = clients[name]
            request("doc.open", path=source.name)
            duplicate = execute(request, "layer.duplicate", name="Copy")
            edit = execute(request, "image.adjustments.invert")
            if i >= 0:
                results[name]["duplicate_edit_ms"].append({
                    "duplicate": duplicate, "invert": edit, "total": duplicate + edit,
                })
            layers = request("doc.inspect")[1]["layers"]
            require((len(layers) if isinstance(layers, list) else layers) == 2, layers)
            verify(name, request)
            request("doc.close")

    # Alternate blocks to keep each issuer and server active for 100 cycles.
    samples = {name: {"undo": [], "redo": [], "inspect": []} for name in PROGRAMS}
    for request in clients.values():
        request("doc.open", path=source.name)
        execute(request, "image.adjustments.invert")
    for block in range(-warmups, 20):
        for name in PROGRAMS[::-1] if block % 2 else PROGRAMS:
            request = clients[name]
            for _ in range(100):
                undo = execute(request, "edit.undo")
                redo = execute(request, "edit.redo")
                inspect = request("doc.inspect")[0]
                if block >= 0:
                    samples[name]["undo"].append(1000 * undo)
                    samples[name]["redo"].append(1000 * redo)
                    samples[name]["inspect"].append(1000 * inspect)
    for name, request in clients.items():
        verify(name, request)
        request("doc.close")
        results[name]["warm_us"] = {}
        for op, times in samples[name].items():
            quantiles = statistics.quantiles(times, n=10, method="inclusive")
            results[name]["warm_us"][op] = {
                "count": len(times), "min": min(times), "p10": quantiles[0],
                "median": statistics.median(times), "p90": quantiles[8], "max": max(times),
            }
        print(name, "warm microseconds", results[name]["warm_us"])
        print(name, "duplicate and invert ms",
              statistics.median(r["total"] for r in results[name]["duplicate_edit_ms"]))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photocraft", type=Path, required=True, help="Local PhotoCraft CLI 0.24.6")
    parser.add_argument("--photobleed", type=Path, default=Path("build/photobleed"))
    parser.add_argument("--report", type=Path, default=Path("build/benchmark.json"))
    parser.add_argument("--input", type=Path, help="Use this PNG instead of generating one")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--history", action="store_true", help="Measure warm history and edits to duplicates on the generated image")
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("--warmups", type=int, default=1)
    affinity = parser.add_mutually_exclusive_group()
    affinity.add_argument("--cpu", type=int, help="Single logical CPU, default first available")
    affinity.add_argument("--stock", action="store_true", help="Inherit CPU affinity and use runtime thread defaults")
    args = parser.parse_args()
    require(not (args.history and args.input), "--history requires the generated opaque image")
    require(args.rounds >= 1 and args.warmups >= 1, "Use at least one warmup and one sample")
    binaries = {p: getattr(args, p).expanduser().resolve(strict=True) for p in PROGRAMS}
    require(args.report.resolve() not in [*binaries.values(), args.input and args.input.resolve()],
            "Write the report to a separate file")
    args.report.parent.mkdir(exist_ok=True, parents=True)
    env = {k: v for k, v in os.environ.items()
           if k not in ("DISPLAY", "WAYLAND_DISPLAY", *THREAD_VARS) and not k.startswith("PHOTOCRAFT_")}
    if not args.stock:
        cpu = args.cpu if args.cpu is not None else min(os.sched_getaffinity(0))
        require(cpu in os.sched_getaffinity(0), f"CPU {cpu} unavailable")
        os.sched_setaffinity(0, {cpu})
        env.update(dict.fromkeys(THREAD_VARS, "1"))
    with tempfile.TemporaryDirectory(prefix="photobleed-bench-") as work, ExitStack() as stack:
        source = Path(work) / "input.png"
        if args.input:
            shutil.copyfile(args.input, source)
        else:
            generate(source, args.width, args.height)
        size = pixels(source).size
        rounds = []
        report = {
            "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "host": platform.platform(), "cpu_model": cpu_name(),
            "temporary_storage": temporary_storage(work),
            "load": os.getloadavg(), "pillow": pillow_version, "python": platform.python_version(),
            "cpus": sorted(os.sched_getaffinity(0)), "stock": args.stock,
            "threads": {k: env.get(k) for k in THREAD_VARS},
            "binaries": {name: fingerprint(exe) for name, exe in binaries.items()},
            "input": {**fingerprint(source), "size": size, "seed": None if args.input else SEED},
            "edits": EDITS, "jobs": JOBS, "warmups": args.warmups,
            "round_count": args.rounds, "rounds": rounds,
        }
        roots, clients, envs = {}, {}, {}
        for name, exe in binaries.items():
            root = roots[name] = Path(work) / name
            root.mkdir()
            shutil.copyfile(source, root / source.name)
            envs[name] = dict(env, HOME=str(root), XDG_CONFIG_HOME=str(root / ".config"),
                              XDG_CACHE_HOME=str(root / ".cache"), XDG_DATA_HOME=str(root / ".local"))
            clients[name] = stack.enter_context(server(exe, root, envs[name]))

        print("Input", report["input"], "CPUs", report["cpus"], flush=True)
        if args.history:
            report["history"] = history(clients, roots, source, args.rounds, args.warmups)
            for name, exe in binaries.items():
                require(fingerprint(exe) == report["binaries"][name], f"{name} changed during the measurement")
            for key in ("rounds", "jobs", "edits"):
                del report[key]
            args.report.write_text(json.dumps(report, indent=2) + "\n")
            return
        for i in range(-args.warmups - 1, args.rounds):
            validate = i < -args.warmups
            order = PROGRAMS[::-1] if i % 2 else PROGRAMS
            row = {"order": order}
            for name in order:
                row[name] = run_round(name, binaries[name], roots[name], envs[name], clients[name], size, validate)
            if validate:
                report["validation"] = validate_outputs(roots, row["photobleed"]["png_bytes"])
                report["validation_bytes"] = {p: row[p]["png_bytes"] for p in PROGRAMS}
            elif i >= 0:
                rounds.append(row)
                report["medians"] = summarize(rounds)
            print("Validation" if validate else f"Round {i + 1}" if i >= 0 else "Warmup", *order, flush=True)
            args.report.write_text(json.dumps(report, indent=2) + "\n")
        report["last_outputs"] = validate_outputs(roots, rounds[-1]["photobleed"]["png_bytes"])
        args.report.write_text(json.dumps(report, indent=2) + "\n")
        print("Median [min, max] in ms    Photobleed                  PhotoCraft                 PC / PB   PNG bytes PB / PC")
        for key, row in report["medians"].items():
            cells = []
            for p in PROGRAMS:
                lo, hi = row["range_ms"][p]
                cells.append(f"{row[p + '_ms']:.3f} [{lo:.3f}, {hi:.3f}]")
            sizes = " / ".join(str(n) for n in row["png_bytes"].values())
            print(f"{key:26} {cells[0]:27} {cells[1]:27} {row['photocraft_over_photobleed']:8.3f}   {sizes}")
        bad = [(k, v) for check in ("validation", "last_outputs") for k, v in report[check].items() if not v["ok"]]
        require(not bad, f"Pixels outside tolerance. Results invalid for {bad}")
        for name, exe in binaries.items():
            require(fingerprint(exe) == report["binaries"][name], f"{name} changed during the measurement")


if __name__ == "__main__":
    main()
