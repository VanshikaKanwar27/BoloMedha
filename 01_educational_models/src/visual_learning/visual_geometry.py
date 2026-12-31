"""Artist IDs and measured geometry from local renderers, never image guessing."""
import math
import numpy as np


def register(artist,key):
    artist.set_gid(key)
    figure=artist.get_figure()
    if not hasattr(figure,'_robovaani_elements'):figure._robovaani_elements={}
    if key in figure._robovaani_elements:raise ValueError('Duplicate renderer element ID: '+key)
    figure._robovaani_elements[key]=artist
    return artist


def measure(figure,highlight_targets=()):
    from matplotlib.collections import PathCollection
    targets=set(highlight_targets);artists=getattr(figure,'_robovaani_elements',{})
    if targets-set(artists):raise ValueError('An interactive target is not rendered.')
    from .highlight_style import style_artists
    style_artists(figure,artists,targets)
    figure.canvas.draw();renderer=figure.canvas.get_renderer();width,height=figure.bbox.size
    regions={}
    for key,artist in artists.items():
        if isinstance(artist,PathCollection):
            points=artist.get_offset_transform().transform(artist.get_offsets());points=np.asarray(points,dtype=float)
            if points.size==0 or not np.isfinite(points).all():continue
            padding=max(6,float(np.sqrt(max(artist.get_sizes(),default=36)))*figure.dpi/144)
            x0,y0=points.min(axis=0)-padding;x1,y1=points.max(axis=0)+padding
        else:
            box=artist.get_window_extent(renderer);x0,y0,x1,y1=box.extents
            if not all(math.isfinite(float(n)) for n in (x0,y0,x1,y1)):continue
            x0-=4;y0-=4;x1+=4;y1+=4
        x0=max(0,x0);y0=max(0,y0);x1=min(width,x1);y1=min(height,y1)
        if x1>x0 and y1>y0:
            regions[key]=[float(x0*72/figure.dpi),float((height-y1)*72/figure.dpi),float((x1-x0)*72/figure.dpi),float((y1-y0)*72/figure.dpi)]
    return regions
