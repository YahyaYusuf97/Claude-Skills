"""
Walk one top-level sequence item (a "Task" or "BotState") of an i3Digital
bot flow and build the nodes/edges/popupData structures the HTML template
in assets/template.html expects.

Usage (as a library):
    from flow_codec import load_flow
    from extract_flow_graph import build_graph, list_sequences

    data, fmt = load_flow("MyFlow.i3DigitalBotFlow")
    for name in list_sequences(data):
        print(name)
    graph = build_graph(data, "Change_Worker")
    # graph == {"title":..., "nodes":[...], "edges":[...], "popupData":{...}}
"""

# __type -> (css class, icon). Extend this as you encounter new action types.
TYPE_STYLE = {
    "CommunicateAction": ("action", "💬"),
    "WaitForInputAction": ("welcome", "⌨️"),
    "DecisionAction": ("decision", "◆"),
    "ConditionAction": ("decision", "◆"),
    "DigitalMenuAction": ("decision", "📋"),
    "SetVariableAction": ("context", "🧩"),
    "DataAction": ("context", "🧩"),
    "RestAction": ("ai", "🔌"),
    "WebServiceAction": ("ai", "🔌"),
    "TransferAction": ("handoff", "👨‍💼"),
    "TransferToAgentAction": ("handoff", "👨‍💼"),
    "DisconnectAction": ("success", "⏹"),
    "GoToSequenceAction": ("warning", "↪️"),
    "Task": ("start", "🚦"),
    "BotState": ("start", "🚦"),
}
DEFAULT_STYLE = ("general", "⚙️")

# Special terminal outputIds that never have a nextActionId.
TERMINAL_OUTPUTS = {"__MAX_NO_INPUTS__", "__MAX_NO_MATCHES__"}


def list_sequences(data):
    """Names of every top-level sequence (Task/BotState) in the flow."""
    return [item.get("name") for item in data.get("flowSequenceItemList", [])]


def _find_sequence(data, name):
    for item in data.get("flowSequenceItemList", []):
        if item.get("name") == name:
            return item
    raise KeyError(
        "No sequence named %r. Available: %s" % (name, list_sequences(data))
    )


def _collect_lit_strings(node, out, seen_texts):
    """Recursively pull every non-empty lit.text of type str/com out of a
    nested config/operand tree, in document order, deduped."""
    if isinstance(node, dict):
        lit = node.get("lit")
        if isinstance(lit, dict) and lit.get("type") in ("str",):
            t = lit.get("text", "")
            if t and t not in seen_texts:
                seen_texts.add(t)
                out.append(t)
        for v in node.values():
            _collect_lit_strings(v, out, seen_texts)
    elif isinstance(node, list):
        for v in node:
            _collect_lit_strings(v, out, seen_texts)


def extract_texts(action):
    out, seen = [], set()
    _collect_lit_strings(action, out, seen)
    return out


def _style_for(action):
    return TYPE_STYLE.get(action.get("__type"), DEFAULT_STYLE)


def _short_label(action):
    name = action.get("name") or action.get("__type") or "Action"
    return name


def _popup_for(action):
    atype = action.get("__type", "Action")
    texts = extract_texts(action)
    body_parts = ['<section><h4>Action type</h4><p>%s</p></section>' % atype]
    if texts:
        items = "".join(
            '<div class="message">%s</div>' % t.replace("<", "&lt;") for t in texts[:8]
        )
        body_parts.append('<section><h4>Content</h4>%s</section>' % items)
    paths = action.get("paths") or []
    if paths:
        tags = "".join(
            '<span class="tag blue">%s</span>' % p.get("label", "")
            for p in paths
            if p.get("label")
        )
        if tags:
            body_parts.append("<section><h4>Branches</h4>%s</section>" % tags)
    icon = _style_for(action)[1]
    return {
        "icon": icon,
        "title": _short_label(action),
        "body": "".join(body_parts),
    }


def build_graph(data, sequence_name):
    seq = _find_sequence(data, sequence_name)
    by_id = {a["id"]: a for a in seq.get("actionList", [])}

    nodes = []
    edges = []
    popup_data = {}
    seen_ids = set()

    def visit(action_id):
        if action_id in seen_ids or action_id not in by_id:
            return
        seen_ids.add(action_id)
        action = by_id[action_id]
        cls, icon = _style_for(action)
        texts = extract_texts(action)
        sub = (texts[0][:70] + "…") if texts and len(texts[0]) > 70 else (texts[0] if texts else "")
        nodes.append(
            {
                "id": action_id,
                "cls": cls,
                "label": _short_label(action),
                "sub": sub,
                "icon": icon,
            }
        )
        popup_data[action_id] = _popup_for(action)

        nxt = action.get("nextAction")
        if nxt:
            edges.append([action_id, nxt, ""])
            visit(nxt)

        for p in action.get("paths", []):
            target = p.get("nextActionId")
            label = p.get("label", "")
            if target:
                edges.append([action_id, target, label])
                visit(target)
            elif p.get("outputId") not in TERMINAL_OUTPUTS and label:
                # Dead-end branch with no next action but a real label
                # (e.g. disabled/unreachable) -- note it on the source node
                # instead of fabricating a node.
                pass

    visit(seq["startAction"])

    return {
        "title": seq.get("name", sequence_name),
        "nodes": nodes,
        "edges": edges,
        "popupData": popup_data,
    }
