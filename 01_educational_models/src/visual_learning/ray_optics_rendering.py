"""Local figures from validated ideal-optics geometry and shared highlighting."""
from io import BytesIO
import json
from .ray_optics import ray_data,FAMILIES
from .visual_geometry import register,measure

def render(spec,highlight_targets=()):
    import matplotlib
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.patches import FancyArrowPatch,PathPatch
    from matplotlib.path import Path
    from .rendering import RenderedVisual
    d=spec.data;g=ray_data(d);f=g['facts'];af=abs(d['focal_length']);lens='lens' in d['family']
    with matplotlib.rc_context({'text.usetex':False,'svg.fonttype':'path','svg.hashsalt':'robovaani-ray-optics-v1','font.family':'DejaVu Sans','font.size':10}):
        fig=Figure(figsize=(12,6.4),layout='constrained');FigureCanvasAgg(fig);ax=fig.subplots()
        register(ax.axhline(0,color='#69778b',lw=1),'principal_axis')
        height=max(.42*af,.26*max(abs(y) for y in g['ylim']))
        if lens:
            width=.065*af*(1 if d['family']=='convex_lens' else -1)
            if d['family']=='concave_lens':
                w=abs(width)
                outline=Path([(-w,-height),(w,-height),(-.5*w,0),(w,height),(-w,height),(.5*w,0),(-w,-height)],[Path.MOVETO,Path.LINETO,Path.CURVE3,Path.CURVE3,Path.LINETO,Path.CURVE3,Path.CURVE3])
            else:
                outline=Path([(0,-height),(width,0),(0,height),(-width,0),(0,-height)],[Path.MOVETO,Path.CURVE3,Path.CURVE3,Path.CURVE3,Path.CURVE3])
            patch=PathPatch(outline,facecolor='#d9f0f5',edgecolor='#21536d',lw=2)
            register(ax.add_patch(patch),'optic')
            register(ax.scatter([0],[0],s=27,color='#27374f',zorder=7),'optical_centre')
            ax.annotate('O',(0,0),xytext=(5,-17),textcoords='offset points',fontsize=10)
        else:
            bend=.08*af*(1 if d['family']=='concave_mirror' else -1)
            patch=PathPatch(Path([(0,-height),(bend,0),(0,height)],[Path.MOVETO,Path.CURVE3,Path.CURVE3]),facecolor='none',edgecolor='#21536d',lw=3)
            register(ax.add_patch(patch),'optic');register(ax.scatter([0],[0],s=27,color='#27374f',zorder=7),'pole')
            ax.annotate('P',(0,0),xytext=(5,-17),textcoords='offset points',fontsize=10)
        ax.text(0,height+.08*af,FAMILIES[d['family']][0],ha='center',va='bottom',fontsize=10,fontweight='bold')
        focus_positions=[(-af,'focus_left','F (left)'),(af,'focus_right','F (right)')] if lens else [(-d['focal_length'],'focus','F')]
        for x,key,label in focus_positions:
            register(ax.scatter(x,0,s=38,marker='o',color='#7d4d9c',zorder=7),key)
            ax.annotate(label,(x,0),xytext=(0,-25),textcoords='offset points',ha='center',fontsize=9)
        doubles=[(-2*af,'double_focus_left','2F (left)'),(2*af,'double_focus_right','2F (right)')] if lens else [(-2*d['focal_length'],'double_focus','C = 2F')]
        for x,key,label in doubles:
            register(ax.scatter(x,0,s=31,marker='x',color='#7d4d9c',zorder=7),key)
            ax.annotate(label,(x,0),xytext=(0,-40),textcoords='offset points',ha='center',fontsize=9)
        if f['object_x'] is not None:
            register(ax.add_patch(FancyArrowPatch((f['object_x'],0),(f['object_x'],f['object_height']),arrowstyle='-|>',mutation_scale=16,lw=2.4,color='#1a6eaf',zorder=5)),'object')
            ax.annotate('Object',(f['object_x'],f['object_height']),xytext=(-4,12),textcoords='offset points',ha='right',color='#174f78')
        else:ax.text(g['xlim'][0]+.1*af,.36*af,'Object at infinity: incoming parallel on-axis bundle',fontsize=9)
        if f['image_x'] is not None:
            if f['object_at_infinity']:
                register(ax.scatter(f['image_x'],0,s=65,color='#b13f38',zorder=8),'image')
                ax.annotate('Point-image limit',(f['image_x'],0),xytext=(10,18),textcoords='offset points',color='#97342c')
            else:
                register(ax.add_patch(FancyArrowPatch((f['image_x'],0),(f['image_x'],f['image_height']),arrowstyle='-|>',mutation_scale=16,lw=2.4,color='#b13f38',linestyle='--' if f['nature']=='virtual' else '-',zorder=6)),'image')
                ax.annotate('Virtual image' if f['nature']=='virtual' else 'Real image',(f['image_x'],f['image_height']),xytext=(7,-55 if f['image_height']<0 else 32),textcoords='offset points',color='#97342c')
        else:ax.text(.02,.95,'Image at infinity: outgoing rays are parallel\nNo finite image intersection is drawn.',transform=ax.transAxes,va='top',bbox=dict(facecolor='white',edgecolor='#d2d9e4'),fontsize=10)
        colors={'parallel':'#ca7c16','focal':'#22916b','central':'#7357ad','axis':'#7357ad','lower':'#22916b'}
        for segment in g['segments']:
            a,b=segment['a'],segment['b'];name=segment['id'].split('_')[1];virtual=segment['role']=='virtual'
            color=colors[name];line=ax.plot([a[0],b[0]],[a[1],b[1]],color=color,lw=1.9,ls='--' if virtual else '-',alpha=.8 if virtual else 1,zorder=3)[0]
            register(line,segment['id'])
            if not virtual:
                p=(a[0]+.55*(b[0]-a[0]),a[1]+.55*(b[1]-a[1]));q=(a[0]+.65*(b[0]-a[0]),a[1]+.65*(b[1]-a[1]))
                ax.annotate('',xy=q,xytext=p,arrowprops=dict(arrowstyle='->',color=color,lw=1.5))
        ax.set(xlim=g['xlim'],ylim=g['ylim'],xlabel='Spatial x coordinate (cm; optic at x=0)',ylabel='Transverse coordinate (cm)')
        ax.grid(alpha=.12);ax.spines[['top','right']].set_visible(False)
        summary=f"{f['position']} · {f['nature']} · {f['orientation']} · {f['size']}"
        if not f['object_at_infinity'] and not f['image_at_infinity']:summary+=f"\ndᵢ={f['image_distance']:.5g} cm; m={f['magnification']:.5g} (real-positive optical convention)"
        disclosure='Illustrative scale: '+', '.join(d['illustrative']).replace('_',' ')+'; not student-supplied.' if d['illustrative'] else 'Distances calculated from supplied numerical inputs.'
        fig.suptitle(spec.title+'\n'+summary,fontsize=13,fontweight='bold')
        fig.supxlabel(disclosure+'\nIdeal thin lens/paraxial mirror. Dashed lines are virtual extensions, not actual light rays.',fontsize=9)
        regions=measure(fig,highlight_targets);png,svg=BytesIO(),BytesIO()
        fig.savefig(png,format='png',dpi=140);fig.savefig(svg,format='svg',metadata={'Date':None,'Description':json.dumps(f,sort_keys=True)})
        fig.clear();return RenderedVisual(png.getvalue(),svg.getvalue(),1,f,regions)

