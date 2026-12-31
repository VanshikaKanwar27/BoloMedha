"""Bounded educational schematics and deterministic linear-search traces."""
import re
from .specs import VisualError, VisualSpec

def linear_states(values, target):
    states=[]
    for i,value in enumerate(values):
        states.append(dict(index=i,value=value,found=value==target))
        if value==target:return states
    states.append(dict(index=None,value=None,found=False))
    return states

def build_process_or_force(question):
    q=question.lower()
    if re.search(r"\bphotosynthesis\b",q):
        return VisualSpec.create("photosynthesis","Photosynthesis in a leaf",
            "A simplified plant overview. Light energy supports the conversion of water and carbon dioxide into sugars; oxygen is released.",
            {},assumptions=("Inputs and outputs are schematic. The light-dependent reactions and carbon fixation occur in different parts of chloroplasts.",))
    if re.search(r"free[ -]body|force diagram",q) and re.search(r"box|block|object",q):
        if re.search(r"incline|slope|angled|vertical|pulley|airborne|falling",q):
            raise VisualError("This force diagram supports a box on a horizontal surface with a horizontal push only.")
        direction="left" if re.search(r"push(?:ed|ing)? (?:to the |toward the )?left|leftward",q) else "right"
        return VisualSpec.create("free_body","Box on a rough horizontal surface",
            "Forces on a box pushed horizontally along a rough surface. Arrows show directions, not magnitudes.",
            dict(direction=direction),assumptions=("The box moves or tends to move in the push direction. Friction opposes that motion or tendency. No force magnitudes are assumed.",))
    return None

def draw_teaching(ax,kind,data,register):
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Ellipse
    ax.set(xlim=(0,10),ylim=(0,6));ax.axis("off")
    def box(x,y,w,h,label,key,color="#e8f0ff"):
        p=FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.05",facecolor=color,edgecolor="#3157cf",linewidth=1.8)
        ax.add_patch(p);register(p,key)
        ax.text(x+w/2,y+h/2,label,ha="center",va="center",fontsize=11)
    def arrow(a,b,label,key):
        p=FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=17,linewidth=2,color="#3157cf")
        ax.add_patch(p);register(p,key)
        if label:ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.16,label,ha="center",fontsize=9)
    if kind=="photosynthesis":
        box(.3,4.4,2.1,.85,"Sunlight","light","#fff2cf")
        box(.3,2.5,2.1,.85,"Carbon dioxide","co2")
        box(.3,.6,2.1,.85,"Water","water")
        box(3.6,2.1,2.8,1.7,"Leaf chloroplast\nphotosynthesis","chloroplast","#dcf5e6")
        box(7.6,3.5,2.1,.85,"Sugars","sugar","#dcf5e6")
        box(7.6,1.4,2.1,.85,"Oxygen","oxygen")
        arrow((2.5,4.7),(3.9,3.8),"energy","light_arrow")
        arrow((2.5,2.9),(3.5,2.9),"","co2_arrow")
        arrow((2.5,1),(3.9,2.1),"","water_arrow")
        arrow((6.5,3.3),(7.5,3.9),"","sugar_arrow")
        arrow((6.5,2.5),(7.5,1.8),"","oxygen_arrow")
        return {"inputs":["light","water","carbon dioxide"],"outputs":["sugars","oxygen"],"schematic":True}
    box(4,2.3,2,1.3,"Box","box")
    register(ax.plot([1,9],[2.15,2.15],color="#555",linewidth=3)[0],"surface")
    right=data["direction"]=="right"
    arrow((5,3.7),(5,5.2),"Normal","normal")
    arrow((5,2.2),(5,.6),"Weight","weight")
    if right:
        arrow((6.1,3),(8.5,3),"Push","push")
        arrow((3.9,2.55),(1.5,2.55),"Friction","friction")
    else:
        arrow((3.9,3),(1.5,3),"Push","push")
        arrow((6.1,2.55),(8.5,2.55),"Friction","friction")
    return {"push_direction":data["direction"],"schematic":True}
