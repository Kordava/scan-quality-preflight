"""Measure sharpness and overexposure in small P2 PGM document scans."""
import argparse
import json
from pathlib import Path


def load(path):
    """Load a bounded, textual eight-bit PGM scan."""
    with path.open("rb") as stream:
        raw = stream.read(8_000_001)
    if len(raw) > 8_000_000:
        raise ValueError("scan exceeds the demo input size")
    tokens = " ".join(line.partition("#")[0] for line in raw.decode("ascii").splitlines()).split()
    if len(tokens) < 4 or tokens[0] != "P2" or tokens[3] != "255":
        raise ValueError("expected an 8-bit P2 PGM")
    width, height = map(int, tokens[1:3])
    if not 3 <= width <= 1000 or not 3 <= height <= 1000 or len(tokens) != 4 + width * height:
        raise ValueError("invalid raster dimensions")
    pixels = list(map(int, tokens[4:]))
    if min(pixels) < 0 or max(pixels) > 255:
        raise ValueError("invalid sample range")
    return width, height, pixels


def quality(width, height, pixels):
    """Measure exposure and sharpness and apply explicit preflight thresholds."""
    total, squares = 0, 0
    count = (width - 2) * (height - 2)
    for row in range(1, height - 1):
        for index in range(row * width + 1, (row + 1) * width - 1):
            laplacian = (4 * pixels[index] - pixels[index - 1] - pixels[index + 1]
                         - pixels[index - width] - pixels[index + width])
            total += laplacian
            squares += laplacian * laplacian
    variance = (count * squares - total * total) / count**2
    overexposed = 100 * sum(pixel >= 250 for pixel in pixels) / len(pixels)
    measurements = {"sharpness": round(variance, 2), "overexposed_percent": round(overexposed, 2)}
    thresholds = {"min_sharpness": 1000, "max_overexposed_percent": 20}
    issues = []
    if overexposed > thresholds["max_overexposed_percent"]:
        issues.append("overexposure")
    if variance < thresholds["min_sharpness"]:
        issues.append("sharpness")
    return {"status": "review" if issues else "pass", "issues": issues,
            "measured": measurements, "thresholds": thresholds}


def main():
    """Show the preflight measurements or a distinct scan-read error."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", type=Path)
    args = parser.parse_args()
    try:
        scan = load(args.scan)
    except (OSError, UnicodeError, ValueError) as error:
        print(json.dumps({"status": "read_error", "error": str(error)}))
        return 2
    result = quality(*scan)
    print(json.dumps(result))
    return 0 if result["status"] == "pass" else 3
