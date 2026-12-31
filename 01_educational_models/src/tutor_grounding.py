"""Small local lexical retriever over original source-attributed concept summaries."""
import json
import math
import re
from functools import lru_cache
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1] / "rag_resources" / "tutor_concepts_v1.json"
STOP = set("a an the is are of to in on for and or why how does do did it its that this with when what which can be by as from explain give please about".split())

def tokens(text):
    result = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOP or len(word) < 2:
            continue
        if len(word) > 5 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 5 and word.endswith("ing"):
            word = word[:-3]
        elif len(word) > 4 and word.endswith("s"):
            word = word[:-1]
        if len(word) > 4 and word.endswith("e"):
            word = word[:-1]
        result.append(word)
    return result

@lru_cache(maxsize=1)
def corpus():
    rows = json.loads(CORPUS.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not all(
        isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k]
        for k in ("id", "title", "text", "source", "url", "review"))
        and r["url"].startswith("https://") for r in rows):
        raise ValueError("Invalid local concept collection.")
    return rows

def retrieve_concepts(question, conversation=(), limit=2):
    rows = corpus()
    query = set(tokens(question))
    if conversation:
        last = conversation[-1]
        if isinstance(last, dict):
            query.update(tokens(str(last.get("question", "")))[:30])
    if not query:
        return []
    docs = [tokens(r["title"] + " " + r["title"] + " " + r["text"]) for r in rows]
    n = len(docs)
    df = {term: sum(term in set(doc) for doc in docs) for term in query}
    avg = sum(map(len, docs)) / max(1, n)
    ranked = []
    for row, doc in zip(rows, docs):
        matched = query.intersection(doc)
        title = set(tokens(row["title"]))
        if len(matched) < 2 and not (len(matched) == 1 and next(iter(matched)) in title
                and len(next(iter(matched))) >= 6 and df[next(iter(matched))] == 1):
            continue
        score = 0.0
        for term in matched:
            tf = doc.count(term)
            idf = math.log(1 + (n - df[term] + .5) / (df[term] + .5))
            score += idf * tf * 2.2 / (tf + 1.2 * (.25 + .75 * len(doc) / avg))
        ranked.append((score, row))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    if not ranked:
        return []
    return [dict(row, score=round(score, 4), citation_id="S" + str(i+1))
            for i, (score, row) in enumerate(ranked[:limit])
            if score >= ranked[0][0] * .7]

def citation_check(text, concepts, evidence=None):
    allowed = {c["citation_id"] for c in concepts}
    if evidence:
        allowed.update(c["citation_id"] for c in evidence.get("evidence", []))
    found = set(re.findall(r"\[([SR]\d+)\]", text))
    issues = []
    if found - allowed:
        issues.append({"kind": "unknown citation", "valid": False, "ids": sorted(found-allowed)})
    allowed_urls = {c["url"] for c in concepts}
    urls = {u.rstrip(".,;:)") for u in re.findall(r"https?://[^\s<>\]]+", text)}
    if urls - allowed_urls:
        issues.append({"kind": "unprovided URL", "valid": False})
    return issues


def show_tutor_grounding(answer):
    import streamlit as st
    grounding = answer.get("grounding", {})
    if not grounding or grounding.get("status") == "selected_sources":
        return
    sources = grounding.get("sources", [])
    if not sources:
        st.caption("No matching local source summary was available. The answer has no local source verification.")
        return
    with st.expander("Local reference material"):
        st.caption("Retrieved summaries provide context. Citation membership does not verify every claim.")
        for source in sources:
            st.markdown("**" + source["citation_id"] + " · " + source["title"] + "**")
            st.write(source["text"])
            st.markdown("[" + source["source"] + "](" + source["url"] + ")")
            st.caption("Source-checked summary. Educator review pending." +
                       (" Cited in the answer." if source.get("cited") else " Retrieved as background."))


def remove_unprovided_references(text, concepts, evidence=None):
    allowed={c["citation_id"] for c in concepts}
    if evidence:
        allowed.update(c["citation_id"] for c in evidence.get("evidence", []))
    text=re.sub(r"\[([SR]\d+)\]", lambda m: m[0] if m[1] in allowed else "", text)
    # Generated URLs are never required for citations. Source links are displayed separately.
    text=re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", text)
    return re.sub(r"https?://[^\s<>\]]+", "", text)
