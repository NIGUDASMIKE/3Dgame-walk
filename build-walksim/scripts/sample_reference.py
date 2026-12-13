"""Extract time-stamped video frames for local inspection. Requires PyAV and Pillow."""
from pathlib import Path
import argparse
import csv
import av

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("folder", type=Path, help="A new, empty output path")
    p.add_argument("--count", type=int, default=9)
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float, help="End of sample interval in seconds")
    args = p.parse_args()
    if not 1 <= args.count <= 48 or args.start < 0:
        p.error("Expected 1..48 frames and a nonnegative start")
    with av.open(str(args.video.resolve(strict=True))) as src:
        if not src.streams.video:
            p.error("No video stream")
        stream = src.streams.video[0]
        origin = float((stream.start_time or 0) * stream.time_base)
        length = float(stream.duration * stream.time_base) if stream.duration else (src.duration or 0)/av.time_base
        end = args.end if args.end is not None else length
        if end <= args.start or (length and end > length + .05):
            p.error("Check the time range or supply --end for files with unknown duration")
        # Use presentation timestamps, not a fixed fps assumption.
        step = (end - args.start) / args.count
        targets = [args.start + (i+.5) * step for i in range(args.count)]
        args.folder.mkdir(parents=True, exist_ok=False)
        if args.start > 2:
            src.seek(int((args.start + origin)/stream.time_base), stream=stream, backward=True)
        i = 0
        with (args.folder / "frames.csv").open("x", encoding="utf8", newline="") as f:
            log = csv.writer(f)
            log.writerow(["file", "seconds", "width", "height"])
            for frame in src.decode(stream):
                if frame.pts is None:
                    continue
                t = float(frame.pts * frame.time_base) - origin
                if t < targets[i] - .000001:
                    continue
                if t >= end:
                    break
                name = f"shot-{i+1:02}-{t:.3f}s.jpg"
                frame.to_image().save(args.folder / name, quality=94)
                log.writerow([name, f"{t:.4f}", frame.width, frame.height])
                i += 1
                if i >= len(targets):
                    break
    if i == 0:
        p.error("No decodable frame in the requested interval")
    print(f"Saved {i}/{args.count} frames to {args.folder}")

if __name__ == "__main__":
    main()
