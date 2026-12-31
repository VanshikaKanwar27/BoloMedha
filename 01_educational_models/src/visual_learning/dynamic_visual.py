"""Grounded, non-interactive diagrams built from excerpts of the displayed answer."""
import re
import textwrap
import xml.etree.ElementTree as ET

LAYOUTS = {"concept_map", "process", "comparison"}

def _normalize(text):
    return " ".join(text.split())

def validate_plan(plan, answer):
    if not isinstance(plan, dict) or plan.get("layout") not in LAYOUTS:
        return None
    excerpts = plan.get("excerpts")
    if not isinstance(excerpts, list) or not 2 <= len(excerpts) <= 5:
        return None
    source = _normalize(" ".join([answer.get("concept", ""), *answer.get("steps", []),
                                  answer.get("final_answer", "")]))
    clean = []
    for excerpt in excerpts:
        if not isinstance(excerpt, str):
            return None
        excerpt = _normalize(excerpt)
        if not 3 <= len(excerpt) <= 160 or excerpt not in source or excerpt in clean:
            return None
        clean.append(excerpt)
    return {"layout": plan["layout"], "excerpts": clean}


def plan_from_answer(answer):
    """Build a conservative visual from displayed text when a model plan is invalid."""
    parts = [answer.get("concept", ""), *answer.get("steps", []), answer.get("final_answer", "")]
    excerpts = []
    for part in parts:
        if not isinstance(part, str):
            continue
        text = _normalize(part)
        if len(text) > 160:
            sentence = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
            text = sentence if len(sentence) <= 160 else text[:160].rsplit(" ", 1)[0]
        if len(text) >= 3 and text not in excerpts:
            excerpts.append(text)
    # Discourse markers in the generated explanation guide presentation only.
    # They never determine whether a question receives an answer.
    joined = " ".join(parts)
    layout = "concept_map"
    if re.search(r"\b(?:whereas|in contrast|on the other hand|compared (?:with|to))\b", joined, re.I):
        layout = "comparison"
    elif re.search(r"\b(?:first|initially)\b", joined, re.I) and re.search(r"\b(?:then|finally|next)\b", joined, re.I):
        layout = "process"
    return validate_plan({"layout":layout, "excerpts":excerpts[:5]}, answer)

def requested_layout(question, answer, plan):
    """Honor an explicit presentation request without gating answer generation."""
    if not plan:
        return plan
    if re.search(r"\b(?:compare|comparison|differences between|versus)\b", question, re.I):
        return dict(plan, layout="comparison")
    if re.search(r"\b(?:stages|steps|step.by.step|process)\b", question, re.I):
        steps = [s for s in answer.get("steps", []) if isinstance(s, str) and s.strip()]
        excerpts = list(dict.fromkeys(_normalize(s)[:160].strip() for s in steps))[:5]
        candidate = validate_plan({"layout":"process", "excerpts":excerpts}, answer)
        return candidate or dict(plan, layout="process")
    return plan

def _concept_map(excerpts):
    """Connect answer excerpts to their shared first idea without inferred edges."""
    width, margin, left, right = 900, 24, 300, 440
    def lines_for(text, width):
        return textwrap.wrap(text, width=max(12, (width-32)//10), break_long_words=True)
    root_lines = lines_for(excerpts[0], left)
    branches = [lines_for(e, right) for e in excerpts[1:]]
    heights = [52+22*len(lines) for lines in branches]
    total = sum(heights)+24*(len(heights)-1)
    root_h = 52+22*len(root_lines)
    height = max(total, root_h)+2*margin
    root = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg",
        "viewBox":f"0 0 {width} {height}", "role":"img", "aria-label":"Concept map of answer excerpts"})
    ET.SubElement(root,"rect",{"width":str(width),"height":str(height),"fill":"#f5f7fb"})
    def card(x,y,w,h,lines,title):
        ET.SubElement(root,"rect",{"x":str(x),"y":str(y),"width":str(w),"height":str(h),
            "rx":"12","fill":"white","stroke":"#3157cf","stroke-width":"2"})
        label=ET.SubElement(root,"text",{"x":str(x+16),"y":str(y+26),"font-family":"sans-serif",
            "font-size":"17","font-weight":"bold","fill":"#23419d"})
        label.text=title
        for j,line in enumerate(lines):
            text=ET.SubElement(root,"text",{"x":str(x+16),"y":str(y+49+22*j),
                "font-family":"monospace","font-size":"15","fill":"#18283d"})
            text.text=line
    root_y=(height-root_h)//2
    y=(height-total)//2
    centers=[]
    for h in heights:
        centers.append(y+h//2)
        y+=h+24
    bus=390
    center=root_y+root_h//2
    def line(x1,y1,x2,y2):
        ET.SubElement(root,"line",{"x1":str(x1),"y1":str(y1),"x2":str(x2),"y2":str(y2),
            "stroke":"#64748b","stroke-width":"2"})
    line(margin+left,center,bus,center)
    line(bus,min(centers+[center]),bus,max(centers+[center]))
    for cy in centers: line(bus,cy,430,cy)
    card(margin,root_y,left,root_h,root_lines,"Key idea")
    y=(height-total)//2
    for i,(h,lines) in enumerate(zip(heights,branches),1):
        card(430,y,right,h,lines,"Related excerpt "+str(i))
        y+=h+24
    return ET.tostring(root,encoding="utf-8")

def render_dynamic_visual(plan):
    layout, excerpts = plan["layout"], plan["excerpts"]
    if layout not in LAYOUTS or not 2 <= len(excerpts) <= 5:
        raise ValueError("Invalid visual plan.")
    if layout == "concept_map":
        return _concept_map(excerpts)
    width, margin, gap = 800, 24, 24
    columns = 1 if layout == "process" else 2
    card_width = (width - 2*margin - (columns-1)*gap)//columns
    cards = []
    y = margin
    for start in range(0, len(excerpts), columns):
        row = excerpts[start:start+columns]
        wrapped = [textwrap.wrap(s, width=max(12, (card_width-36)//10),
                                 break_long_words=True) for s in row]
        height = 52 + 22*max(map(len, wrapped))
        for col, lines in enumerate(wrapped):
            cards.append((margin+col*(card_width+gap), y, height, lines))
        y += height + gap
    height = y-gap+margin
    root = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg",
        "viewBox":f"0 0 {width} {height}", "role":"img", "aria-label":layout.replace("_", " ")})
    ET.SubElement(root, "rect", {"width":str(width), "height":str(height), "fill":"#f5f7fb"})
    for i,(x, top, h, lines) in enumerate(cards):
        if not (0 <= x and x+card_width <= width and 0 <= top and top+h <= height):
            raise ValueError("Invalid card geometry.")
        if layout == "process" and i:
            ET.SubElement(root,"line",{"x1":str(width//2),"x2":str(width//2),
                "y1":str(top-gap),"y2":str(top),"stroke":"#64748b","stroke-width":"2"})
        ET.SubElement(root,"rect",{"x":str(x),"y":str(top),"width":str(card_width),
            "height":str(h),"rx":"12","fill":"white","stroke":"#3157cf","stroke-width":"2"})
        label = ET.SubElement(root,"text",{"x":str(x+16),"y":str(top+26),
            "font-family":"sans-serif","font-size":"17","font-weight":"bold","fill":"#23419d"})
        label.text = ("Step " if layout == "process" else "Idea " if layout == "concept_map" else "Comparison item ") + str(i+1)
        for j,line in enumerate(lines):
            element=ET.SubElement(root,"text",{"x":str(x+16),"y":str(top+49+22*j),
                "font-family":"monospace","font-size":"15","fill":"#18283d"})
            element.text=line
    return ET.tostring(root, encoding="utf-8")

def show_dynamic_visual(plan):
    import streamlit as st
    svg = render_dynamic_visual(plan)
    st.subheader("Visual explanation")
    st.caption("Illustration of excerpts from the answer. Layout indicates reading or grouping, not a validated scientific relationship.")
    st.image(svg.decode("utf-8"), width="stretch")
    with st.expander("Diagram text"):
        for excerpt in plan["excerpts"]:
            st.write(excerpt)
    st.download_button("Download explanation diagram", svg, "learning_visual.svg",
                       "image/svg+xml", key="dynamic_learning_visual_download")
