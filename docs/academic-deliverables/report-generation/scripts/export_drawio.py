import argparse
import subprocess
import sys
from pathlib import Path
from PIL import Image

DRAWIO_EXE = r"C:\Users\PC\AppData\Local\Programs\draw.io\draw.io.exe"


def export_one(drawio_path: Path, png_path: Path, svg_path: Path) -> dict:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    results = {}
    for fmt, out_path in [("png", png_path), ("svg", svg_path)]:
        args = [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            (
                f"$p = Start-Process -FilePath '{DRAWIO_EXE}' "
                f"-ArgumentList @('-x','-f','{fmt}','-e','-b','12','-s','2','-o','{out_path}','{drawio_path}') "
                f"-Wait -PassThru -NoNewWindow; exit $p.ExitCode"
            ),
        ]
        # Note: -s 2 only for png; for svg keep scale 1
        if fmt == "svg":
            args[-1] = (
                f"$p = Start-Process -FilePath '{DRAWIO_EXE}' "
                f"-ArgumentList @('-x','-f','svg','-e','-b','12','-o','{out_path}','{drawio_path}') "
                f"-Wait -PassThru -NoNewWindow; exit $p.ExitCode"
            )
        proc = subprocess.run(args, capture_output=True, text=True)
        if proc.returncode != 0 or not out_path.exists() or out_path.stat().st_size == 0:
            raise RuntimeError(f"Export failed for {drawio_path} -> {fmt}: rc={proc.returncode} {proc.stderr}")
        results[fmt] = out_path.stat().st_size
    with Image.open(png_path) as im:
        results["png_size"] = im.size
    svg_text = svg_path.read_text(encoding="utf-8", errors="replace")
    if "<svg" not in svg_text:
        raise RuntimeError(f"Invalid SVG output: {svg_path}")
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pairs", nargs="+", help="drawio|png|svg triplets separated by |")
    args = parser.parse_args()
    for triplet in args.pairs:
        d, p, s = triplet.split("|")
        res = export_one(Path(d), Path(p), Path(s))
        print(f"OK {Path(d).name}: png={res['png']}B {res['png_size']}, svg={res['svg']}B")


if __name__ == "__main__":
    main()
