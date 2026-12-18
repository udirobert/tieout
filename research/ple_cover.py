"""Generate the PLE Stage-1 media-gallery cover image as SVG (stdlib only)."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

FONT = "font-family='Helvetica,Arial,sans-serif'"


def esc(value):
  return (
      str(value)
      .replace("&", "&amp;")
      .replace("<", "&lt;")
      .replace(">", "&gt;")
      .replace('"', "&quot;")
  )


def text(x, y, value, size=12, fill="#e2e8f0", anchor="start", weight="normal",
         opacity=1.0, spacing=None):
  spacing_attr = f" letter-spacing='{spacing}'" if spacing else ""
  return (
      f"<text x='{x}' y='{y}' font-size='{size}' fill='{fill}'"
      f" text-anchor='{anchor}' font-weight='{weight}' opacity='{opacity}'"
      f" {FONT}{spacing_attr}>{esc(value)}</text>"
  )


def rect(x, y, w, h, fill, stroke="none", rx=0, opacity=1.0, width=1.0):
  return (
      f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{rx}' fill='{fill}'"
      f" stroke='{stroke}' stroke-width='{width}' opacity='{opacity}'/>"
  )


def line(x1, y1, x2, y2, stroke="#334155", width=1.0, opacity=1.0, dash=""):
  dash_attr = f" stroke-dasharray='{dash}'" if dash else ""
  return (
      f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{stroke}'"
      f" stroke-width='{width}' opacity='{opacity}'{dash_attr}/>"
  )


def card(x, title, lines, accent):
  out = [
      rect(x, 260, 190, 118, "#0f2438", stroke=accent, rx=16, opacity=0.96,
           width=1.6),
      rect(x, 260, 190, 6, accent, rx=3, opacity=0.95),
      text(x + 95, 299, title, size=16, fill="#f8fafc", anchor="middle",
           weight="bold"),
  ]
  for i, value in enumerate(lines):
    out.append(text(x + 95, 326 + i * 20, value, size=11.5, fill="#a8b7c7",
                    anchor="middle"))
  return out


def metric(x, value, label, accent):
  return [
      rect(x, 458, 255, 92, "#0b1b2d", stroke="#233c55", rx=14, opacity=0.94,
           width=1.2),
      text(x + 127.5, 494, value, size=24, fill=accent, anchor="middle",
           weight="bold"),
      text(x + 127.5, 523, label, size=11.5, fill="#a8b7c7", anchor="middle"),
  ]


def cover():
  out = []
  # blueprint grid
  for x in range(0, 1201, 40):
    out.append(line(x, 0, x, 630, stroke="#17304a", opacity=0.22))
  for y in range(0, 631, 40):
    out.append(line(0, y, 1200, y, stroke="#17304a", opacity=0.22))
  # surveyor ticks / engineering motif
  out.append(line(820, 42, 1135, 205, stroke="#31577d", width=2.0, opacity=0.45))
  out.append(line(1135, 42, 820, 205, stroke="#31577d", width=2.0, opacity=0.30))
  for x in range(840, 1136, 37):
    out.append(line(x, 42, x + 18, 62, stroke="#3e6b96", width=1.0, opacity=0.28))
  out.append(rect(52, 50, 205, 28, "#123049", stroke="#2c628f", rx=14,
                  opacity=0.95, width=1.0))
  out.append(text(154.5, 69, "PLE · STAGE 1 WRITEUP", size=11.5, fill="#7dd3fc",
                  anchor="middle", weight="bold", spacing="1.4"))
  out.append(text(60, 145, "plan-verify", size=64, fill="#f8fafc", weight="bold"))
  out.append(text(64, 184, "evidence-led engineering agents under budget",
                  size=22, fill="#9fb3c8"))
  out.append(text(64, 219, "criterion ledger  ·  deterministic lint  ·  adversarial verification",
                  size=14, fill="#67e8f9", opacity=0.92))
  # pipeline flow
  xs = [60, 280, 500, 720, 940]
  cards = [
      ("PLAN", ["read-only index", "stable C### criteria"], "#38bdf8"),
      ("WORK", ["bounded edit/read", "gated multimodality"], "#818cf8"),
      ("VERIFY", ["zero-cost lint", "adversarial audit"], "#34d399"),
      ("REPAIR", ["anti-stall control", "bounded iterations"], "#fbbf24"),
      ("DELIVER", ["clean artifacts", "evidence brief"], "#f472b6"),
  ]
  for i, (x, (title, lines, accent)) in enumerate(zip(xs, cards)):
    out.extend(card(x, title, lines, accent))
    if i < len(cards) - 1:
      out.append(line(x + 190, 319, x + 220, 319, stroke="#64748b", width=2.2,
                      opacity=0.75))
      out.append(f"<path d='M {x + 220} 319 l -8 -5 v 10 z' fill='#64748b' opacity='0.85'/>")
  # metrics
  metrics = [
      (60, "29/29", "dev tasks measured", "#34d399"),
      (345, "0.328–0.344", "local judge score range", "#38bdf8"),
      (630, "93.1%", "cache-read share", "#818cf8"),
      (915, "$0.295", "variance validation cost", "#fbbf24"),
  ]
  for x, value, label, accent in metrics:
    out.extend(metric(x, value, label, accent))
  out.append(text(60, 596, "artifact provenance preserved  ·  no payload hand-edits  ·  deterministic checks exact",
                  size=12.5, fill="#72869a"))
  out.append(text(1140, 596, "PAPAJAMS", size=11.5, fill="#72869a",
                  anchor="end", weight="bold", spacing="1.2"))
  return (
      "<svg xmlns='http://www.w3.org/2000/svg' width='1200' height='630'"
      " viewBox='0 0 1200 630'>\n"
      "<defs>"
      "<linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>"
      "<stop offset='0' stop-color='#06101d'/>"
      "<stop offset='0.55' stop-color='#081a2c'/>"
      "<stop offset='1' stop-color='#101629'/>"
      "</linearGradient>"
      "<radialGradient id='glow' cx='0.72' cy='0.20' r='0.65'>"
      "<stop offset='0' stop-color='#155e75' stop-opacity='0.42'/>"
      "<stop offset='1' stop-color='#06101d' stop-opacity='0'/>"
      "</radialGradient>"
      "</defs>\n"
      "<rect width='1200' height='630' fill='url(#bg)'/>\n"
      "<rect width='1200' height='630' fill='url(#glow)'/>\n"
      + "\n".join(out)
      + "\n</svg>\n"
  )


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--out", default="research/data/ple-figures/cover.svg")
  args = parser.parse_args(argv)
  content = cover()
  ET.fromstring(content)
  path = Path(args.out)
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(content)
  print(f"wrote {path} ({path.stat().st_size} bytes)")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
