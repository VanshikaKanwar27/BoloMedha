"""Source-matched conceptual diagrams. Matching text does not verify its truth."""
import re
import textwrap
import xml.etree.ElementTree as ET

def validate_diagram(plan,answer):
    if not isinstance(plan,dict) or set(plan)!={"nodes","edges"}:return None
    nodes,edges=plan["nodes"],plan["edges"]
    if not isinstance(nodes,list) or not 2<=len(nodes)<=4 or not isinstance(edges,list) or len(edges)!=len(nodes)-1:return None
    source=" ".join([answer.get("concept",""),*answer.get("steps",[]),answer.get("final_answer","")])
    norm=lambda s:" ".join(s.split()).casefold()
    source=norm(source)
    if any(not isinstance(n,str) or not 2<=len(n.strip())<=36 or norm(n) not in source for n in nodes):return None
    if len(set(map(norm,nodes)))!=len(nodes):return None
    clean=[]
    for edge in edges:
        if not isinstance(edge,dict):return None
        a,b,label,quote=(edge.get(k) for k in ("from","to","relation","quote"))
        if type(a) is not int or type(b) is not int or not 0<=a<len(nodes) or not 0<=b<len(nodes) or a==b:return None
        if not isinstance(label,str) or not 1<=len(label.strip())<=30 or not isinstance(quote,str):return None
        q=norm(quote)
        if not q or q not in source or any(norm(t) not in q for t in (nodes[a],nodes[b],label)):return None
        if q.index(norm(nodes[a]))>q.index(norm(nodes[b])):return None
        clean.append(dict(from_=a,to=b,relation=label.strip()))
    chain=all(e["from_"]==i and e["to"]==i+1 for i,e in enumerate(clean))
    star=all(e["from_"]==0 and e["to"]==i+1 for i,e in enumerate(clean))
    if not (chain or star):return None
    return dict(nodes=[n.strip() for n in nodes],edges=clean,layout="chain" if chain else "star")

def render_diagram(plan):
    nodes,edges=plan["nodes"],plan["edges"]
    ns="http://www.w3.org/2000/svg";ET.register_namespace("",ns)
    def el(parent,tag,attrs):return ET.SubElement(parent,"{"+ns+"}"+tag,{k:str(v) for k,v in attrs.items()})
    width=760
    def lines(s):return textwrap.wrap(s,30) or [s]
    if plan["layout"]=="chain":
        heights=[36+20*len(lines(n)) for n in nodes]
        height=sum(heights)+70*len(edges)+32
        positions=[];y=16
        for h in heights:positions.append((180,y,400,h));y+=h+70
    else:
        heights=[36+20*len(lines(n)) for n in nodes]
        height=max(heights[0]+32,sum(heights[1:])+20*(len(nodes)-2)+32)
        positions=[(16,(height-heights[0])//2,250,heights[0])]
        y=16
        for h in heights[1:]:positions.append((480,y,264,h));y+=h+20
    root=ET.Element("{"+ns+"}svg",{"viewBox":f"0 0 {width} {height}","role":"img","aria-label":"Concept relationships from the explanation"})
    el(root,"rect",dict(width=width,height=height,fill="#f5f7fb"))
    for e in edges:
        x,y,w,h=positions[e["from_"]];xx,yy,ww,hh=positions[e["to"]]
        if plan["layout"]=="chain":a,b,c,d=x+w/2,y+h,xx+ww/2,yy
        else:a,b,c,d=x+w,y+h/2,xx,yy+hh/2
        el(root,"line",{"x1":a,"y1":b,"x2":c,"y2":d,"stroke":"#3157cf","stroke-width":2})
        el(root,"circle",{"cx":c,"cy":d,"r":4,"fill":"#3157cf"})
        text=el(root,"text",{"x":(a+c)/2,"y":(b+d)/2-7,"font-size":13,"font-family":"sans-serif","text-anchor":"middle","fill":"#23419d"})
        text.text=e["relation"]
    for n,(x,y,w,h) in zip(nodes,positions):
        el(root,"rect",{"x":x,"y":y,"width":w,"height":h,"rx":10,"fill":"white","stroke":"#3157cf","stroke-width":2})
        for i,line in enumerate(lines(n)):
            t=el(root,"text",{"x":x+w/2,"y":y+28+20*i,"font-size":16,"font-family":"sans-serif","text-anchor":"middle","fill":"#18283d"});t.text=line
    return ET.tostring(root,encoding="utf-8")

def show_diagram(plan):
    import streamlit as st
    svg=render_diagram(plan)
    st.subheader("Concept relationships")
    st.caption("Illustration of relationships stated in the answer. The source matching does not independently verify scientific claims.")
    st.image(svg.decode("utf-8"),width="stretch")
    st.download_button("Download concept diagram",svg,"concept_diagram.svg","image/svg+xml")
