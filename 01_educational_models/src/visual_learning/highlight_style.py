"""Presentation-only selection styling shared by the validated renderers."""
import numpy as np

HIGHLIGHT='#b51765'
HIGHLIGHT_FILL='#ffd1e5'
HIGHLIGHT_RGB=(.71,.09,.40)
HIGHLIGHT_REVISION='visible-highlights-20261126.1'


def style_artists(figure,artists,targets):
    """Restore original styles, then emphasize selected artists without moving data."""
    from matplotlib import patheffects as pe
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.collections import PathCollection
    from matplotlib.text import Text,Annotation
    saved=getattr(figure,'_robovaani_original_styles',None)
    if saved is None:saved={};figure._robovaani_original_styles=saved

    def remember(artist,properties):
        original=saved.setdefault(artist,{})
        for p in properties:
            if p not in original:original[p]=getattr(artist,'get_'+p)()
    for artist,properties in saved.items():
        for name,value in properties.items():getattr(artist,'set_'+name)(value)
    for key in targets:
        artist=artists[key]
        if isinstance(artist,Annotation) and artist.arrow_patch is not None:
            artist=artist.arrow_patch
        common=['path_effects','zorder']
        if isinstance(artist,Line2D):
            remember(artist,common+['color','linewidth','markersize'])
            artist.set_color(HIGHLIGHT);artist.set_linewidth(max(4.5,artist.get_linewidth()+2))
            if artist.get_marker() not in ('None','none','',None):artist.set_markersize(max(12,artist.get_markersize()+4))
            artist.set_path_effects([pe.Stroke(linewidth=11,foreground=(*HIGHLIGHT_RGB,.18)),pe.Stroke(linewidth=8,foreground='white'),pe.Normal()])
            artist.set_zorder(max(8,artist.get_zorder()))
        elif isinstance(artist,Patch):
            remember(artist,common+['edgecolor','linewidth'])
            artist.set_edgecolor(HIGHLIGHT);artist.set_linewidth(4)
            artist.set_path_effects([pe.Stroke(linewidth=10,foreground=(*HIGHLIGHT_RGB,.18)),pe.Stroke(linewidth=7,foreground='white'),pe.Normal()])
        elif isinstance(artist,PathCollection):
            remember(artist,common+['edgecolor','linewidth','sizes'])
            artist.set_edgecolor(HIGHLIGHT);artist.set_linewidth(2.5)
            artist.set_sizes(np.maximum(artist.get_sizes()*2,180))
            artist.set_path_effects([pe.Stroke(linewidth=12,foreground=(*HIGHLIGHT_RGB,.20)),pe.Stroke(linewidth=6,foreground='white'),pe.Normal()])
            artist.set_zorder(max(12,artist.get_zorder()))
        elif isinstance(artist,Text):
            # Text targets in these renderers are standalone equation species.
            # Retain glyphs and positions; only the surrounding box changes.
            if not hasattr(artist,'_robovaani_original_bbox'):
                patch=artist.get_bbox_patch()
                artist._robovaani_original_bbox=None if patch is None else dict(facecolor=patch.get_facecolor(),edgecolor=patch.get_edgecolor(),linewidth=patch.get_linewidth(),boxstyle=patch.get_boxstyle())
            artist.set_bbox(dict(facecolor=HIGHLIGHT_FILL,edgecolor=HIGHLIGHT,linewidth=3,pad=5))
    # Text boxes need an explicit restore as they are not Artist style fields.
    for key,artist in artists.items():
        if key not in targets and isinstance(artist,Text) and hasattr(artist,'_robovaani_original_bbox'):
            artist.set_bbox(artist._robovaani_original_bbox)
    if targets:
        # Thick curves must not hide existing feature markers or teaching labels.
        for key,artist in artists.items():
            if key not in targets and isinstance(artist,PathCollection):
                remember(artist,['zorder']);artist.set_zorder(max(10,artist.get_zorder()))
        for axes in figure.axes:
            for text in axes.texts:
                remember(text,['path_effects','zorder'])
                text.set_zorder(max(14,text.get_zorder()))
                text.set_path_effects([pe.Stroke(linewidth=2.5,foreground='white'),pe.Normal()])
            legend=axes.get_legend()
            if legend is not None:
                remember(legend,['zorder']);legend.set_zorder(max(15,legend.get_zorder()))
