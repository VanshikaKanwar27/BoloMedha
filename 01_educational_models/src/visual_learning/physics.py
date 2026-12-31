"""Explicit SI inputs and ideal DC/motion calculations, independent of routing."""
import ast
import math
import re
from .specs import VisualError, VisualSpec, number
from .maths import NUM


def circuit_values(data):
    topology=data.get('topology'); resistors=data.get('resistors'); voltage=data.get('voltage')
    if topology not in ('series','parallel') or not isinstance(resistors,list) or not 2<=len(resistors)<=6:
        raise VisualError('Only 2–6 ideal resistors in one series or parallel group are supported.')
    for r in resistors: number(r,1e-6,1e8)
    if voltage is not None: number(voltage,0,1e6)
    equivalent=sum(resistors) if topology=='series' else 1/sum(1/r for r in resistors)
    current=None if voltage is None else voltage/equivalent
    branches=None if voltage is None else [current]*len(resistors) if topology=='series' else [voltage/r for r in resistors]
    drops=None if voltage is None else [current*r for r in resistors] if topology=='series' else [voltage]*len(resistors)
    if not all(math.isfinite(v) for v in [equivalent,* (branches or []),* (drops or [])]): raise VisualError('Circuit calculation is outside supported limits.')
    return dict(equivalent_resistance=equivalent,total_current=current,currents=branches,voltage_drops=drops,
                edges=[(f'n{i}',f'n{i+1}') for i in range(len(resistors))] if topology=='series' else [('A','B')]*len(resistors))


def resistor_values(question):
    entries=re.findall(r'(?<![\w.])('+NUM+r')\s*(k?Ω|k?(?i:ohms?))\b',question)
    result=[]
    for a,unit in entries:
        value=float(a)
        result.append(value*(1000 if unit.startswith('k') else 1))
    return result


def voltage_entries(question):
    entries=re.findall(r'(?<![\w.])('+NUM+r')\s*([A-Za-zµμ]*[Vv]|(?i:volts?))\b',question)
    normalized=[]
    for value,unit in entries:
        if unit.lower() in ('volt','volts'): unit='V'
        if unit not in ('mV','kV','V'): raise VisualError('Voltage units must be V, mV or kV (or volts); unsupported prefixes are not ignored.')
        normalized.append((value,unit))
    return normalized


def build_circuit(question):
    topologies=[name for name in ('series','parallel') if re.search(r'\b'+name+r'\b',question,re.I)]
    if len(topologies)!=1 or re.search(r'capacitor|inductor|internal resistance|alternating|\bAC\b|bridge|current source|constant current',question,re.I):
        raise VisualError('Mixed, bridge, AC and non-resistor circuits are unsupported.')
    resistors=resistor_values(question)
    count=re.search(r'\b(two|three|four|five|six|\d+)\s+resistors\b',question,re.I)
    if count:
        words={'two':2,'three':3,'four':4,'five':5,'six':6}
        expected=words.get(count[1].lower(),int(count[1]) if count[1].isdigit() else 0)
        if expected!=len(resistors): raise VisualError('Give an explicit resistance and unit for every resistor.')
    if re.search(r'ohm.?s law|current (?:versus|vs) voltage|voltage (?:versus|vs) current',question,re.I):
        raise VisualError('Request a circuit diagram and an Ohm plot separately; neither request is silently omitted.')
    voltages=voltage_entries(question)
    if len(voltages)>1: raise VisualError('Use one specified ideal DC supply voltage.')
    voltage=float(voltages[0][0])*{'mV':.001,'kV':1000,'V':1}[voltages[0][1]] if voltages else None
    return VisualSpec.create('circuit',topologies[0].capitalize()+' resistor circuit',
        'IEC rectangular resistor symbols show the specified topology. Labels use ideal DC circuit calculations from the question.',
        dict(topology=topologies[0],resistors=resistors,voltage=voltage),
        assumptions=('Ideal resistors, ideal wires and one DC source; resistor numbering follows question order.',
                     'No supply voltage was recognized in the supported notation: no battery voltage or current is invented.' if voltage is None else 'Currents and voltage drops follow Ohm’s law and Kirchhoff’s laws.'))


def build_ohm(question):
    resistors=resistor_values(question)
    if len(resistors)!=1: raise VisualError('An Ohm plot requires exactly one positive resistance with Ω or ohm units.')
    limit=re.search(r'from\s+0\s*(?:mV|kV|V)?\s+to\s+('+NUM+r')\s*(mV|kV|V)\b',question)
    volts=voltage_entries(question)
    scales={'mV':.001,'kV':1000,'V':1}
    if re.search(r'\bfrom\b.*\bto\b',question,re.I) and not limit: raise VisualError('Use a zero-origin voltage sweep, e.g. from 0 to 10 V.')
    if not limit and len(volts)>1: raise VisualError('Specify one voltage limit or one zero-origin sweep.')
    maximum=float(limit[1])*scales[limit[2]] if limit else float(volts[0][0])*scales[volts[0][1]] if len(volts)==1 else 10.
    current_on_y=not bool(re.search(r'voltage\s+(?:versus|vs\.?|against)\s+current|\bV\s*(?:vs|versus)\s*I\b',question,re.I))
    return VisualSpec.create('ohm','Ohm’s law: ideal resistor',
        'The line is calculated from V=IR, not fitted to experimental data.',
        dict(resistance=resistors[0],max_voltage=maximum,current_on_y=current_on_y),
        assumptions=('Constant ohmic resistance. The displayed sweep is illustrative unless a voltage limit was supplied.',))


def build_motion(question):
    q=question.lower().replace('–','-')
    q=re.sub(r'\b(distance|velocity)\s+(?:versus|vs\.?)\s+time',r'\1-time',q)
    quantity='distance' if re.search(r'distance[ -]time',q) else 'velocity'
    if re.search(r'distance[ -]time',q) and re.search(r'velocity[ -]time',q): raise VisualError('Request one motion quantity at a time.')
    times=re.search(r'times?\s*(?:=|:)?\s*(\[[\d.,\s+-]+\])\s*s\b',question,re.I)
    values=re.search((r'distances?' if quantity=='distance' else r'velocit(?:y|ies)')+r'\s*(?:=|:)?\s*(\[[\d.,\s+-]+\])\s*'+(r'm\b' if quantity=='distance' else r'm/s\b'),question,re.I)
    if times and values:
        try: t,y=ast.literal_eval(times[1]),ast.literal_eval(values[1])
        except (ValueError,SyntaxError) as exc: raise VisualError('Invalid motion data list.') from exc
        return VisualSpec.create('motion',quantity.capitalize()+'–time graph','Points are supplied data; connecting lines are visual guides, not an inferred motion law.',
                                 dict(times=t,values=y,quantity=quantity))
    durations=list(re.finditer(r'(?:for|duration\s*=|time\s*=)\s*('+NUM+r')\s*s\b',question,re.I))
    if len(durations)>1 or re.search(r'\bthen\b|piecewise|changes? speed',q): raise VisualError('Piecewise motion needs explicit time/value arrays.')
    duration=durations[0] if durations else None
    if not duration: raise VisualError('Supply time/value arrays or a constant speed/velocity with a duration in seconds.')
    t=float(duration[1]); number(t,1e-6,1e5)
    constant=re.search(r'constant\s+(?:speed|velocity)(?:\s+of|\s*=)?\s*('+NUM+r')\s*m/s\b',question,re.I)
    if constant:
        if re.search(r'acceleration|initial velocity|final velocity',question,re.I): raise VisualError('Conflicting constant-speed/accelerating inputs require one unambiguous motion model.')
        v=float(constant[1])
        y=[0,v*t] if quantity=='distance' else [v,v]
    elif quantity=='velocity':
        initial=re.search(r'initial\s+velocity\s*(?:=|of)?\s*('+NUM+r')\s*m/s\b',question,re.I)
        accel=re.search(r'acceleration\s*(?:=|of)?\s*('+NUM+r')\s*m/s\s*(?:\^2|²)',question,re.I)
        if not initial or not accel: raise VisualError('Accelerating velocity plots require initial velocity, constant acceleration and duration.')
        if not re.search(r'constant\s+acceleration',question,re.I): raise VisualError('State that acceleration is constant.')
        v,a=float(initial[1]),float(accel[1]); y=[v,v+a*t]
    else: raise VisualError('Distance plots support supplied points or constant speed only; no initial conditions are guessed.')
    return VisualSpec.create('motion',quantity.capitalize()+'–time graph',
        'Calculated from the explicitly supplied uniform-motion parameters.',dict(times=[0,t],values=y,quantity=quantity),
        assumptions=('Time is elapsed time from the stated start; distance travelled starts at zero by definition.' if quantity=='distance' else 'One-dimensional signed velocity; acceleration, if supplied, is constant.',))
