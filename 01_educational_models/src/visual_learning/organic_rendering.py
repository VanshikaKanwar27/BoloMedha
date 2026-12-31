"""RDKit molecular panels and local PNG/vector-SVG reaction composition."""
from io import BytesIO
import xml.etree.ElementTree as ET
from .organic import MOLECULES,molecule,molecule_facts,reaction_facts,toolkit
from .highlight_style import HIGHLIGHT,HIGHLIGHT_RGB

NS='http://www.w3.org/2000/svg'


def panel(key,width=260,height=260,*,selected_atoms=(),selected_bonds=(),geometry=False):
    Chem=toolkit()
    from rdkit.Chem import rdDepictor
    from rdkit.Chem.Draw import rdMolDraw2D
    facts=molecule_facts(key);mol=Chem.AddHs(molecule(key));rdDepictor.Compute2DCoords(mol)
    atoms=set(i for group in facts['groups'].values() for i in group)
    atoms.update(a.GetIdx() for i in list(atoms) for a in mol.GetAtomWithIdx(i).GetNeighbors() if a.GetAtomicNum()==1)
    bonds=[b.GetIdx() for b in mol.GetBonds() if b.GetBeginAtomIdx() in atoms and b.GetEndAtomIdx() in atoms]
    legend=f"{facts['name']} | {facts['formula']}\n"+(', '.join(facts['groups']) if facts['groups'] else 'No highlighted functional group')
    selected_atoms=set(selected_atoms);selected_bonds=set(selected_bonds)
    if any(i<0 or i>=mol.GetNumAtoms() for i in selected_atoms) or any(i<0 or i>=mol.GetNumBonds() for i in selected_bonds):
        raise ValueError('Unknown molecular highlight target.')
    if geometry:
        for atom in mol.GetAtoms():atom.SetProp('atomNote',str(atom.GetIdx()+1))
    outputs=[];regions={}
    for drawer in (rdMolDraw2D.MolDraw2DCairo(width,height),rdMolDraw2D.MolDraw2DSVG(width,height)):
        drawer.drawOptions().legendFontSize=15
        drawer.drawOptions().addAtomIndices=False
        for atom in mol.GetAtoms():
            if atom.GetAtomicNum()==6: drawer.drawOptions().atomLabels[atom.GetIdx()]='C'
        if selected_bonds:drawer.drawOptions().highlightBondWidthMultiplier=18
        drawer.DrawMolecule(mol,legend=legend,highlightAtoms=sorted(atoms|selected_atoms),highlightBonds=sorted(set(bonds)|selected_bonds),
            highlightAtomColors={i:(1.0,.66,.81) for i in selected_atoms},highlightBondColors={i:(1.0,.55,.75) for i in selected_bonds},
            highlightAtomRadii={i:.42 for i in selected_atoms})
        # Outline actual RDKit atom positions; keep atom labels and bond orders.
        from rdkit.Geometry import Point2D
        drawer.SetFillPolys(False)
        for i in sorted(selected_atoms):
            point=drawer.GetDrawCoords(i)
            for colour,line_width,radius in [((1.,1.,1.),7,16),(HIGHLIGHT_RGB,3,16)]:
                drawer.SetColour(colour);drawer.SetLineWidth(line_width)
                drawer.DrawEllipse(Point2D(point.x-radius,point.y-radius),Point2D(point.x+radius,point.y+radius),rawCoords=True)
        if geometry:
            points={i:drawer.GetDrawCoords(i) for i in range(mol.GetNumAtoms())}
            for i,p in points.items():regions['atom_'+str(i)]=[max(0,p.x-12),max(0,p.y-12),24,24]
            for b in mol.GetBonds():
                a,c=points[b.GetBeginAtomIdx()],points[b.GetEndAtomIdx()]
                regions['bond_'+str(b.GetIdx())]=[max(0,min(a.x,c.x)-6),max(0,min(a.y,c.y)-6),abs(a.x-c.x)+12,abs(a.y-c.y)+12]
        drawer.FinishDrawing();outputs.append(drawer.GetDrawingText())
    return (outputs[0],outputs[1],facts,regions) if geometry else (outputs[0],outputs[1],facts)


def render(spec,*,highlight_targets=()):
    from PIL import Image,ImageDraw
    from .rendering import RenderedVisual
    reaction=spec.kind=='organic_reaction'
    facts=reaction_facts(spec.data['reaction']) if reaction else dict(molecules=[molecule_facts(k) for k in spec.data['molecules']])
    keys=facts['reactants']+facts['products'] if reaction else spec.data['molecules']
    width_panel=260;gap=65 if reaction else 12;top=55 if reaction else 15
    width=len(keys)*width_panel+max(0,len(keys)-1)*gap;height=top+270
    canvas=Image.new('RGB',(width,height),'white');draw=ImageDraw.Draw(canvas)
    root=ET.Element('svg',xmlns=NS,width=str(width),height=str(height),viewBox=f'0 0 {width} {height}')
    ET.SubElement(root,'rect',width='100%',height='100%',fill='white')
    def text(x,y,label,size=16):
        # Only catalogue-derived labels enter these outputs.
        draw.text((x,y),label,fill='#27354d',anchor='mm',font_size=size)
        t=ET.SubElement(root,'text',x=str(x),y=str(y),fill='#27354d',attrib={'text-anchor':'middle','dominant-baseline':'middle','font-family':'sans-serif','font-size':str(size)})
        t.text=label
    regions={};selected=set(highlight_targets)
    def arrow(x,y,reverse=False):
        active='reaction_arrow' in selected
        colour=HIGHLIGHT if active else '#3157cf'
        stroke=5 if active else 3
        end=x+45
        draw.line((x,y,end,y),fill=colour,width=stroke)
        draw.polygon([(end,y),(end-8,y-4),(end-8,y+4)],fill=colour)
        ET.SubElement(root,'path',d=f'M{x},{y}H{end} M{end-8},{y-4}L{end},{y}L{end-8},{y+4}',fill='none',stroke=colour,attrib={'stroke-width':str(stroke)})
        regions['reaction_arrow']=[x-2,y-8,49,28]
        if reverse:
            draw.line((x,y+10,end,y+10),fill=colour,width=stroke)
            draw.polygon([(x,y+10),(x+8,y+6),(x+8,y+14)],fill=colour)
            ET.SubElement(root,'path',d=f'M{end},{y+10}H{x} M{x+8},{y+6}L{x},{y+10}L{x+8},{y+14}',fill='none',stroke=colour,attrib={'stroke-width':str(stroke)})
    if reaction:
        text(width/2,24,facts['conditions']);regions['conditions']=[2,4,width-4,40]
        if 'conditions' in selected:
            draw.rectangle((2,4,width-2,44),outline=HIGHLIGHT,width=5)
            ET.SubElement(root,'rect',x='2',y='4',width=str(width-4),height='40',fill='none',stroke=HIGHLIGHT,attrib={'stroke-width':'5'})
    for i,key in enumerate(keys):
        prefix='mol_'+str(i)
        from .organic import toolkit,molecule
        mol=toolkit().AddHs(molecule(key))
        atoms=[j for j in range(mol.GetNumAtoms()) if prefix in selected or prefix+'_atom_'+str(j) in selected]
        bonds=[j for j in range(mol.GetNumBonds()) if prefix in selected or prefix+'_bond_'+str(j) in selected]
        png,svg,_,local_regions=panel(key,selected_atoms=atoms,selected_bonds=bonds,geometry=True)
        x=i*(width_panel+gap)
        canvas.paste(Image.open(BytesIO(png)),(x,top))
        child=ET.fromstring(svg);child.set('x',str(x));child.set('y',str(top));root.append(child)
        regions[prefix]=[x,top,width_panel,260]
        for name,(rx,ry,rw,rh) in local_regions.items():regions[prefix+'_'+name]=[x+rx,top+ry,rw,rh]
        if prefix in selected:
            draw.rectangle((x+2,top+2,x+width_panel-3,top+257),outline=HIGHLIGHT,width=5)
            ET.SubElement(root,'rect',x=str(x+2),y=str(top+2),width=str(width_panel-5),height='255',fill='none',stroke=HIGHLIGHT,attrib={'stroke-width':'5'})
        if i<len(keys)-1 and reaction:
            if i==len(facts['reactants'])-1: arrow(x+width_panel+10,top+115,facts['reversible'])
            else: text(x+width_panel+gap/2,top+115,'+',24)
    output=BytesIO();canvas.save(output,format='PNG')
    if selected-set(regions):raise ValueError('Unknown chemistry renderer target.')
    return RenderedVisual(output.getvalue(),ET.tostring(root,encoding='utf-8'),1,facts,regions)
