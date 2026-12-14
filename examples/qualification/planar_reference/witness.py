"""Rebuild the illustrated post hoc challenge from the stored Brown 5 fit."""

import argparse
from pathlib import Path

from nisayon.engine.io import canonical_bytes, digest
from nisayon.instrumentation.planar import audit_planar

from .conventional import compare
from .study import RESULTS, SCALE, _cases


def figure(packet, report):
    """Show the three critical disks at full scale and around the best translation."""
    center = [v["numerator"] / v["denominator"] / SCALE for v in report["bounded"]["center"]]
    xy = {r["trial_id"]: r["xy"] for r in packet["capture"]["attempts"]}
    points = {w["trial_id"]: xy[w["trial_id"]] for w in report["bounded"]["support"]}
    colors = {"44": "#166d86", "13": "#a44226", "20": "#61469d"}
    if {key[-2:] for key in points} != set(colors):
        raise ValueError("unexpected active constraints")
    radius = (packet["contract"]["tolerance"] + 1) / SCALE
    parts = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 562" role="img" aria-labelledby="title desc">
<title id="title">No single translation fits all three corners at 0.54 pixels</title>
<desc id="desc">Each disk contains the translations allowed by one corner of left12. The three disks overlap in pairs. The enlarged central gap shows why the block fails even with an unrestricted shift.</desc>
<rect width="1100" height="562" fill="#fbfaf7"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#182834">
<text x="38" y="41" font-size="23" font-weight="bold">Each pair admits a translation</text>
<text x="586" y="41" font-size="23" font-weight="bold">All three leave a gap</text>
<text x="38" y="71" font-size="17">Allowed offsets at a 0.54 px tolerance</text>
<text x="586" y="71" font-size="17">Enlarged around the best common offset</text>
<path d="M550 24V536" stroke="#c9d2d5"/>
<clipPath id="zoom"><rect x="586" y="101" width="476" height="380" rx="4"/></clipPath>"""
    ]
    for ox, oy, scale in ((274, 258, 205), (824, 288, 1670)):
        zoom = scale > 300
        parts.append('<g clip-path="url(#zoom)">' if zoom else "<g>")
        for key, (x, y) in points.items():
            cx = ox + scale * (x / SCALE - center[0])
            cy = oy + scale * (y / SCALE - center[1])
            label = key[-2:]
            color = colors[label]
            parts.append(
                f'<circle cx="{cx:.4f}" cy="{cy:.4f}" r="{radius * scale:.4f}" fill="{color}" fill-opacity=".14" stroke="{color}" stroke-width="2.4"/>'
            )
            if not zoom:
                parts.append(f'<circle cx="{cx:.4f}" cy="{cy:.4f}" r="5" fill="{color}"/>')
                parts.append(
                    f'<text x="{cx + 12:.3f}" y="{cy + 6:.3f}" font-size="18" font-weight="bold" fill="{color}">{label}</text>'
                )
        parts.append("</g>")
    parts.append("""<rect x="244.8" y="235.0" width="58.4" height="46.7" stroke="#263644" stroke-dasharray="5 4" fill="none"/>
<g font-size="20" font-weight="bold" text-anchor="middle">
<text x="664" y="263" fill="#166d86">44</text>
<text x="980" y="263" fill="#a44226">13</text>
<text x="845" y="438" fill="#61469d">20</text>
</g>
<path d="M815 288h18M824 279v18" stroke="#182834" stroke-width="2.6"/>
<g stroke="#182834" fill="none" stroke-width="2">
<path d="M38 523h102.5M38 518v10M140.5 518v10"/>
<path d="M586 523h83.5M586 518v10M669.5 518v10"/>
</g>
<g font-size="17">
<text x="153" y="529">0.5 px</text>
<text x="683" y="529">0.05 px</text>
<text x="300" y="529">left12 · Brown 5</text>
<text x="810" y="529">+  Best common offset</text>
</g>
</g></svg>""")
    return ("\n".join(parts) + "\n").encode()


def witness():
    packet = next(p for k, p in _cases() if k == "opencv_brown5-1-left12.jpg-500000")
    # A new explicit contract only for illustrating the gap, after the primary result.
    packet["contract"]["tolerance"] = 540000
    pin = digest(packet["contract"])
    packet["capture"]["contract_sha256"] = pin
    raw = canonical_bytes(packet)
    report = audit_planar(raw, contract_sha256=pin, capture_sha256=digest(packet))
    ordinary = compare(packet)
    if (
        ordinary["pairs"] != "unresolved"
        or ordinary["ordinary"] != "violated"
        or report["reason"] != "no_common_translation"
    ):
        raise ValueError("three-way conflict not reproduced")
    return {
        "left12.json": raw,
        "proof.json": canonical_bytes(report),
        "translation.svg": figure(packet, report),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True)
    for name, data in witness().items():
        if args.out:
            with (args.out / name).open("xb") as stream:
                stream.write(data)
        elif (RESULTS / name).read_bytes() != data:
            raise ValueError(f"{name} does not match the camera records")
        print(name, len(data))


if __name__ == "__main__":
    main()
