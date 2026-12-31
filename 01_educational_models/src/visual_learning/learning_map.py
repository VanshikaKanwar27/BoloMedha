"""Text-grounded reading diagrams, independent of scientific visual templates."""
from dataclasses import dataclass
import textwrap
import xml.etree.ElementTree as ET


@dataclass(frozen=True)
class LearningNode:
    label: str
    text: str


def learning_nodes(question, answer):
    """Keep the explanation's wording and order. Edges indicate reading order."""
    nodes = []
    def add(label, value):
        if isinstance(value, str) and value.strip():
            nodes.append(LearningNode(label, value.strip()))
    add("Question", question)
    add("Key idea", answer.get("concept"))
    steps = answer.get("steps", [])
    if isinstance(steps, (list, tuple)):
        for index, step in enumerate(steps, 1):
            add(f"Step {index}", step)
    add("Result", answer.get("final_answer"))
    return tuple(nodes)


def render_learning_map(nodes):
    """Render bounded text cards. Geometry is for layout only, never highlighting."""
    if not nodes:
        raise ValueError("No explanation text to display.")
    ns = "http://www.w3.org/2000/svg"
    def tag(name):
        return name
    width, margin, gap, line_height = 760, 24, 30, 23
    cards = []
    y = margin
    for node in nodes:
        # Full text is also available in the adjacent accessible text view.
        lines = textwrap.wrap(" ".join(node.text.split()), width=62,
                              break_long_words=True, break_on_hyphens=False) or [""]
        if len(lines) > 5:
            lines = lines[:5]
            lines[-1] = lines[-1].rstrip() + " ..."
        height = 54 + line_height * len(lines)
        cards.append((y, height, node.label, lines))
        y += height + gap
    height = y - gap + margin
    root = ET.Element(tag("svg"), {"xmlns": ns, "viewBox": f"0 0 {width} {height}",
                                    "role": "img", "aria-label": "Explanation reading sequence"})
    ET.SubElement(root, tag("rect"), {"width": str(width), "height": str(height), "fill": "#f5f7fb"})
    for index, (top, h, label, lines) in enumerate(cards):
        if not (0 <= top and top + h <= height and width > 2 * margin):
            raise ValueError("Invalid card geometry.")
        if index:
            ET.SubElement(root, tag("line"), {"x1": str(width//2), "x2": str(width//2),
                "y1": str(top-gap), "y2": str(top), "stroke": "#64748b", "stroke-width": "2"})
        ET.SubElement(root, tag("rect"), {"x": str(margin), "y": str(top),
            "width": str(width-2*margin), "height": str(h), "rx": "12",
            "fill": "#ffffff", "stroke": "#3157cf", "stroke-width": "2"})
        title = ET.SubElement(root, tag("text"), {"x": "42", "y": str(top+27),
            "font-family": "sans-serif", "font-size": "18", "font-weight": "bold", "fill": "#23419d"})
        title.text = label
        for i, line in enumerate(lines):
            text = ET.SubElement(root, tag("text"), {"x": "42", "y": str(top+53+i*line_height),
                "font-family": "monospace", "font-size": "15", "fill": "#18283d"})
            text.text = line
    return ET.tostring(root, encoding="utf-8")


def show_learning_map(question, answer):
    import streamlit as st
    if answer.get("status") != "ok":
        return
    nodes = learning_nodes(question, answer)
    if not nodes:
        return
    svg = render_learning_map(nodes)
    st.subheader("Visual explanation")
    st.caption("Explanation reading sequence. Connections show reading order, not validated scientific relationships or calculations.")
    st.image(svg.decode("utf-8"), width="stretch")
    with st.expander("Full text of the learning diagram"):
        for node in nodes:
            st.markdown("**" + node.label + "**")
            st.write(node.text)
    st.download_button("Download explanation diagram", svg, "learning_sequence.svg",
                       "image/svg+xml", key="learning_sequence_download")
