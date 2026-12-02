#!/usr/bin/env python3
"""
Render one task/intent of an i3Digital bot flow as a detailed, interactive
HTML diagram in the house visual style (pan/zoom, colored nodes by type,
curved labeled connectors, click-through popups).

Usage:
    python3 render_flow.py <flow_file> "<sequence name>" <output.html> [--rtl] [--title "..."]

    python3 render_flow.py <flow_file> --list
        Lists every sequence name found in the file, for picking one.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flow_codec import load_flow
from extract_flow_graph import build_graph, list_sequences
from layout import layout, ROW_H

TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "template.html")


def render(flow_path, sequence_name, out_path, rtl=False, title=None, subtitle=""):
    data, fmt = load_flow(flow_path)
    graph = build_graph(data, sequence_name)

    seq = next(s for s in data["flowSequenceItemList"] if s["name"] == sequence_name)
    layout(graph["nodes"], graph["edges"], seq["startAction"])

    max_y = max((n["y"] for n in graph["nodes"]), default=0) + ROW_H + 100
    max_x = max((n["x"] for n in graph["nodes"]), default=0) + 205 + 100

    tpl = open(TEMPLATE_PATH, encoding="utf-8").read()
    tpl = tpl.replace("__LANG__", "ar" if rtl else "en")
    tpl = tpl.replace("__DIR__", "rtl" if rtl else "ltr")
    tpl = tpl.replace("__TITLE__", title or graph["title"])
    tpl = tpl.replace("__SUBTITLE__", subtitle)
    tpl = tpl.replace("__CANVAS_W__", str(max_x))
    tpl = tpl.replace("__CANVAS_H__", str(max_y))
    tpl = tpl.replace("__NODES_JSON__", json.dumps(graph["nodes"], ensure_ascii=False))
    tpl = tpl.replace("__EDGES_JSON__", json.dumps(graph["edges"], ensure_ascii=False))
    tpl = tpl.replace("__POPUP_JSON__", json.dumps(graph["popupData"], ensure_ascii=False))

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(tpl)
    return out_path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("flow_file")
    p.add_argument("sequence_name", nargs="?")
    p.add_argument("output", nargs="?")
    p.add_argument("--list", action="store_true")
    p.add_argument("--rtl", action="store_true", help="Set page direction to RTL (for Arabic flows)")
    p.add_argument("--title", default=None)
    p.add_argument("--subtitle", default="")
    args = p.parse_args()

    data, fmt = load_flow(args.flow_file)

    if args.list:
        for name in list_sequences(data):
            print(name)
        return

    if not args.sequence_name or not args.output:
        p.error("sequence_name and output are required unless --list is given")

    out = render(
        args.flow_file,
        args.sequence_name,
        args.output,
        rtl=args.rtl,
        title=args.title,
        subtitle=args.subtitle,
    )
    print("Wrote", out)


if __name__ == "__main__":
    main()
