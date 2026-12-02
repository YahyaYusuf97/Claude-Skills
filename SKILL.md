---
name: "bot-flow-visualizer"
description: "Visualize an i3Digital bot flow (.i3DigitalBotFlow or its YAML/JSON export) as one self-contained interactive HTML: task overview, task drop-down, clickable jumps between tasks, message popups."
---

# Bot flow visualizer

Renders an i3Digital bot flow export as **one self-contained HTML file** covering the whole bot:

- **Drop-down** in the top bar listing `Overview` plus every task / bot state. Only the selected view is drawn.
- **Overview**: one box per task/state (bot states dark green, reusable tasks blue, entry point marked), an arrow for every task-to-task jump, and a route box per arrow listing the menu-choice path that leads to each jump (e.g. `جاهز ماركت › مشكلة في الطلب › after any option`). Clicking a box opens that task; clicking a route opens the exact jump block.
- **Task view**: the task's full action chain (start → menus → messages → decisions → transfers → jumps/disconnect) on a pan/zoom canvas, colour-coded by action kind, branch labels above each target, dashed fall-through lines where a path ends and execution resumes after its menu/decision.
- **Jump blocks open the child task**: clicking a `Jump to Reusable Task` block (or any action that references another sequence) switches the view to the child task, focused on its start. A yellow **Back to <caller>** button returns to the calling block and highlights it. The small `i` on a jump block opens its details instead.
- **Popups** per block: full message text, image links, menu buttons, no-match reprompt, decision expression, queue, reached-from / next (clickable, also across tasks). A task's start popup lists **Called from** (every caller with its route) and **Where each first-level choice ends up** (queues, jumps, disconnects, plus what happens on no input / no match).
- **Readability**: every text colour has at least 4.5:1 contrast against its own box (dark boxes white text, light boxes dark text; edge labels dark with a halo). Labels 14.5px bold, sub-text 12.5px semibold, popups 14px+. Arabic/Hebrew text is detected per string and right-aligned (`direction:rtl`); mixed-direction routes are isolated with `<bdi>`.
- **Self-contained**: no external fonts, scripts, stylesheets or images; system font stack only. Message images stay as links inside popups.

## When to use this

Whenever the person has a `.i3DigitalBotFlow` file, or a YAML/JSON export of the same schema (`flowSequenceItemList`, `actionList`, `nextAction`, `paths`, `startAction`, `__type`, ...), and wants to visualize, diagram, map out, or walk through the bot, a task, an intent, or how tasks connect, even without the word "visualize" ("walk me through what happens for the refund intent", "show me the change-worker flow").

## How to run (default: whole bot)

1. Write the script under **render_bot.py source** at the end of this file, verbatim, to `render_bot.py` in the working directory (Write tool). It needs only the Python standard library (PyYAML only for YAML input).
2. Copy the uploaded flow into its own empty directory and run:
   ```bash
   python3 -I render_bot.py path/to/Flow.i3DigitalBotFlow out.html [--title "Custom title"]
   ```
3. Do the sanity check below, then deliver `out.html` as a file (SendUserFile); it is the only file to ship. Publish it as an artifact only if the person asks for a link.

If the person names a single task, still render the whole bot and tell them which drop-down entry holds that task. Use the legacy single-task mode only if they explicitly want a file containing just one task.

## What render_bot.py assumes about the flow

- **Solid edges**: `nextAction` and `paths[].nextActionId` (labelled with the path `label`).
- **Fall-through (dashed)**: Architect resumes at the action after the enclosing menu/decision when a path ends without its own next step. Empty outputs such as `Max No Inputs` / `Max No Matches` (merged into one label) or `Failure` do the same. A path that ends with nothing after it at the top of a task goes to a synthetic `End of <task>` block.
- **Jumps**: any action whose top-level field holds another sequence's id (e.g. `TransferTaskAction.taskReference`) is a jump block, an Overview arrow, and a Called-from entry on the child.
- **Routes**: choice labels from the task start to the jump; `after any option` means the jump is reached by falling through after a menu.
- **Unreachable actions** are drawn in a dashed "Not reachable from the start of this task" frame.
- **Kinds** come from `__type` substrings: Communicate → message, Menu/Ask*/WaitForInput → menu, Decision/Switch/Condition → decision, Transfer* or has `queues` → transfer, Disconnect/Exit*/End* → end, Data/Variable/Set/Update/Loop/Call/Calculate → data step, anything else → generic gray. Extend `kind_of()` if a common type lands in gray.

## Sanity check before delivering (render_bot.py)

- Check that the subtitle's counts (tasks/states, actions, cross-task jumps) match the file.
- If `google-chrome` + `playwright` are available, load the HTML headless and confirm: no page errors; clicking a `.k-jump` block switches the view to the child and shows the Back button; Back returns and highlights the jump block. Screenshot the Overview and one task view and look at them.
- If you change colours, keep `--fg` / `--sub` at 4.5:1 or more against each box background. Keep `color-scheme: light` pinned.
- Do not add `<link>`, external `<script src>`, `@import` or web fonts; the file must open offline.
- Do not reuse the class name `open` for anything inside nodes: `.overlay.open` controls the popup.

## Whole-bot limitations

- Layout is a tidy tree per task; menus with many options make wide canvases (use Fit / zoom).
- Loops / back-references inside a task are drawn as arcs on the right side.
- The Overview orders tasks by jump distance from `initialSequence`; tasks that are never jumped to sit on the last row.
- Message images are links, not embedded thumbnails.

## Legacy single-task mode (scripts/render_flow.py)

Use only when a file with just one task is explicitly wanted. It has no overview, no jump navigation and no fall-through edges.

Three scripts in `scripts/`, run in sequence by `render_flow.py`:

1. **`flow_codec.py`** — `load_flow(path)` auto-detects the file's actual encoding and returns a plain dict:
   - `.i3DigitalBotFlow`: base64 → percent-decode (`encodeURIComponent` escaping, safe chars `!*'()`) → JSON.
   - Plain `.json` dump of the same schema.
   - Plain `.yaml`/`.yml` export of the same schema.
   `encode_i3(data, path)` writes a dict back out in the exact `.i3DigitalBotFlow` format, if you ever need to round-trip.

2. **`extract_flow_graph.py`** — `build_graph(data, sequence_name)` walks one top-level sequence's `actionList`, following `nextAction` (linear) and `paths[].nextActionId` (branches, using the path's `label`) to build `nodes`, `edges`, and `popupData`. It classifies each action's node color/icon by its `__type` (see `TYPE_STYLE` dict at the top of the file — extend it if you hit an action type not yet mapped) and auto-extracts human-readable text for the popup by recursively pulling every non-empty `lit.text` string out of the action's nested `config`/`operand` tree (this is how `CommunicateAction` message text, menu button labels, etc. surface without per-type parsing). `list_sequences(data)` lists every available task/intent name in the file.

3. **`layout.py`** — `layout(nodes, edges, start_id)` assigns x/y pixel positions via a simple BFS-depth layered layout (one row per depth from the task's start action, nodes spread evenly within a row). This is good enough for the common case of mostly-linear flows with occasional branches; dense flows with many crossing branches may need a manual pass afterward (adjusting `n["x"]`/`n["y"]` in the generated JS, or just widening `COL_GAP`/`ROW_H` in `layout.py`).

`render_flow.py` ties it together and fills `assets/template.html` (the fixed visual style — do not regenerate this CSS/JS from scratch, reuse it so every diagram looks consistent).

### Legacy usage

```bash
# List every task/intent name available in the file first
python3 scripts/render_flow.py path/to/Flow.i3DigitalBotFlow --list

# Render one of them
python3 scripts/render_flow.py path/to/Flow.i3DigitalBotFlow "Change_Worker" output.html \
    --title "Change worker flow" --subtitle "Auto-generated from Flow.i3DigitalBotFlow"

# For Arabic (or other RTL) flows, add --rtl so the page direction is correct
python3 scripts/render_flow.py path/to/Flow.i3DigitalBotFlow "مدار" output.html --rtl
```

Then present `output.html` to the user as an artifact (publish it) or as a downloadable file, per the user's preference.

### Legacy sanity checks

- **Open the generated JS and skim `nodes`/`edges`** — confirm the branch count and labels match what you'd expect from the source `paths` (e.g. a `DecisionAction` with "Yes"/"No" should produce exactly two outgoing edges with those labels). If something looks off, re-check `extract_flow_graph.py`'s handling of that action's `__type` against the raw JSON for that action.
- **If a new action `__type` shows up that isn't in `TYPE_STYLE`**, it falls back to a generic gray style — that's fine for occasional unknowns, but if it's a common one in this bot, add a proper entry (css class + icon) so it reads clearly.
- **Dark mode**: `template.html` is pinned to `color-scheme: light` with an explicit base text color — this is deliberate (the palette is hardcoded, not CSS-variable-based, so it must not try to invert). Don't remove that pin when editing the template.
- **For a flow with a lot of branches/depth**, the auto-layout can get wide. If the rendered canvas feels cramped or boxes look squeezed, widen `COL_GAP` or `ROW_H` in `layout.py` rather than hand-editing every node's x/y.

### Legacy limitations

- Dead-end branches (paths with no `nextActionId`, e.g. `Max No Inputs`/`Max No Matches` outputs) are currently dropped rather than drawn as terminal nodes. If the user specifically wants those shown, add a synthetic terminal node per such path in `build_graph`.
- The popup's auto-extracted text is a generic "pull every literal string" pass — it won't categorize content into curated sections (like the original hand-built example's "Keywords" vs "Bot message" vs "Note" sections). It's good enough to show what each step actually says/does, but if the user wants curated popup sections, that requires per-action-type templates in `_popup_for()`. (render_bot.py already has curated per-type popups and draws dead-end outputs as fall-through edges.)

## render_bot.py source

```python
#!/usr/bin/env python3
"""render_bot.py - whole-bot interactive HTML for an i3Digital bot flow.

One self-contained HTML file (no external fonts/scripts/CSS) with:
  * a drop-down listing the Overview and every task / bot state,
  * an Overview that draws each task/state as a box and every jump between
    them, labelled with the menu-choice routes that lead to each jump,
  * one detailed view per task/state (only the selected one is drawn),
  * Jump-to-task blocks that open the child task on click, with a Back
    button that returns to the calling block,
  * popups with message text, menu buttons, decisions, queues, callers.

Usage:  python3 render_bot.py <flow.i3DigitalBotFlow|.json|.yaml> <out.html> [--title T]
"""
import argparse
import base64
import html
import json
import re
import sys
import urllib.parse
from collections import deque

sys.setrecursionlimit(20000)

# ------------------------------------------------------------------ decode


def load_flow(path):
    raw = open(path, "rb").read()
    try:
        return json.loads(urllib.parse.unquote(base64.b64decode(raw, validate=True).decode("utf-8")))
    except Exception:
        pass
    text = raw.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except Exception:
        pass
    try:
        import yaml  # type: ignore
        d = yaml.safe_load(text)
        if isinstance(d, dict):
            return d
    except Exception:
        pass
    raise SystemExit("Could not parse %s as .i3DigitalBotFlow, JSON or YAML" % path)


# ------------------------------------------------------------------ helpers
AR = re.compile(r"[֐-ࣿיִ-﷿ﹰ-]")
MAXNM = "Max No Inputs / Max No Matches"
SKIP = ("uiMetaData", "metaData")


def is_rtl(t):
    return bool(AR.search(t or ""))


def esc(t):
    return html.escape(str(t), quote=True)


def lits(o, out=None):
    out = [] if out is None else out
    if isinstance(o, dict):
        l = o.get("lit")
        if isinstance(l, dict) and l.get("type") == "str" and l.get("text", "").strip():
            out.append(l["text"])
        for k, v in o.items():
            if k not in SKIP:
                lits(v, out)
    elif isinstance(o, list):
        for v in o:
            lits(v, out)
    return out


def comm_parts(expr):
    texts, imgs = [], []

    def walk(o, img=False):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "MakeImageFromUrl":
                    walk(v, True)
                elif k == "lit" and isinstance(v, dict) and v.get("type") == "str" and v.get("text", "").strip():
                    (imgs if img else texts).append(v["text"])
                elif k not in SKIP and k != "text":
                    walk(v, img)
        elif isinstance(o, list):
            for v in o:
                walk(v, img)

    if isinstance(expr, list):
        for x in expr:
            t, i = comm_parts(x)
            texts += t
            imgs += i
        return texts, imgs
    walk((expr or {}).get("config") if isinstance(expr, dict) else None)
    return list(dict.fromkeys(texts)), list(dict.fromkeys(imgs))


def short(t, n=90):
    t = " ".join(str(t).split())
    return t if len(t) <= n else t[:n].rstrip() + "…"


def menu_buttons(a):
    try:
        items = a["chooser"]["properties"]["quickReplies"]["properties"]["buttons"]["config"]["lit"]["items"]
        return [b["properties"]["value"]["config"].get("lit", {}).get("text", "") for b in items]
    except Exception:
        return [p.get("label") for p in a.get("paths") or [] if p.get("nextActionId") and p.get("label")]


def queues_of(a):
    q = a.get("queues") or []
    if isinstance(q, dict):
        q = [q]
    return [x.get("text", "") for x in q if isinstance(x, dict) and x.get("text")]


ICON = {"start": "🚦", "task": "🧩", "message": "💬", "menu": "📋", "decision": "◆", "handoff": "👨‍💼",
        "jump": "↪️", "end": "⏹", "context": "🧮", "general": "⚙️"}


def kind_of(a, jt):
    t = a.get("__type", "")
    if jt:
        return "jump"
    if "Communicate" in t:
        return "message"
    if "Menu" in t or t.startswith("Ask") or "WaitForInput" in t:
        return "menu"
    if "Decision" in t or "Switch" in t or "Condition" in t:
        return "decision"
    if t.startswith("Transfer") or queues_of(a):
        return "handoff"
    if "Disconnect" in t or t.startswith("Exit") or t.startswith("End"):
        return "end"
    if any(k in t for k in ("Data", "Variable", "Set", "Update", "Loop", "Call", "Calculate")):
        return "context"
    return "general"


TERMINAL_TYPES = ("DisconnectAction", "ExitBotFlowAction", "EndTaskAction", "EndStateAction")


# ------------------------------------------------------------------ build
def build(data, src_name, title=None):
    seqs = data.get("flowSequenceItemList", [])
    sid = {s["id"]: s for s in seqs}
    initial = data.get("initialSequence") or (seqs[0]["id"] if seqs else None)

    def jump_target(a, own):
        for k, v in a.items():
            if k in ("id", "nextAction", "trackingId"):
                continue
            if isinstance(v, str) and v in sid and v != own:
                return v
        return None

    views, popups, node_view, start_of, jumps = {}, {}, {}, {}, []
    callers = {}  # seq id -> [jump node ids]
    graphs = {}

    for s in seqs:
        S = s["id"]
        acts = {a["id"]: a for a in s.get("actionList", [])}
        stype = s.get("__type", "Task")
        nodes, edges, tree, parent, visited = {}, [], {}, {}, set()
        start = "start-" + S
        end_id = "end-" + S
        start_of[S] = start

        def add(nid, k, label, sub, extra=None):
            n = {"id": nid, "k": k, "icon": ICON[k], "label": label, "sub": sub,
                 "lar": is_rtl(label), "sar": is_rtl(sub)}
            if extra:
                n.update(extra)
            nodes[nid] = n
            node_view[nid] = S

        def node_for(aid):
            a = acts[aid]
            jt = jump_target(a, S)
            k = kind_of(a, jt)
            t = a.get("__type", "")
            sub = ""
            if k == "message":
                tx, im = comm_parts(a.get("communication"))
                sub = short(tx[0]) if tx else ""
                if im:
                    sub += " 🖼"
            elif k == "menu":
                tx, _ = comm_parts(a.get("question"))
                sub = short(tx[0]) if tx else short((lits(a) or [""])[0])
            elif k == "decision":
                ex = a.get("expression")
                sub = ex.get("text", "") if isinstance(ex, dict) else "%d paths" % len(a.get("paths") or [])
            elif k == "handoff":
                q = queues_of(a)
                sub = ("Queue: " + ", ".join(q)) if q else t
            elif k == "jump":
                sub = sid[jt].get("name", "")
            elif k == "end":
                sub = "End conversation" if "Disconnect" in t else t
            else:
                ls = lits(a)
                sub = short(ls[0]) if ls else t
            extra = {"jump": jt} if jt else None
            add(aid, k, a.get("name") or t, sub, extra)
            if jt:
                jumps.append((S, aid, jt))
                callers.setdefault(jt, []).append(aid)

        need_end = [False]

        def walk(aid, cont):
            if aid in visited or aid not in acts:
                return
            visited.add(aid)
            node_for(aid)
            a = acts[aid]
            kids = {"branch": [], "chain": None, "cont": None}
            tree[aid] = kids
            nxt = a.get("nextAction") if a.get("nextAction") in acts else None
            paths = a.get("paths") or []
            if paths:
                resume = nxt or cont
                dead = []
                for p in paths:
                    tgt = p.get("nextActionId")
                    lab = p.get("label") or p.get("outputId") or ""
                    if tgt in acts:
                        edges.append([aid, tgt, lab, "n"])
                        if tgt not in visited:
                            kids["branch"].append(tgt)
                            parent[tgt] = (aid, lab, "branch")
                        walk(tgt, resume)
                    else:
                        dead.append(lab)
                if dead:
                    lab = MAXNM if set(dead) == {"Max No Inputs", "Max No Matches"} else " / ".join(dead)
                    if resume:
                        edges.append([aid, resume, lab, "f"])
                    elif nodes[aid]["k"] not in ("jump",):
                        edges.append([aid, end_id, lab, "f"])
                        need_end[0] = True
                if nxt and nxt not in visited:
                    if kids["branch"]:
                        kids["cont"] = nxt
                        parent[nxt] = (aid, "", "cont")
                    else:
                        kids["chain"] = nxt
                        parent[nxt] = (aid, "", "chain")
                    walk(nxt, cont)
            elif nxt:
                edges.append([aid, nxt, "", "n"])
                if nxt not in visited:
                    kids["chain"] = nxt
                    parent[nxt] = (aid, "", "chain")
                walk(nxt, cont)
            else:
                k = nodes[aid]["k"]
                if k == "jump" or a.get("__type") in TERMINAL_TYPES:
                    return
                if cont:
                    edges.append([aid, cont, "", "f"])
                else:
                    edges.append([aid, end_id, "", "f"])
                    need_end[0] = True

        label = s.get("name", S)
        add(start, "start" if stype == "BotState" else "task", label,
            ("Bot state" if stype == "BotState" else "Reusable task") + (" · flow entry point" if S == initial else ""))
        tree[start] = {"branch": [], "chain": None, "cont": None}
        if s.get("startAction") in acts:
            edges.append([start, s["startAction"], "", "n"])
            tree[start]["chain"] = s["startAction"]
            parent[s["startAction"]] = (start, "", "chain")
            walk(s["startAction"], None)
        orphans = []
        for aid in acts:
            if aid not in visited:
                orphans.append(aid)
                walk(aid, None)
        orphans = [o for o in orphans if o in tree]
        # a continuation reached only when branches end: make sure it has an arrow
        incoming = {b for _, b, _, _ in edges}
        for aid, k in tree.items():
            if k["cont"] and k["cont"] not in incoming:
                edges.append([aid, k["cont"], "after branches", "f"])
        if need_end[0]:
            add(end_id, "end", "End of " + label, "No further action configured on this path")

        # ---------------- layout
        NODE_W, GAP, ROW_H, PAD = 230, 50, 185, 70
        SLOT = NODE_W + GAP
        depth, xs, slot = {}, {}, [0]

        def single_chain(nid):
            k = tree.get(nid)
            while k:
                if k["branch"] or k["cont"]:
                    return False
                nid = k["chain"]
                k = tree.get(nid) if nid else None
            return True

        def pdepth(nid, d):
            depth[nid] = d
            k = tree.get(nid, {"branch": [], "chain": None, "cont": None})
            m = d
            for b in k["branch"]:
                m = max(m, pdepth(b, d + 1))
            if k["chain"]:
                m = max(m, pdepth(k["chain"], d + 1))
            if k["cont"]:
                m = max(m, pdepth(k["cont"], m + 1))
            return m

        def setcol(nid, x):
            xs[nid] = x
            k = tree.get(nid)
            if k and k["chain"]:
                setcol(k["chain"], x)

        def px(nid):
            k = tree.get(nid, {"branch": [], "chain": None, "cont": None})
            if k["branch"]:
                bx = [px(b) for b in k["branch"]]
                x = (min(bx) + max(bx)) / 2.0
            elif k["chain"]:
                x = px(k["chain"])
            else:
                x = slot[0]
                slot[0] += 1
            xs[nid] = x
            if k["cont"]:
                if single_chain(k["cont"]):
                    setcol(k["cont"], x)
                else:
                    px(k["cont"])
            return x

        maxd = pdepth(start, 0)
        px(start)
        main_cols = max(slot[0], 1)
        groups = []
        if need_end[0]:
            depth[end_id] = maxd + 1
            xs[end_id] = xs[start]
            maxd += 1
        if orphans:
            od = maxd + 2
            slot[0] = 0
            m2 = od
            for o in orphans:
                m2 = max(m2, pdepth(o, od))
                px(o)
            ox = [nid for nid in tree if depth.get(nid, -1) >= od and nid not in (start, end_id)]
            maxd = m2
        cols = max(main_cols, slot[0])
        for nid, n in nodes.items():
            n["x"] = int(PAD + xs.get(nid, 0) * SLOT)
            n["y"] = int(PAD + depth.get(nid, 0) * ROW_H)
        if orphans:
            ys = [nodes[i]["y"] for i in ox]
            xs2 = [nodes[i]["x"] for i in ox]
            groups.append({"x": min(xs2) - 35, "y": min(ys) - 45, "w": max(xs2) - min(xs2) + NODE_W + 70,
                           "h": max(ys) - min(ys) + 165, "title": "Not reachable from the start of this task"})
        W = int(PAD * 2 + cols * SLOT)
        H = int(PAD + (maxd + 1) * ROW_H + 60)
        graphs[S] = {"acts": acts, "nodes": nodes, "edges": edges, "tree": tree, "parent": parent, "start": start}
        nice = "Bot state" if stype == "BotState" else "Task"
        views[S] = {"kind": "seq", "title": label, "short": label,
                    "menu": "%s  ·  %s%s" % (label, nice, " · entry" if S == initial else ""),
                    "w": W, "h": H, "nodes": list(nodes.values()), "edges": edges, "groups": groups}

    # ---------------- routes (menu choices leading to each jump)
    def route(S, nid):
        g = graphs[S]
        segs = []
        cur = nid
        while cur in g["parent"]:
            p, lab, rel = g["parent"][cur]
            if rel == "branch" and lab:
                segs.append({"t": lab, "ar": is_rtl(lab)})
            elif rel == "cont":
                segs.append({"t": "after any option", "ar": False, "en": True})
            cur = p
        segs.reverse()
        return segs or [{"t": "direct", "ar": False, "en": True}]

    # ---------------- outcomes per first-level choice
    def outcomes(S, from_id, skip_max):
        g = graphs[S]
        out_e = {}
        for a, b, l, k in g["edges"]:
            out_e.setdefault(a, []).append((b, l))
        res, st, seen = [], [from_id], set()
        while st:
            n = st.pop()
            if n in seen:
                continue
            seen.add(n)
            nd = g["nodes"].get(n)
            if not nd:
                continue
            if nd["k"] == "jump":
                res.append(("go", "→ " + sid[nd["jump"]].get("name", ""), n))
                continue
            if nd["k"] == "handoff":
                res.append(("q", nd["sub"], n))
            if nd["k"] == "end":
                res.append(("end", nd["label"] if n.startswith("end-") else "Disconnect", n))
            for b, l in out_e.get(n, []):
                if skip_max and l == MAXNM:
                    continue
                st.append(b)
        uniq = {}
        for k, t, n in res:
            uniq.setdefault(t, (k, t, n))
        return list(uniq.values())

    # ---------------- popups
    def sec(h, body):
        return "<section><h4>%s</h4>%s</section>" % (h, body)

    def msg(t):
        return '<div class="message%s">%s</div>' % (" ar" if is_rtl(t) else "", esc(t))

    def lbl_of(nid):
        n = None
        v = node_view.get(nid)
        if v:
            n = graphs[v]["nodes"].get(nid)
        return ("%s %s" % (n["icon"], n["label"])) if n else nid

    def navrows(lst, empty, raw=False):
        if not lst:
            return "<p>%s</p>" % empty
        rows = []
        for tgt, lab, kind in lst:
            hint = {"f": "falls through to", "j": "jumps to"}.get(kind, "")
            left = lab or hint or "next"
            cls = "" if raw else (" ar" if is_rtl(left) else "")
            rows.append('<div class="nav%s"><span class="lbl%s">%s</span><button onclick="go(\'%s\')">%s</button></div>'
                        % (" col" if raw else "", cls, left if raw else esc(left), tgt, esc(lbl_of(tgt))))
        return "".join(rows)

    def route_html(S, nid):
        segs = [{"t": sid[S].get("name", ""), "en": False}] + route(S, nid)
        return '<span dir="ltr">' + '<span class="sep">›</span>'.join(
            '<bdi class="%s">%s</bdi>' % ("en" if x.get("en") else "", esc(x["t"])) for x in segs) + "</span>"

    def chips(outs):
        cls = {"go": "green", "q": "blue", "end": "gray"}
        return "".join('<span class="tag %s" onclick="go(\'%s\')">%s</span>' % (cls[k], n, esc(t)) for k, t, n in outs)

    for S, g in graphs.items():
        s = sid[S]
        out_e, in_e = {}, {}
        for a, b, l, k in g["edges"]:
            out_e.setdefault(a, []).append((b, l, k))
            in_e.setdefault(b, []).append((a, l, k))
        for nid, n in g["nodes"].items():
            parts = []
            a = g["acts"].get(nid)
            if nid == g["start"]:
                parts.append(sec("Sequence", "<p><code>%s</code> · %s · %d actions%s</p>" % (
                    esc(s.get("__type", "")), esc(s.get("name", "")), len(g["acts"]),
                    " · <b>flow entry point</b>" if S == initial else "")))
                cl = callers.get(S, [])
                if cl:
                    parts.append(sec("Called from (%d)" % len(cl), navrows([(c, route_html(node_view[c], c), "j") for c in cl], "", raw=True)))
                # first branching action reached by the start chain
                cur = g["tree"][nid]["chain"]
                while cur and not g["tree"].get(cur, {}).get("branch") and g["tree"].get(cur, {}).get("chain"):
                    cur = g["tree"][cur]["chain"]
                if cur and g["tree"].get(cur, {}).get("branch"):
                    rows = []
                    for b in g["tree"][cur]["branch"]:
                        lab = g["parent"][b][1]
                        o1 = outcomes(S, b, True)
                        o2 = [x for x in outcomes(S, b, False) if x[1] not in {y[1] for y in o1}]
                        extra = ('<div class="mini">on no input / no match: %s</div>' % chips(o2)) if o2 else ""
                        rows.append('<tr><td class="%s">%s</td><td>%s%s</td></tr>' % ("ar" if is_rtl(lab) else "", esc(lab), chips(o1), extra))
                    parts.append(sec("Where each first-level choice ends up", '<table class="sum"><tr><th>Choice</th><th>Outcome</th></tr>%s</table>' % "".join(rows)))
            elif nid.startswith("end-"):
                parts.append(sec("Meaning", "<p>Paths arriving here end with no further action configured in this task.</p>"))
            else:
                t = a.get("__type", "")
                parts.append(sec("Action", "<p><code>%s</code> · %s</p>" % (esc(t), esc(a.get("name", "")))))
                k = n["k"]
                if k == "message":
                    tx, im = comm_parts(a.get("communication"))
                    parts.append(sec("Bot message", "".join(msg(x) for x in tx) or "<p>—</p>"))
                    if im:
                        parts.append(sec("Image", "".join('<p><a href="%s" target="_blank" rel="noopener">%s</a></p>' % (esc(u), esc(u)) for u in im)))
                elif k == "menu":
                    tx, _ = comm_parts(a.get("question"))
                    if tx:
                        parts.append(sec("Question", "".join(msg(x) for x in tx)))
                    bt = menu_buttons(a)
                    if bt:
                        parts.append(sec("Buttons", "".join('<span class="tag amber%s">%s</span>' % (" ar" if is_rtl(b) else "", esc(b)) for b in bt)))
                    nm, _ = comm_parts(a.get("noMatches"))
                    if nm:
                        parts.append(sec("No-match reprompt", "".join(msg(x) for x in nm)))
                    if a.get("nextAction") in g["nodes"]:
                        parts.append(sec("After the menu", "<p>When a choice path ends, the flow continues to <b>%s</b>.</p>" % esc(lbl_of(a["nextAction"]))))
                elif k == "decision":
                    ex = a.get("expression")
                    if isinstance(ex, dict):
                        parts.append(sec("Expression", "<p><code>%s</code></p>" % esc(ex.get("text", ""))))
                elif k == "handoff":
                    pr = (a.get("priority") or {}).get("text", "")
                    parts.append(sec("Transfer", "<p>Queue: <b>%s</b>%s</p>" % (esc(", ".join(queues_of(a)) or "—"), (" · Priority: " + esc(pr)) if pr else "")))
                elif k == "jump":
                    tgt = sid[n["jump"]]
                    parts.append(sec("Target", '<p>Jumps to <b>%s</b> (%s). Clicking the block opens it.</p><div class="nav"><button onclick="openTask(\'%s\')">Open %s ▸</button></div>'
                                     % (esc(tgt.get("name")), esc(tgt.get("__type")), nid, esc(tgt.get("name")))))
                else:
                    ls = lits(a)
                    if ls:
                        parts.append(sec("Content", "".join(msg(x) for x in ls[:10])))
            if nid != g["start"]:
                parts.append(sec("Reached from", navrows(in_e.get(nid), "—")))
            if n["k"] != "jump":
                parts.append(sec("Next", navrows(out_e.get(nid), "End.")))
            popups[nid] = {"icon": n["icon"], "title": esc(n["label"]), "tar": n["lar"], "body": "".join(parts)}

    # ---------------- overview
    links = {}
    for S, nid, T in jumps:
        links.setdefault((S, T), []).append(nid)
    lvl = {}
    order = []
    if initial in sid:
        lvl[initial] = 0
        dq = deque([initial])
        while dq:
            c = dq.popleft()
            order.append(c)
            for (a, b) in links:
                if a == c and b not in lvl:
                    lvl[b] = lvl[c] + 1
                    dq.append(b)
    rest = [s["id"] for s in seqs if s["id"] not in lvl]
    base = (max(lvl.values()) + 1) if lvl else 0
    for i, r in enumerate(rest):
        lvl[r] = base
    rows = {}
    for s in seqs:
        rows.setdefault(lvl[s["id"]], []).append(s["id"])
    OW, OGAP, OROW = 280, 420, 330
    widest = max(len(r) for r in rows.values()) if rows else 1
    OWID = max(1100, widest * OW + (widest - 1) * OGAP + 160 + 480)
    onodes = []
    for L, ids in rows.items():
        rw = len(ids) * OW + (len(ids) - 1) * OGAP
        x0 = (OWID - rw) // 2
        for i, S in enumerate(ids):
            g = graphs[S]
            ks = [n["k"] for n in g["nodes"].values()]
            cnt = []
            for k, word in (("menu", "menus"), ("message", "messages"), ("decision", "decisions"), ("jump", "jumps"), ("handoff", "transfers")):
                c = ks.count(k)
                if c:
                    cnt.append("%d %s" % (c, word if c > 1 else word[:-1]))
            qs = sorted({q for a in g["acts"].values() for q in queues_of(a)})
            st = sid[S].get("__type", "Task")
            sub = ("Bot state" if st == "BotState" else "Reusable task") + (" · ENTRY" if S == initial else "") + "\n" + " · ".join(cnt)
            if qs:
                sub += "\nQueues: " + ", ".join(qs)
            onodes.append({"id": "ov-" + S, "k": "ovstate" if st == "BotState" else "ovtask", "icon": "🚦" if st == "BotState" else "🧩",
                           "label": sid[S].get("name", S), "sub": sub, "lar": is_rtl(sid[S].get("name", "")), "sar": False,
                           "ov": S, "x": x0 + i * (OW + OGAP), "y": 60 + L * OROW, "w": OW})
    oedges, oroutes = [], []
    for (S, T), nids in links.items():
        oedges.append(["ov-" + S, "ov-" + T, "%d jump%s" % (len(nids), "" if len(nids) == 1 else "s"), "j"])
        oroutes.append({"a": "ov-" + S, "b": "ov-" + T, "routes": [{"node": n, "segs": route(S, n)} for n in nids]})
    OH = 60 + (max(rows) + 1 if rows else 1) * OROW + 60
    views["__overview__"] = {"kind": "overview", "title": "Overview — tasks and connections", "short": "Overview",
                             "w": OWID, "h": OH, "nodes": onodes, "edges": oedges, "routes": oroutes, "groups": []}
    order_ids = [s["id"] for s in sorted(seqs, key=lambda s: (lvl[s["id"]], s.get("name", "")))]
    D = {"views": views, "order": order_ids, "popups": popups, "nodeView": node_view, "start": start_of}
    return D, (title or data.get("name") or "Bot flow"), "%s · %d tasks/states · %d actions · %d cross-task jumps" % (
        src_name, len(seqs), sum(len(s.get("actionList", [])) for s in seqs), len(jumps))


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#F1F5F4;--ink:#1F2D33;--shadow:0 3px 14px rgba(0,0,0,.14);--shadow2:0 12px 32px rgba(0,0,0,.24)}
html{color-scheme:light}*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI",Tahoma,"Noto Sans Arabic","Geeza Pro","Arial Unicode MS",Arial,sans-serif;background:var(--bg);color:var(--ink);overflow:hidden;user-select:none}
.top{position:fixed;top:0;left:0;right:0;height:64px;background:#00463B;color:#fff;display:flex;align-items:center;gap:10px;padding:0 18px;z-index:1000;box-shadow:0 2px 12px #0004}
.brand{margin-inline-end:auto;min-width:0}.bt{font-size:17px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bs{font-size:12.5px;color:#D7F3EE;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.top button,.top select{background:#ffffff1f;border:1px solid #ffffff66;color:#fff;border-radius:8px;padding:8px 12px;cursor:pointer;font-family:inherit;font-size:13.5px;font-weight:700}
.top button:hover,.top select:hover{background:#ffffff33}.top select{max-width:340px}.top select option{color:#1F2D33;background:#fff}
#back{display:none;background:#FFC107;color:#1F2D33;border-color:#FFC107;font-weight:800}#back:hover{background:#FFD54F}
.vt{position:fixed;top:76px;left:18px;z-index:900;background:#fff;border-radius:10px;padding:8px 14px;box-shadow:var(--shadow);font-weight:800;font-size:15px;color:#00463B}
.wrap{position:fixed;top:64px;left:0;right:0;bottom:0;overflow:hidden;cursor:grab}.wrap.pan{cursor:grabbing}
.canvas{position:absolute;transform-origin:0 0;background-image:radial-gradient(#78909c2e 1px,transparent 1px);background-size:24px 24px}
svg{position:absolute;left:0;top:0;pointer-events:none;overflow:visible}
.node{position:absolute;width:230px;min-height:96px;border-radius:14px;padding:11px 13px;text-align:center;box-shadow:var(--shadow);border:2px solid;cursor:pointer;transition:box-shadow .15s,transform .15s}
.node:hover{transform:translateY(-2px);box-shadow:var(--shadow2);z-index:5}
.ico{font-size:20px;line-height:1.1}.label{font-size:14.5px;font-weight:800;line-height:1.35;margin-top:4px;color:var(--fg)}
.sub{font-size:12.5px;font-weight:600;line-height:1.5;margin-top:5px;white-space:pre-line;color:var(--sub);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.ar{direction:rtl;text-align:right!important;unicode-bidi:plaintext}
.k-start{background:#00463B;border-color:#00251F;--fg:#fff;--sub:#E6F7F4;border-radius:42px}
.k-task{background:#0D47A1;border-color:#082C66;--fg:#fff;--sub:#E3EEFC;border-radius:42px}
.k-message{background:#E0F2F1;border-color:#26A69A;--fg:#00352C;--sub:#0F3F38}
.k-menu{background:#FFF3E0;border-color:#FB8C00;--fg:#7A2600;--sub:#5C2400}
.k-decision{background:#FFF8C4;border-color:#F9A825;--fg:#4A3700;--sub:#3E3000}
.k-handoff{background:#263238;border-color:#11181B;--fg:#fff;--sub:#ECEFF1;border-radius:36px}
.k-jump{background:#E3F2FD;border-color:#1E88E5;--fg:#0B3A75;--sub:#0B3A75;border-width:3px}
.k-end{background:#ECEFF1;border-color:#78909C;--fg:#263238;--sub:#37474F}
.k-context{background:#F3E5F5;border-color:#AB47BC;--fg:#3C1053;--sub:#3C1053}
.k-general{background:#FAFAFA;border-color:#9E9E9E;--fg:#212121;--sub:#333}
.k-ovstate{width:280px;min-height:130px;background:#00463B;border-color:#00251F;--fg:#fff;--sub:#E6F7F4;border-radius:18px}
.k-ovtask{width:280px;min-height:130px;background:#0D47A1;border-color:#082C66;--fg:#fff;--sub:#E3EEFC;border-radius:18px}
.k-ovstate .label,.k-ovtask .label{font-size:17px}.k-ovstate .sub,.k-ovtask .sub{-webkit-line-clamp:6}
.openpill{display:inline-block;margin-top:7px;font-size:12px;font-weight:800;background:#1565C0;color:#fff;border-radius:12px;padding:3px 11px}
.info{position:absolute;top:6px;right:7px;width:24px;height:24px;border-radius:50%;background:#fff;color:#0B3A75;border:1px solid #64B5F6;font:800 13px/21px Georgia,serif;cursor:pointer;padding:0}
.node.hl{outline:4px solid #FFB300;outline-offset:3px}
.group{position:absolute;border:2px dashed #90A4AE;border-radius:22px;background:#ffffff80;pointer-events:none}.group .gt{position:absolute;top:-15px;left:24px;background:#546E7A;color:#fff;font-weight:800;font-size:13px;padding:5px 14px;border-radius:16px}
.elab{font-size:12.5px;font-weight:800;fill:#1F2D33}.elab.f{fill:#37474F;font-weight:700}.elab.j{fill:#004D40}
.routes{position:absolute;background:#fff;border:2px solid #00897B;border-radius:12px;padding:9px 11px;box-shadow:var(--shadow);width:330px;z-index:3}
.routes h5{margin:0 0 6px;font-size:11.5px;color:#00695C;text-transform:uppercase;letter-spacing:.5px}
.chip{display:block;margin:5px 0;padding:6px 10px;border-radius:9px;background:#E0F2F1;color:#00352C;font-weight:700;font-size:13px;cursor:pointer;border:1px solid #80CBC4}.chip:hover{background:#B2DFDB}
.chip .en{color:#37474F;font-weight:600;font-size:12px}.chip .sep{color:#00897B;padding:0 5px}
.legend{position:fixed;right:18px;bottom:18px;background:#fff;border-radius:12px;padding:12px 15px;box-shadow:var(--shadow);z-index:900;font-size:12.5px;color:#1F2D33}.legend b{color:#00463B}.legend div{margin-top:6px}
.box{display:inline-block;width:15px;height:12px;border-radius:3px;border:1px solid #78909C;margin-inline-end:7px;vertical-align:-1px}
.sw{display:inline-block;width:26px;height:0;border-top:2px solid #607D8B;vertical-align:middle;margin-inline-end:7px}.sw.d{border-top-style:dashed}.sw.j{border-top:3px solid #00897B}
.hint{position:fixed;left:18px;bottom:18px;background:#fff;border-radius:10px;padding:9px 12px;box-shadow:var(--shadow);z-index:900;font-size:12px;color:#37474F}
.overlay{display:none;position:fixed;inset:0;background:#0008;z-index:2000;align-items:center;justify-content:center}.overlay.open{display:flex}
.popup{color:#1F2D33;width:600px;max-width:94vw;max-height:88vh;overflow:auto;background:#fff;border-radius:17px;box-shadow:0 20px 60px #0006;user-select:text}
.ph{position:sticky;top:0;background:#fff;border-bottom:1px solid #e5e5e5;padding:17px 20px;display:flex;align-items:flex-start;gap:12px;z-index:2}.pi{font-size:27px}.pt{font-size:18px;font-weight:850;color:#00463B;flex:1}
.close{border:0;background:#eee;color:#222;border-radius:50%;width:32px;height:32px;cursor:pointer;font-size:15px}
.pb{padding:18px 20px 22px}.pb section{margin-bottom:18px}.pb h4{font-size:12px;color:#00695C;text-transform:uppercase;letter-spacing:.6px;margin:0 0 8px;padding-bottom:5px;border-bottom:1px solid #eee}
.pb p{font-size:14px;line-height:1.75;margin:0;color:#263238}.pb code{background:#ECEFF1;color:#263238;padding:2px 6px;border-radius:5px;font-size:12.5px}.pb a{color:#0D47A1;word-break:break-all}
.message{background:#F0FAF9;color:#0F2A26;border-radius:10px;padding:11px 13px;border-inline-start:4px solid #00897B;font-size:14.5px;line-height:1.85;margin:6px 0;white-space:pre-line}
.message.ar{border-inline-start:0;border-right:4px solid #00897B}
.tag{display:inline-block;padding:5px 11px;border-radius:20px;font-size:12.5px;font-weight:700;margin:3px;cursor:default}.tag[onclick]{cursor:pointer}
.tag.blue{background:#BBDEFB;color:#0B3A75}.tag.gray{background:#E0E4E7;color:#263238}.tag.amber{background:#FFE0B2;color:#7A2600}.tag.green{background:#C8E6C9;color:#174D1A}
.nav{display:flex;align-items:center;gap:10px;margin:6px 0;font-size:13.5px}.nav .lbl{font-weight:700;color:#37474F;flex:0 0 190px}
.nav button{background:#E0F2F1;border:1px solid #80CBC4;color:#00352C;padding:5px 11px;font-size:13px;font-weight:700;border-radius:8px;cursor:pointer;font-family:inherit}.nav button:hover{background:#B2DFDB}
table.sum{border-collapse:collapse;width:100%;font-size:13.5px}table.sum td,table.sum th{border-bottom:1px solid #eee;padding:7px 5px;text-align:left;vertical-align:top}table.sum th{color:#00695C;font-size:11.5px;text-transform:uppercase}table.sum td.ar{font-weight:700}
.mini{font-size:12px;color:#37474F;margin-top:3px}
.nav.col{flex-direction:column;align-items:flex-start;gap:4px;padding:6px 0;border-bottom:1px dashed #e3e3e3}.nav.col .lbl{flex:none}
.nav .sep{color:#00897B;padding:0 5px}.nav bdi.en{font-weight:600;color:#546E7A}
</style></head><body>
<div class="top"><div class="brand"><div class="bt">__TITLE__</div><div class="bs">__SUBTITLE__</div></div>
<button id="back" onclick="back()"></button>
<select id="sel" title="Choose a view"></select>
<button onclick="zoomOut()">−</button><button id="zl">100%</button><button onclick="zoomIn()">+</button><button onclick="fit()">⤢ Fit</button></div>
<div class="vt" id="vt"></div>
<div class="wrap" id="wrap"><div class="canvas" id="canvas"><svg id="svg"></svg></div></div>
<div class="overlay" id="overlay" onclick="if(event.target===this)closePopup()"><div class="popup"><div class="ph"><div class="pi" id="pi"></div><div class="pt" id="pt"></div><button class="close" onclick="closePopup()">✕</button></div><div class="pb" id="pb"></div></div></div>
<div class="legend" id="lg"></div>
<div class="hint">Drag to pan · scroll to zoom · click a block for details · click ↪️ Jump blocks to open the child task</div>
<script>
const D=__DATA__;
const $=id=>document.getElementById(id);
const canvas=$('canvas'),wrap=$('wrap'),svg=$('svg'),sel=$('sel'),backBtn=$('back'),zl=$('zl');
let cur=null,stack=[],scale=1,tx=0,ty=0,pan=false,sx=0,sy=0,otx=0,oty=0,popId=null;
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const LEG_SEQ='<b>Legend</b><div><span class="box" style="background:#00463B"></span>Bot state start</div><div><span class="box" style="background:#0D47A1"></span>Task start</div><div><span class="box" style="background:#FFF3E0"></span>Menu</div><div><span class="box" style="background:#E0F2F1"></span>Message</div><div><span class="box" style="background:#FFF8C4"></span>Decision</div><div><span class="box" style="background:#E3F2FD"></span>Jump to task (click to open)</div><div><span class="box" style="background:#263238"></span>Transfer to queue</div><div><span class="box" style="background:#ECEFF1"></span>End / disconnect</div><div><span class="sw"></span>Path / branch</div><div><span class="sw d"></span>Path ends → falls through</div>';
const LEG_OV='<b>Legend</b><div><span class="box" style="background:#00463B"></span>Bot state</div><div><span class="box" style="background:#0D47A1"></span>Reusable task</div><div><span class="sw j"></span>Jump between tasks</div><div>Click a box to open the task.<br>Click a route to open the jump block.</div>';
sel.innerHTML='<option value="__overview__">Overview — all tasks</option>'+D.order.map(id=>`<option value="${id}">${esc(D.views[id].menu)}</option>`).join('');
sel.onchange=()=>nav(sel.value);
function clear(){canvas.querySelectorAll('.node,.group,.routes').forEach(e=>e.remove());svg.innerHTML=''}
function renderNode(n){const e=document.createElement('div');e.className='node k-'+n.k;e.id='n_'+n.id;e.style.left=n.x+'px';e.style.top=n.y+'px';
 let h=`<div class="ico">${n.icon}</div><div class="label${n.lar?' ar':''}">${esc(n.label)}</div><div class="sub${n.sar?' ar':''}">${esc(n.sub)}</div>`;
 if(n.jump){h+=`<div class="openpill">Open ${esc(D.views[n.jump].short)} ▸</div><button class="info" title="Details">i</button>`}
 e.innerHTML=h;e.onclick=ev=>{if(ev.target.closest('.info')){openPopup(n.id);return}if(n.jump)openTask(n.id);else if(n.ov)nav(n.ov);else openPopup(n.id)};canvas.appendChild(e)}
function renderGroup(g){const e=document.createElement('div');e.className='group';Object.assign(e.style,{left:g.x+'px',top:g.y+'px',width:g.w+'px',height:g.h+'px'});e.innerHTML=`<div class="gt">${esc(g.title)}</div>`;canvas.appendChild(e)}
function box(id){const e=$('n_'+id);return e&&{x:e.offsetLeft+e.offsetWidth/2,t:e.offsetTop,b:e.offsetTop+e.offsetHeight,l:e.offsetLeft,r:e.offsetLeft+e.offsetWidth,cy:e.offsetTop+e.offsetHeight/2}}
const STY={n:["#607D8B",2,"","a1"],f:["#90A4AE",1.8,"7 5","a2"],j:["#00897B",3.2,"","a3"]};
function draw(){const V=D.views[cur];canvas.querySelectorAll('.routes').forEach(e=>e.remove());
 svg.innerHTML='<defs>'+Object.values(STY).map(s=>`<marker id="${s[3]}" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto"><polygon points="0 0,9 3.5,0 7" fill="${s[0]}"/></marker>`).join('')+'</defs>';
 const inLab={};V.edges.forEach(([a,b,l,k])=>{if(l&&k==='n')inLab[b]=(inLab[b]||0)+1});const labs=[];
 V.edges.forEach(([a,b,l,k])=>{const A=box(a),B=box(b);if(!A||!B)return;const s=STY[k]||STY.n;let d;
  if(B.t>A.b+8){const m=k==='f'?B.t-40:(A.b+B.t)/2;d=`M${A.x},${A.b} C${A.x},${m} ${B.x},${m} ${B.x},${B.t}`}
  else{const o=Math.max(A.r,B.r)+70;d=`M${A.r},${A.cy} C${o},${A.cy} ${o},${B.cy} ${B.r},${B.cy}`}
  const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',d);p.setAttribute('fill','none');p.setAttribute('stroke',s[0]);p.setAttribute('stroke-width',s[1]);if(s[2])p.setAttribute('stroke-dasharray',s[2]);p.setAttribute('marker-end',`url(#${s[3]})`);svg.appendChild(p);
  if(l){let x,y;if(k==='n'&&inLab[b]===1&&B.t>A.b+8){x=B.x;y=B.t-10}else if(k==='j'&&V.kind==='overview'){x=(A.x+B.x)/2;y=(A.b+B.t)/2-8}else{x=A.x;y=A.b+18}labs.push([x,y,l,k])}});
 labs.forEach(([x,y,l,k])=>{const t=document.createElementNS('http://www.w3.org/2000/svg','text');t.setAttribute('x',x);t.setAttribute('y',y);t.setAttribute('text-anchor','middle');t.setAttribute('class','elab '+k);t.setAttribute('paint-order','stroke');t.setAttribute('stroke','#F1F5F4');t.setAttribute('stroke-width','5');t.setAttribute('stroke-linejoin','round');t.textContent=l;svg.appendChild(t)});
 const placed=[];(V.routes||[]).forEach(R=>{const A=box(R.a),B=box(R.b);if(!A||!B)return;const e=document.createElement('div');e.className='routes';
  e.innerHTML=`<h5>${esc(D.views[R.a.slice(3)].short)} → ${esc(D.views[R.b.slice(3)].short)} · ${R.routes.length} route${R.routes.length>1?'s':''}</h5>`+R.routes.map(r=>{const ar=r.segs.length&&r.segs[0].ar;return `<span class="chip${ar?' ar':''}" onclick="go('${r.node}')">`+r.segs.map(s=>`<bdi class="${s.en?'en':''}">${esc(s.t)}</bdi>`).join('<span class="sep">›</span>')+'</span>'}).join('');
  canvas.appendChild(e);const fwd=B.t>A.b+8,x=Math.max(A.r,B.r)+(fwd?30:120),h=e.offsetHeight,w=e.offsetWidth;let y=(A.cy+B.cy)/2-h/2;
  for(let i=0;i<50;i++){const hit=placed.find(r=>x<r.x+r.w+10&&x+w+10>r.x&&y<r.y+r.h+10&&y+h+10>r.y);if(!hit)break;y=hit.y+hit.h+12}
  placed.push({x,y,w,h});e.style.left=x+'px';e.style.top=y+'px'})}
function show(vid,focusId){cur=vid;const V=D.views[vid];clear();canvas.style.width=V.w+'px';canvas.style.height=V.h+'px';svg.setAttribute('width',V.w);svg.setAttribute('height',V.h);
 (V.groups||[]).forEach(renderGroup);V.nodes.forEach(renderNode);draw();requestAnimationFrame(draw);
 sel.value=vid;$('vt').textContent=V.title;$('lg').innerHTML=V.kind==='overview'?LEG_OV:LEG_SEQ;updBack();if(focusId)focusNode(focusId);else fit()}
function updBack(){if(stack.length){const s=stack[stack.length-1];backBtn.style.display='inline-block';backBtn.textContent='← Back to '+D.views[s.v].short}else backBtn.style.display='none'}
function nav(vid,nodeId){if(vid===cur&&!nodeId)return;stack.push({v:cur,n:null});show(vid,nodeId)}
function openTask(jid){const vid=D.views[D.nodeView[jid]].nodes.find(n=>n.id===jid).jump;closePopup();stack.push({v:cur,n:jid});show(vid,D.start[vid])}
function back(){const s=stack.pop();if(!s)return;closePopup();show(s.v,s.n)}
function go(id){closePopup();const v=D.nodeView[id];if(v&&v!==cur){stack.push({v:cur,n:popId});show(v,id)}else focusNode(id)}
function transform(){canvas.style.transform=`translate(${tx}px,${ty}px) scale(${scale})`;zl.textContent=Math.round(scale*100)+'%'}
function zoomAt(f,cx,cy){const ns=Math.max(.08,Math.min(2,scale*f));tx=cx-(cx-tx)*ns/scale;ty=cy-(cy-ty)*ns/scale;scale=ns;transform()}
function zoomIn(){zoomAt(1.15,wrap.clientWidth/2,wrap.clientHeight/2)}function zoomOut(){zoomAt(1/1.15,wrap.clientWidth/2,wrap.clientHeight/2)}
function fit(){const V=D.views[cur],W=wrap.clientWidth,H=wrap.clientHeight-50;scale=Math.min(W/(V.w+20),H/(V.h+20),1);tx=(W-V.w*scale)/2;ty=50+Math.max(0,(H-V.h*scale)/2);transform()}
function focusNode(id){const e=$('n_'+id);if(!e){fit();return}scale=Math.max(scale,.85);if(scale>1.2)scale=1;tx=wrap.clientWidth/2-(e.offsetLeft+e.offsetWidth/2)*scale;ty=wrap.clientHeight/2-(e.offsetTop+e.offsetHeight/2)*scale;transform();document.querySelectorAll('.node.hl').forEach(x=>x.classList.remove('hl'));e.classList.add('hl')}
function openPopup(id){const d=D.popups[id];if(!d)return;popId=id;$('pi').textContent=d.icon;$('pt').innerHTML=d.title;$('pt').className='pt'+(d.tar?' ar':'');$('pb').innerHTML=d.body;$('overlay').classList.add('open');document.querySelectorAll('.node.hl').forEach(x=>x.classList.remove('hl'));const e=$('n_'+id);if(e)e.classList.add('hl')}
function closePopup(){$('overlay').classList.remove('open')}
wrap.addEventListener('mousedown',e=>{if(e.target.closest('.node,.routes'))return;pan=true;sx=e.clientX;sy=e.clientY;otx=tx;oty=ty;wrap.classList.add('pan')});
window.addEventListener('mousemove',e=>{if(!pan)return;tx=otx+e.clientX-sx;ty=oty+e.clientY-sy;transform()});window.addEventListener('mouseup',()=>{pan=false;wrap.classList.remove('pan')});
wrap.addEventListener('wheel',e=>{e.preventDefault();const r=wrap.getBoundingClientRect();zoomAt(e.deltaY>0?.9:1.1,e.clientX-r.left,e.clientY-r.top)},{passive:false});
window.addEventListener('keydown',e=>{if(e.key==='Escape')closePopup()});window.addEventListener('resize',()=>fit());
if(document.fonts)document.fonts.ready.then(()=>draw());
show('__overview__');
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("flow")
    ap.add_argument("out")
    ap.add_argument("--title")
    a = ap.parse_args()
    import os
    data = load_flow(a.flow)
    D, title, sub = build(data, os.path.basename(a.flow), a.title)
    js = json.dumps(D, ensure_ascii=False).replace("</", "<\\/")
    out = TEMPLATE.replace("__TITLE__", esc(title)).replace("__SUBTITLE__", esc(sub)).replace("__DATA__", js)
    open(a.out, "w", encoding="utf-8").write(out)
    print("Wrote", a.out, "|", sub)


if __name__ == "__main__":
    main()
```