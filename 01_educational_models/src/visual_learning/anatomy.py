"""Original schematic anatomy specifications, cross-checked against named references.

Coordinates describe teaching layouts, never patient anatomy or diagnostic images.
No textbook illustrations or passages are distributed with these specifications.
"""
import re
from .specs import VisualError, VisualSpec

BASE = 'https://openstax.org/books/anatomy-and-physiology-2e/pages/'
REVISION = 'anatomy-20261119-v2'


def part(label, function, shape, coordinates):
    return dict(label=label, function=function, shape=shape, coordinates=coordinates)


CATALOG = {
    'heart': dict(title='Human heart', aliases=('human heart', 'heart'),
        source='19-1-heart-anatomy', view='Anterior schematic: the person’s right is on the viewer’s left. Valves and great vessels are omitted.',
        parts=[part('Right atrium', 'Receives systemic venous blood.', 'ellipse', [3, 6.5, 2.5, 2]),
               part('Right ventricle', 'Pumps blood toward the lungs.', 'ellipse', [3, 3.7, 2.5, 3]),
               part('Left atrium', 'Receives blood returning from the lungs.', 'ellipse', [6.5, 6.5, 2.5, 2]),
               part('Left ventricle', 'Pumps blood into systemic circulation.', 'ellipse', [6.5, 3.7, 2.5, 3])],
        links=[(0, 1), (2, 3)]),
    'brain': dict(title='Human brain: major regions', aliases=('human brain', 'brain'),
        source='13-2-the-central-nervous-system', view='Lateral cutaway schematic. The diencephalon is deep, not exposed on the external surface.',
        parts=[part('Cerebrum', 'Supports perception, voluntary actions and higher cognitive functions.', 'ellipse', [4.6, 6.5, 7, 4.5]),
               part('Diencephalon', 'Includes the thalamus and hypothalamus.', 'ellipse', [4.7, 5.3, 1.5, 1.2]),
               part('Brainstem', 'Connects brain regions to the spinal cord.', 'path', [[4.5, 4.8], [4.3, 3.4], [5.2, 2.5]]),
               part('Cerebellum', 'Contributes to coordination and balance.', 'ellipse', [7, 3.8, 2.5, 2.2])], links=[]),
    'digestive': dict(title='Human digestive system', aliases=('digestive system', 'digestive tract'),
        source='23-1-overview-of-the-digestive-system', view='Anterior layout. Food passes through the tract; liver and pancreas supply secretions through omitted ducts.',
        parts=[part('Mouth', 'Takes in food and begins mechanical digestion.', 'ellipse', [4.5, 9, 1.4, .6]),
               part('Oesophagus', 'Moves a swallowed bolus toward the stomach.', 'path', [[4.5, 8.6], [4.5, 6.6]]),
               part('Stomach', 'Mixes food and starts substantial protein digestion.', 'ellipse', [5.7, 6, 2, 1.5]),
               part('Liver', 'Produces bile that assists fat digestion.', 'ellipse', [2.8, 6.3, 2.8, 1.3]),
               part('Pancreas', 'Supplies digestive enzymes and bicarbonate to the small intestine.', 'ellipse', [4.8, 4.9, 2.5, .6]),
               part('Small intestine', 'Carries out digestion and absorbs most nutrients.', 'path', [[3, 4], [6, 4], [6, 3.4], [3, 3.4], [3, 2.8], [6, 2.8], [6, 2.2], [4.5, 2.2]]),
               part('Large intestine', 'Absorbs water and forms faeces.', 'path', [[2.2, 2], [2.2, 4.6], [7, 4.6], [7, 1.5], [4.5, 1.5]]),
               part('Rectum and anus', 'Store and expel faeces.', 'path', [[4.5, 1.5], [4.5, .5]])], links=[]),
    'respiratory': dict(title='Human respiratory system', aliases=('respiratory system', 'respiratory tract'),
        source='22-1-organs-and-structures-of-the-respiratory-system', view='Anterior schematic. Gas-exchange alveoli are shown as an enlarged inset, not to the same scale.',
        parts=[part('Nasal cavity', 'Warms, humidifies and filters incoming air.', 'ellipse', [4.5, 9, 1.6, .6]),
               part('Pharynx', 'Conducts air from nose and mouth toward the larynx.', 'path', [[4.5, 8.7], [4.5, 8]]),
               part('Larynx', 'Connects the pharynx to the trachea and contains vocal folds.', 'ellipse', [4.5, 7.7, 1, .7]),
               part('Trachea', 'Conducts air toward the bronchi.', 'path', [[4.5, 7.3], [4.5, 5.8]]),
               part('Bronchi', 'Carry air into each lung.', 'path', [[2.8, 4.7], [4.5, 5.8], [6.2, 4.7]]),
               part('Lungs', 'Contain the branching airways and gas-exchange surfaces.', 'polygon', [[4, 5.5], [2, 6], [1, 2.5], [4, 2.5], [4, 5.5], [5, 5.5], [7, 6], [8, 2.5], [5, 2.5]]),
               part('Diaphragm', 'Its contraction increases thoracic volume during inhalation.', 'path', [[1, 1.8], [3, 2.3], [6, 2.3], [8, 1.8]]),
               part('Alveoli (inset)', 'Allow gases to diffuse between air and blood.', 'ellipse', [8, 8, 1.4, 1.2])], links=[]),
    'skeletal': dict(title='Human skeleton: selected major bones', aliases=('skeletal system', 'human skeleton', 'skeleton'),
        source='7-1-divisions-of-the-skeletal-system', view='Anterior schematic. Paired limb bones are grouped, and small bones are omitted.',
        parts=[part('Skull', 'Protects the brain and supports the face.', 'ellipse', [4.5, 8.8, 1.5, 1.6]),
               part('Vertebral column', 'Supports the trunk and protects the spinal cord.', 'path', [[4.5, 8], [4.5, 4.3]]),
               part('Rib cage and sternum', 'Protect thoracic organs.', 'ellipse', [4.5, 6.5, 3.2, 2.7]),
               part('Pelvis', 'Transfers trunk weight to the lower limbs.', 'ellipse', [4.5, 4.2, 2.6, 1]),
               part('Humerus', 'Forms the upper arm on each side.', 'path', [[2.8, 7.3], [2, 5.6], [None, None], [6.2, 7.3], [7, 5.6]]),
               part('Radius and ulna', 'Form the forearm on each side.', 'path', [[2, 5.5], [1.6, 3.7], [None, None], [7, 5.5], [7.4, 3.7]]),
               part('Femur', 'Forms the thigh on each side.', 'path', [[3.7, 3.8], [3.5, 2], [None, None], [5.3, 3.8], [5.5, 2]]),
               part('Tibia and fibula', 'Form the lower leg on each side.', 'path', [[3.5, 1.9], [3.4, .3], [None, None], [5.5, 1.9], [5.6, .3]])], links=[]),
    'circulatory': dict(title='Human circulation: two circuits', aliases=('circulatory system', 'human circulation', 'blood circulation'),
        source='20-1-structure-and-function-of-blood-vessels', view='Flow schematic. Colours indicate circuits, not literal blood colour. The heart contains two separate pumps.',
        parts=[part('Right heart', 'Sends blood to pulmonary circulation.', 'ellipse', [3, 5, 2.4, 1.8]),
               part('Lungs', 'Exchange oxygen and carbon dioxide with blood.', 'ellipse', [4.5, 8.4, 3, 1.4]),
               part('Left heart', 'Sends blood to systemic circulation.', 'ellipse', [6, 5, 2.4, 1.8]),
               part('Body tissues', 'Exchange substances with systemic capillaries.', 'ellipse', [4.5, 1.6, 3, 1.4])],
        links=[(0, 1), (1, 2), (2, 3), (3, 0)]),
    'kidney': dict(title='Human kidney: section', aliases=('human kidney', 'kidney'),
        source='25-3-gross-anatomy-of-the-kidney', view='Simplified longitudinal section. Nephrons and individual vessels are omitted.',
        parts=[part('Renal cortex', 'Contains renal corpuscles and convoluted tubules.', 'ellipse', [4, 5, 5, 7]),
               part('Renal medulla', 'Contains renal pyramids, loops and collecting ducts.', 'polygon', [[2.8, 7], [5, 5], [2.8, 3]]),
               part('Renal pelvis', 'Collects urine before it enters the ureter.', 'ellipse', [5.6, 5, 1.6, 2.2]),
               part('Ureter', 'Transports urine toward the bladder.', 'path', [[6.3, 4.8], [7, 3.5], [7, 1]])], links=[]),
    'nephron': dict(title='Nephron and collecting duct', aliases=('nephron',),
        source='25-4-microscopic-anatomy-of-the-kidney', view='Uncoiled functional layout. The collecting duct receives fluid from multiple nephrons; blood vessels are omitted.',
        parts=[part('Bowman’s capsule', 'Receives filtrate formed across the glomerular filtration barrier.', 'ellipse', [2, 8, 2, 2]),
               part('Glomerulus', 'A capillary tuft that supplies the filtration surface.', 'ellipse', [2, 8, 1.1, 1.1]),
               part('Proximal convoluted tubule', 'Reabsorbs much of the filtered water and solutes.', 'path', [[3, 8], [4, 8], [4, 7], [5, 7]]),
               part('Loop of Henle', 'Helps establish the medullary concentration gradient.', 'path', [[5, 7], [5, 2], [6, 1.5], [7, 2], [7, 7]]),
               part('Distal convoluted tubule', 'Adjusts electrolyte and acid–base balance.', 'path', [[7, 7], [8, 7], [8, 8], [9, 8]]),
               part('Collecting duct', 'Adjusts final water reabsorption under hormonal control.', 'path', [[9, 8], [9, 1]])], links=[]),
    'neuron': dict(title='Multipolar neuron', aliases=('neuron', 'nerve cell'),
        source='12-2-nervous-tissue', view='Simplified myelinated neuron. This drawing represents one common cell type.',
        parts=[part('Dendrites', 'Receive synaptic inputs.', 'path', [[.5, 7], [2, 5], [.5, 3], [2, 5], [1.3, 8]]),
               part('Cell body (soma)', 'Contains the nucleus and supports cell metabolism.', 'ellipse', [2.7, 5, 2, 2]),
               part('Nucleus', 'Contains the cell’s genetic material.', 'ellipse', [2.7, 5, .7, .7]),
               part('Axon', 'Conducts action potentials toward terminals.', 'path', [[3.7, 5], [8, 5]]),
               part('Myelin sheath', 'Insulates segments of the axon.', 'ellipse', [5.2, 5, 1.1, .6]),
               part('Axon terminals', 'Release neurotransmitter at chemical synapses.', 'path', [[8, 5], [9, 6.4], [8, 5], [9, 3.6]])], links=[]),
    'eye': dict(title='Human eye: section', aliases=('human eye', 'eye structure', 'eye'),
        source='14-1-sensory-perception', view='Simplified section. Light enters on the left; the retinal image forms at the back on the right.',
        parts=[part('Sclera', 'Forms the tough outer coat.', 'ellipse', [4.7, 5, 6.4, 6]),
               part('Retina', 'Contains the light-sensitive neural tissue.', 'path', [[6, 7.4], [7, 6.5], [7.5, 5], [7, 3.5], [6, 2.6]]),
               part('Cornea', 'Refracts incoming light at the front of the eye.', 'ellipse', [1.8, 5, .9, 2.5]),
               part('Iris', 'Controls pupil size.', 'path', [[2.5, 6.2], [2.5, 5.5], [None, None], [2.5, 4.5], [2.5, 3.8]]),
               part('Pupil', 'The opening in the iris admits light.', 'ellipse', [2.5, 5, .15, .8]),
               part('Lens', 'Changes shape to help focus light.', 'ellipse', [3.1, 5, .8, 2]),
               part('Optic nerve', 'Carries retinal signals toward the brain.', 'path', [[7.6, 5], [9, 5.5]])], links=[]),
    'ear': dict(title='Human ear: selected structures', aliases=('human ear', 'ear structure', 'ear'),
        source='14-1-sensory-perception', view='Schematic from outer ear on the left to inner ear on the right. Ossicles are grouped; the cochlea is stylised.',
        parts=[part('Pinna', 'Collects sound toward the ear canal.', 'ellipse', [1.3, 5, 1.5, 3.8]),
               part('Ear canal', 'Conducts sound toward the tympanic membrane.', 'path', [[2, 5], [3.5, 5]]),
               part('Tympanic membrane', 'Vibrates in response to sound.', 'ellipse', [3.7, 5, .3, 2]),
               part('Ossicles', 'Transmit vibration to the oval window.', 'path', [[3.8, 5], [4.3, 5.8], [5.1, 5.5], [5.8, 5]]),
               part('Cochlea', 'Contains the sensory apparatus for hearing.', 'ellipse', [7, 4.3, 2.5, 2]),
               part('Semicircular canals', 'Sense rotational movements of the head.', 'ellipse', [7, 7, 2.6, 2]),
               part('Auditory tube', 'Connects the middle ear to the nasopharynx.', 'path', [[4.5, 4.3], [5.5, 2]])], links=[]),
}

# This system has no invented schematic nerve pathways. If the licensed asset
# is absent, the request is explicitly unavailable rather than drawn from guesses.
CATALOG['nervous'] = dict(title='Human nervous system', aliases=('human nervous system','nervous system'),
    source='13-2-the-central-nervous-system', view='Licensed illustration required; no nerve pathways are inferred.', parts=[], links=[])


CATALOG['brain_sagittal'] = dict(title='Human brain: midsagittal section', aliases=('human brain sagittal view',), source='13-2-the-central-nervous-system', view='A licensed midsagittal illustration is required for deep structures.', parts=[], links=[])

CATALOG['animal_cell']=dict(title='Animal cell',aliases=('animal cell',),source='4-3-eukaryotic-cells',view='Licensed cell illustration required; no organelles are invented.',parts=[],links=[])
CATALOG['plant_cell']=dict(title='Plant cell',aliases=('plant cell',),source='4-3-eukaryotic-cells',view='Licensed cell illustration required; no organelles are invented.',parts=[],links=[])

CATALOG['brain_coronal']=dict(title='Human brain: coronal section',aliases=('human brain coronal view',),source='13-2-the-central-nervous-system',view='Licensed coronal section required.',parts=[],links=[])

for _key,_view in [('brain_lateral_atlas','lateral atlas'),('brain_inferior','inferior view'),('brain_superior','superior view')]:
    CATALOG[_key]=dict(title='Human brain: '+_view,aliases=('human brain '+_view,),source='13-2-the-central-nervous-system',view='Licensed view-specific illustration required.',parts=[],links=[])

CATALOG['brain_lateral_atlas'].update(title='Lateral cortical landmarks: simplified reference',aliases=('brain lateral landmark schematic',))

def parts_for(key):
    from .detailed_anatomy import available
    asset = available(key)
    return asset['structures'] if asset else CATALOG[key]['parts']


def view_for(key):
    from .detailed_anatomy import available
    asset = available(key)
    return asset['scope'] if asset else 'SIMPLIFIED DIAGRAM: ' + CATALOG[key]['view']


def detect(question):
    # A highlighted part selects a region of the requested diagram, not another
    # standalone organ panel (e.g. nervous system + highlighted brain).
    question = re.split(r'\bhighlight\b',question,flags=re.I)[0]
    return [key for key, item in CATALOG.items() if not key.startswith('brain_') and any(
        re.search(r'\b' + re.escape(alias) + r'\b', question, re.I) for alias in item['aliases'])]


def validate_anatomy(data):
    keys = data['diagrams']
    if not isinstance(keys, list) or not 1 <= len(keys) <= 2 or any(not isinstance(k, str) or k not in CATALOG for k in keys) or len(set(keys)) != len(keys):
        raise VisualError('Select one or two supported anatomy diagrams.')
    highlights = data['highlights']
    if 'detail' in data:
        from .anatomy_atlas import LEVELS,visible_parts
        if data['detail'] not in LEVELS or type(data['labels']) is not bool:raise VisualError('Invalid anatomical detail or label visibility.')
        labels={p['label'] for key in keys for p in visible_parts(key,data['detail'])}
    else:labels = {p['label'] for key in keys for p in parts_for(key)}
    if not isinstance(highlights, list) or len(highlights) > 8 or any(not isinstance(label,str) or label not in labels for label in highlights):
        raise VisualError('Highlight labels must belong to the fixed anatomy specification.')


def build_anatomy(question):
    keys = detect(question)
    from .detailed_anatomy import available
    if 'brain' in keys and re.search(r'\blateral landmark schematic\b',question,re.I):keys[keys.index('brain')]='brain_lateral_atlas'
    if 'brain' in keys:
        from .anatomy_atlas import views
        choices=views();q=question.casefold()
        named=[v for v in choices if re.search(r'\b'+('(?:sagittal|midsagittal)' if v=='sagittal' else v)+r'\s+(?:brain\s+)?(?:view|section|cross.section|atlas)\b',q)]
        if not named and re.search(r'\b(?:sagittal|midsagittal|coronal)\b',q):
            named=['coronal' if 'coronal' in q else 'sagittal']
        for v in ('lateral','sagittal','coronal','superior','inferior'):
            if v not in choices and re.search(r'\b'+v+r'\s+(?:brain\s+)?view\b',q):
                raise VisualError('This brain perspective has no validated local asset. No different view is substituted.')
        # Choose a source-visible view using the fixed registry. An explicit view
        # always wins; a foreign requested highlight is rejected below.
        if not named:
            requested=re.search(r'\bhighlight\s+(.+?)(?:[.!?]|$)',q)
            probe=requested[1] if requested else q
            lateral_names={p['label'].casefold() for p in parts_for('brain')}
            # Do not silently downgrade a shaded cortical request to the flat
            # landmark reference or a low-resolution surface image.
            if requested and any(p['label'].casefold() not in lateral_names and any(re.search(r'(?<!\w)'+re.escape(n.casefold())+r'(?!\w)',probe) for n in [p['label'],*p.get('aliases',())]) for p in parts_for('brain_lateral_atlas')):
                raise VisualError('This cortical landmark is not mapped on the restored shaded lateral illustration. Explicitly request the lateral landmark schematic or a named reference view; no location will be guessed or silently substituted.')
            matches=[]
            for v,(key,_) in choices.items():
                count=sum(any(re.search(r'(?<!\w)'+re.escape(n.casefold())+r'(?!\w)',probe) for n in [p['label'],*p.get('aliases',())]) for p in parts_for(key) if p['label'].casefold() not in lateral_names)
                if count:matches.append((count,v))
            if matches:named=[max(matches,key=lambda x:x[0])[1]]
        if re.search(r'\blateral and (?:mid)?sagittal views?\b',q):
            keys[keys.index('brain'):keys.index('brain')+1]=['brain','brain_sagittal']
        elif named:keys[keys.index('brain'):keys.index('brain')+1]=[choices[v][0] for v in named]
    if any(not available(k) for k in keys if k.startswith('brain_') or k in ('animal_cell','plant_cell')):
        raise VisualError('An approved detailed brain/cell asset is unavailable; hidden structures or organelles will not be invented.')
    if 'brain' in keys and not available('brain'):
        raise VisualError('The shaded lateral brain illustration is unavailable. A lower-quality drawing or different view will not be substituted.')
    if 'nervous' in keys and not available('nervous'):
        raise VisualError('The approved detailed nervous-system asset or SVG renderer is unavailable. No nerve pathways will be invented.')
    if re.search(r'\bmuscular system\b',question,re.I):
        raise VisualError('A detailed muscular-system illustration has not been approved locally. No muscle anatomy will be invented.')
    if re.search(r'3D|patholog|disease|tumou?r|surgery|histolog|microscop|all (?:bones|vessels|nerves)', question, re.I):
        raise VisualError('Only the named normal educational 2D anatomy templates are supported.')
    if re.search(r'\b(?:spleen|thyroid|reproductive system|lymphatic system)\b', question, re.I):
        raise VisualError('A requested structure is outside the supported anatomy templates. Ask for a supported normal diagram separately.')
    highlights = []
    match = re.search(r'\bhighlight\s+(.+?)(?:[.!?]|$)', question, re.I)
    if match:
        remaining = match[1].lower()
        for key in keys:
            for p in sorted(parts_for(key), key=lambda p: -len(p['label'])):
                names=sorted([p['label'].casefold(),*p.get('aliases',())],key=len,reverse=True)
                for label in names:
                    pattern=r'(?<!\w)'+re.escape(label)+r'(?!\w)'
                    if re.search(pattern,remaining):
                        highlights.append(p['label']);remaining=re.sub(pattern,'',remaining);break
        if re.sub(r'\b(the|and)\b|[\s,]', '', remaining):
            raise VisualError('Name a supported label exactly when highlighting a structure.')
    from .detailed_anatomy import available
    sources = []
    for key in keys:
        asset = available(key)
        sources.extend([asset['source_url'], asset['license_url']] if asset else [])
        sources.append('https://openstax.org/books/biology-2e/pages/4-3-eukaryotic-cells' if key in ('animal_cell','plant_cell') else BASE + CATALOG[key]['source'])
    return VisualSpec.create('anatomy', 'Biology: labelled cell diagrams' if any(k in ('plant_cell','animal_cell') for k in keys) else 'Human anatomy: labelled diagrams',
        'Licensed detailed illustrations where available; otherwise explicitly simplified diagrams. Independent educator review is pending.',
        dict(diagrams=keys, highlights=highlights),
        assumptions=('Normal educational anatomy; region halos are approximate, not tissue segmentation. Not for diagnosis.',
                     'Specifications cross-checked against references; no independent educator approval is claimed.'),
        sources=tuple(dict.fromkeys(sources)))
