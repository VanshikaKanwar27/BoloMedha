"""Plot explicit answer equations with the existing bounded function renderer."""
import re

def grounded_plot(visual, question, answer):
    if not isinstance(visual, dict) or visual.get("layout") != "plot":
        # An explicit plot request can use the existing bounded parser even
        # when the model chose another presentation. This never gates answers.
        if re.search(r"\b(?:plot|graph)\b", question, re.I) and re.search(r"(?:y|[fg]\(x\))\s*=", question, re.I):
            try:
                from .maths import build_math
                return build_math(question)
            except (ValueError, TypeError, ImportError, OverflowError):
                pass
        return None
    equation = visual.get("equation")
    if not isinstance(equation, str) or len(equation) > 160:
        return None
    equation = equation.strip()
    match = re.fullmatch(r"(?:y|[fg]\(x\))\s*=\s*(.+)", equation, re.I)
    if not match:
        return None
    sources = [question, answer.get("concept", ""), *answer.get("steps", []),
               answer.get("final_answer", "")]
    found = False
    for source in sources:
        for occurrence in re.finditer(re.escape(equation), source):
            tail = source[occurrence.end():].lstrip()
            if not re.match(r"[+*/^(-]|\d|x\b|(?:sin|cos|tan)\b", tail):
                found = True
                break
    if not found:
        return None
    try:
        from .maths import parse_expression
        from .specs import VisualSpec
        expression = match.group(1).strip()
        parse_expression(expression)
        return VisualSpec.create("function", "Illustrative function plot",
            "The curve evaluates the explicit expression in the displayed window. The window is illustrative.",
            {"expressions":[expression], "domain":[-5.0, 5.0], "tangent":None, "derivative":False},
            assumptions=("The plot checks expression syntax and evaluation. The underlying model or formula is not independently verified.",))
    except (ValueError, TypeError, ImportError, OverflowError):
        return None

def show_grounded_plot(serialized):
    import streamlit as st
    from .specs import VisualSpec
    from .rendering import render_visual
    spec = VisualSpec.from_json(serialized)
    if spec.kind != "function":
        raise ValueError("Expected a function plot.")
    rendered = render_visual(spec)
    st.subheader("Visual explanation")
    st.caption(spec.caption)
    st.image(rendered.png, width="stretch")
    for note in spec.assumptions:
        st.caption(note)
    st.download_button("Download plot SVG", rendered.svg, "function_plot.svg",
                       "image/svg+xml", key="bm_grounded_plot_download")
