"""Actual bounded algorithms; no execution of submitted code."""
import ast
import re
from .specs import VisualSpec, VisualError, vector, number
from .maths import NUM


def sort_states(values,algorithm,descending=False):
    a=vector(values,16)[:]
    if algorithm not in ('bubble','selection') or type(descending) is not bool: raise VisualError('Unsupported sort.')
    states=[a[:]]
    after=lambda x,y:x<y if descending else x>y
    for i in range(len(a)-1):
        if algorithm=='bubble':
            for j in range(len(a)-i-1):
                if after(a[j],a[j+1]): a[j],a[j+1]=a[j+1],a[j]
        else:
            best=i
            for j in range(i+1,len(a)):
                if after(a[best],a[j]): best=j
            a[i],a[best]=a[best],a[i]
        states.append(a[:])
    return states


def search_states(values,target):
    values=vector(values,16); number(target)
    if values!=sorted(values): raise VisualError('Binary search requires ascending sorted data.')
    lo,hi=0,len(values)-1; states=[]
    while lo<=hi:
        mid=(lo+hi)//2
        state=dict(lo=lo,hi=hi,mid=mid,value=values[mid],found=values[mid]==target)
        states.append(state)
        if state['found']: return states
        if values[mid]<target: lo=mid+1
        else: hi=mid-1
    states.append(dict(lo=lo,hi=hi,mid=None,value=None,found=False))
    return states


def build_algorithm(question):
    kinds=[kind for kind,pattern in [('binary_search',r'binary\s*search'),('selection',r'selection\s*sort'),('bubble',r'bubble\s*sort')] if re.search(pattern,question,re.I)]
    if len(kinds)!=1: raise VisualError('Request one sorting or searching algorithm at a time.')
    algorithm='binary_search' if re.search(r'binary\s*search',question,re.I) else 'selection' if re.search(r'selection\s*sort',question,re.I) else 'bubble'
    descending=bool(re.search(r'descending|decreasing',question,re.I))
    if algorithm=='binary_search' and descending: raise VisualError('This binary-search implementation supports ascending sorted input only.')
    if re.search(r'flow\s*chart',question,re.I):
        return VisualSpec.create('flowchart',algorithm.replace('_',' ').title()+' flowchart',
            'A fixed control-flow template matching the implemented bounded algorithm; it is not generated executable code.',
            dict(algorithm=algorithm,descending=descending),assumptions=('Bubble sort uses left-to-right comparisons and n−1 passes without early exit.',) if algorithm=='bubble' else ())
    if re.search(r'right.to.left|recursive|custom comparator',question,re.I): raise VisualError('Only the standard left-to-right iterative algorithms are supported.')
    arrays=re.findall(r'\[[^\[\]]*\]',question)
    if len(arrays)!=1 or question.count('[')!=1 or question.count(']')!=1:
        raise VisualError('Supply exactly one numeric array in square brackets (maximum 16 entries).')
    if len(arrays[0])>500: raise VisualError('Numeric array is too large.')
    try: values=ast.literal_eval(arrays[0])
    except (ValueError,SyntaxError) as exc: raise VisualError('Invalid numeric array.') from exc
    if algorithm=='binary_search':
        target=re.search(r'(?:target\s*(?:=|:)?|search for|find)\s*('+NUM+r')\b',question,re.I)
        if not target: raise VisualError('Give an explicit search target, e.g. target=8.')
        return VisualSpec.create('binary_search','Binary search trace','Each frame shows the actual candidate interval and midpoint comparison; indices are zero-based.',
            dict(values=values,target=float(target[1])),assumptions=('Ascending sorted input; duplicates may return any matching midpoint, not necessarily the first occurrence.',))
    return VisualSpec.create('sorting',algorithm.capitalize()+' sort: pass-by-pass',
        'States are computed by executing the selected deterministic algorithm. Move the frame slider to inspect every full pass.',
        dict(algorithm=algorithm,values=values,descending=descending),
        assumptions=('All n−1 full passes are retained, including unchanged passes; comparisons run left-to-right.',))
