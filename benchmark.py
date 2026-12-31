"""Compare fresh Linux CLI processes on high-cardinality synthetic CSVs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def measure(script, paths, disk):
    import resource
    command = [sys.executable, str(script), *map(str, paths), "--left-key", "code",
               "--rules", "zeros"]
    if disk:
        command.append("--disk")
    start = time.perf_counter()
    rows = json.loads(subprocess.check_output(command))
    elapsed = time.perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return rows, dict(seconds=round(elapsed, 3), peak_rss_kib=rss)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=100000)
    parser.add_argument("--mode", choices=("memory", "disk"), required=True)
    parser.add_argument("--script", type=Path, default=Path(__file__).with_name("keyfriction.py"))
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or args.size < 1:
        parser.error("Linux and a positive size required for this RSS benchmark")
    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / name for name in ("left.csv", "right.csv")]
        with paths[0].open("w") as left, paths[1].open("w") as right:
            left.write("code\n")
            right.write("code\n")
            for i in range(1, args.size+1):
                left.write(f"0{i}\n")
                right.write(f"{i}\n")
                if i % 10 == 0:
                    right.write(f"{i}\n")
        rows, metrics = measure(args.script, paths, args.mode == "disk")
    assert rows[0]["pairs"] == 0
    assert rows[1]["new_pairs"] == args.size + args.size // 10
    assert rows[1]["changed_groups"] == args.size
    assert rows[1]["ambiguous_new_pairs"] == 0
    if "new_fanout_left" in rows[1]:
        assert rows[1]["new_fanout_left"] == args.size // 10
    print(json.dumps(dict(mode=args.mode, left_rows=args.size,
                          right_rows=args.size + args.size // 10,
                          new_pairs=rows[1]["new_pairs"],
                          new_fanout_left=rows[1].get("new_fanout_left"), **metrics)))


if __name__ == "__main__":
    main()
