"""Original teaching notes, keyed to active anatomy labels; no rendering logic.

Reference checks: OpenStax Anatomy and Physiology 2e, sections 19.1,
13.2, 13.4 and 14.1. These notes describe normal anatomy, not pathology.
Only labels supplied by the validated current diagram can be selected.
"""
from .anatomy import CATALOG, parts_for, validate_anatomy

REFERENCES = (
    'https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy',
    'https://openstax.org/books/anatomy-and-physiology-2e/pages/13-2-the-central-nervous-system',
    'https://openstax.org/books/anatomy-and-physiology-2e/pages/13-4-the-peripheral-nervous-system',
    'https://openstax.org/books/anatomy-and-physiology-2e/pages/14-1-sensory-perception',
    'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_7/chapter_41.html',
)

CONCEPTS = {
    'heart': 'The human heart is a muscular pump. Its right side sends blood to the lungs, and its left side sends blood around the body.',
    'nervous': 'The human nervous system carries information around the body. The brain and spinal cord work with peripheral nerves to sense changes and coordinate responses.',
    'ear': 'The human ear helps us hear and keep our balance. Its outer, middle and inner parts have different jobs.',
    'brain': 'The human brain processes information and helps coordinate thoughts, movement and body functions.',
    'digestive': 'The digestive system breaks food down and absorbs nutrients. Different organs move, mix and digest food along the tract.',
    'respiratory': 'The respiratory system brings air to the lungs, where oxygen and carbon dioxide are exchanged with blood.',
    'skeletal': 'The skeleton supports the body, protects organs and provides a framework for movement.',
    'circulatory': 'The circulatory system moves blood between the heart, lungs and body tissues.',
    'kidney': 'The kidneys filter blood and help control water and dissolved salts, producing urine.',
    'nephron': 'A nephron is a functional unit of the kidney. It filters fluid from blood and modifies that fluid to help form urine.',
    'eye': 'The eye focuses light onto the retina, where light-sensitive cells begin signals that travel toward the brain.',
    'neuron': 'A neuron is a nerve cell that receives and passes on signals. Its parts help it communicate with other cells.',
}

# location, basic role, and a short mechanism/connection. These are teaching
# facts, not pixel positions or unsupported extra highlight regions.
DETAILS = {
 'heart': {
  'Mitral valve': ('Between the left atrium and left ventricle.',
    'Allows oxygenated blood to pass from the left atrium into the left ventricle.',
    'As the left ventricle contracts, rising pressure closes the valve leaflets and prevents backflow into the left atrium. Chordae tendineae help keep the leaflets from turning inside out; they do not pull the valve open.'),
  'Aortic valve': ('At the opening from the left ventricle into the aorta.',
    'Opens when left-ventricular pressure exceeds aortic pressure, allowing blood into the aorta.',
    'When the ventricle relaxes and its pressure falls, blood tending to return fills the valve cusps, closing them and preventing backflow from the aorta into the left ventricle. This valve has no chordae tendineae.'),
  'Tricuspid valve': ('Between the right atrium and right ventricle.',
    'Allows blood to pass from the right atrium into the right ventricle.',
    'Rising ventricular pressure closes the valve during contraction, preventing backflow into the right atrium.'),
  'Pulmonary valve': ('At the outlet of the right ventricle into the pulmonary trunk.',
    'Allows blood to leave the right ventricle on its way to the lungs.',
    'Its cusps close when pressure reverses, preventing blood from returning to the right ventricle. It has no chordae tendineae.'),
  'Right atrium': ('An upper chamber on the person’s right side.', 'Receives blood returning from the body through the venae cavae.', 'Blood passes through the tricuspid valve to the right ventricle.'),
  'Right ventricle': ('A lower chamber on the person’s right side.', 'Pumps blood toward the lungs.', 'Blood leaves through the pulmonary valve and pulmonary arteries.'),
  'Left atrium': ('An upper chamber on the person’s left side.', 'Receives oxygenated blood from the lungs.', 'Pulmonary veins bring blood in; blood then passes through the mitral valve.'),
  'Left ventricle': ('A thick-walled lower chamber on the person’s left side.', 'Pumps blood around the body.', 'Blood leaves through the aortic valve into the aorta.'),
  'Aorta': ('The large artery leaving the left ventricle.', 'Carries blood into the body’s circulation.', 'The aortic valve lies between the left ventricle and aorta.'),
  'Superior vena cava': ('Enters the right atrium from above.', 'Returns blood from the upper body.', 'Blood next enters the right atrium.'),
  'Inferior vena cava': ('Enters the right atrium from below.', 'Returns blood from the lower body.', 'Blood next enters the right atrium.'),
  'Pulmonary artery': ('Leaves the right ventricle through the pulmonary outflow pathway.', 'Carries blood toward the lungs.', 'Unlike most adult arteries, pulmonary arteries carry relatively low-oxygen blood.'),
  'Pulmonary veins': ('Enter the left atrium from the lungs.', 'Bring oxygenated blood back to the heart.', 'Blood then passes through the mitral valve to the left ventricle.'),
  'Interventricular septum': ('The wall between the two ventricles.', 'Separates the right and left pumping chambers.', 'In normal anatomy it prevents direct mixing of blood between the ventricles.'),
  'Chordae tendineae': ('Cord-like attachments between atrioventricular valve leaflets and papillary muscles.', 'Help stop mitral and tricuspid valve leaflets from turning back into the atria.', 'They support valve closure during ventricular contraction; they are not attached to the aortic or pulmonary valves.'),
 },
 'nervous': {
  'Spinal cord': ('Inside the vertebral canal, continuing down from the brainstem.',
    'Carries signals between the brain and body and coordinates many spinal reflexes.',
    'Spinal nerves connect it to peripheral pathways. In adults it usually ends near vertebral levels L1–L2; the nerve roots below it are the cauda equina, not an extension of the cord.'),
  'Brain': ('Inside the skull, connected to the spinal cord through the brainstem.', 'Processes information and coordinates many body activities.', 'It is part of the central nervous system.'),
  'Cerebrum': ('The large upper part of the brain.', 'Supports conscious perception, thinking and voluntary movement.', 'It works with other brain regions and the spinal cord.'),
  'Cerebellum': ('At the back of the brain, below the cerebrum.', 'Helps coordinate movement and balance.', 'It works with other brain regions; it does not independently start all voluntary movement.'),
  'Brainstem': ('Between higher brain regions and the spinal cord.', 'Relays signals and supports essential automatic functions.', 'It joins the brain to the spinal cord.'),
  'Brachial plexus': ('A network of nerves near the lower neck and shoulder.', 'Carries signals to and from much of the upper limb.', 'It is formed from spinal nerve fibres, not from the brain alone.'),
  'Sciatic nerve': ('Travels from the pelvis through the buttock into the back of the thigh.', 'Supplies the posterior thigh and, through branches, much of the leg and foot.', 'Its branches form part of the peripheral nervous system.'),
 },
 'ear': {
  'Cochlea': ('A coiled, fluid-filled structure in the inner ear.',
    'Helps convert sound vibrations into nerve signals for hearing.',
    'The ossicles transmit vibration through the oval window into cochlear fluid. Sensory hair cells respond to this motion, and signals travel toward the brain through the cochlear nerve. The cochlea is for hearing; balance depends on vestibular structures nearby.'),
  'Pinna': ('The visible outer part of the ear.', 'Helps collect sound.', 'Sound is directed into the ear canal.'),
  'Ear canal': ('Runs inward from the pinna to the tympanic membrane.', 'Conducts sound toward the eardrum.', 'Sound waves make the tympanic membrane vibrate.'),
  'Tympanic membrane': ('At the boundary between the outer ear canal and middle ear.', 'Vibrates when sound reaches it.', 'Its motion is passed to the ossicles.'),
  'Ossicles': ('Three small bones in the middle ear.', 'Transmit vibration from the tympanic membrane to the oval window.', 'The malleus, incus and stapes form this chain; the stapes acts on the oval window.'),
  'Semicircular canals': ('Part of the vestibular apparatus in the inner ear, near the cochlea.', 'Detect rotational head movements.', 'Other vestibular structures help sense linear acceleration and head position; the canals alone do not provide all balance information.'),
  'Auditory tube': ('Connects the middle ear to the upper throat (nasopharynx).', 'Helps equalize air pressure across the tympanic membrane.', 'It is not the external ear canal.'),
 },
}

GROUPS = {
 'heart': [('Chambers',['Right atrium','Right ventricle','Left atrium','Left ventricle']),
           ('Valves',['Tricuspid valve','Pulmonary valve','Mitral valve','Aortic valve']),
           ('Blood vessels',['Superior vena cava','Inferior vena cava','Pulmonary artery','Pulmonary veins','Aorta'])],
 'nervous': [('Central nervous system',['Brain','Spinal cord']),
             ('Peripheral nervous system',['Brachial plexus','Sciatic nerve']),
             ('Major structures',['Cerebrum','Cerebellum','Brainstem'])],
 'ear': [('Outer ear',['Pinna','Ear canal']),('Middle ear',['Tympanic membrane','Ossicles','Auditory tube']),
         ('Inner ear',['Cochlea','Semicircular canals'])],
}

GENERAL_STEPS = {
 'heart': ['The atria receive returning blood; the ventricles pump it out.',
           'The right side sends blood to the lungs. The left side receives blood from the lungs and sends it around the body.',
           'Pressure differences open and close the valves, keeping blood moving in one direction.'],
 'nervous': ['The brain and spinal cord form the central nervous system (CNS).',
             'Peripheral nerves carry information between the CNS and the rest of the body.',
             'Sensory signals bring information in; motor signals help control responses. Some reflexes are coordinated through spinal circuits.'],
 'ear': ['Sound travels along the ear canal and makes the tympanic membrane vibrate.',
         'The ossicles pass vibration to the inner ear through the oval window.',
         'The cochlea supports hearing. Nearby vestibular structures, including the semicircular canals, support balance.'],
}


CONCEPTS['animal_cell']='This illustrative animal cell shows membrane-bound organelles with different roles. Its flagellum is not typical of most human somatic cells.'
CONCEPTS['plant_cell']='This photosynthetic plant-cell example contains a cell wall, a large central vacuole and chloroplasts. Not every plant cell contains chloroplasts.'
for key in ('brain_lateral_atlas','brain_inferior','brain_superior'):CONCEPTS[key]=CONCEPTS['brain']+' This perspective shows only source-visible structures.'
CONCEPTS['brain_coronal']=CONCEPTS['brain']+' A coronal section divides anterior and posterior portions and exposes selected internal anatomy.'
CONCEPTS['brain_sagittal'] = CONCEPTS['brain']+' A midsagittal section reveals selected internal structures.'
GROUPS['brain']=[('Cerebral regions',['Cerebrum','Frontal lobe','Parietal lobe','Temporal lobe','Occipital lobe']),('Coordination and connections',['Cerebellum','Brainstem'])]
GROUPS['brain_sagittal']=[('Cerebrum and connections',['Cerebrum','Corpus callosum']),('Deep regions',['Thalamus','Hypothalamus']),('Brainstem and spinal connection',['Brainstem','Midbrain','Pons','Medulla oblongata','Spinal cord']),('Coordination',['Cerebellum'])]
DETAILS['brain_sagittal']={
 'Thalamus':('Deep in the diencephalon, above the brainstem.','Relays and processes much sensory information on its way to the cerebral cortex.','The small central feature in this section is the interthalamic adhesion, not the whole thalamus.'),
 'Hypothalamus':('Below the thalamus, near the base of the brain.','Helps regulate temperature, hunger, thirst and endocrine control.','It communicates with the pituitary gland and autonomic pathways.'),
 'Corpus callosum':('A curved band above the ventricular region.','Connects the two cerebral hemispheres.','Its fibres allow communication between corresponding and related cortical regions.'),
 'Pons':('In the brainstem, above the medulla and in front of the cerebellum.','Relays signals and contributes to breathing control and other functions.','It links with the cerebellum and other brainstem regions.'),
 'Medulla oblongata':('The lowest part of the brainstem, continuous with the spinal cord.','Contains circuits important for breathing, cardiovascular control and protective reflexes.','It connects upward with the pons and downward with the spinal cord.'),
 'Midbrain':('The upper brainstem, above the pons.','Contributes to motor control and visual and auditory reflexes.','It connects higher brain regions with lower brainstem pathways.'),
 'Spinal cord':DETAILS['nervous']['Spinal cord'],
 'Cerebellum':DETAILS['nervous']['Cerebellum'],
 'Brainstem':DETAILS['nervous']['Brainstem'],
}
DETAILS['brain']={'Cerebellum':DETAILS['nervous']['Cerebellum'],'Brainstem':DETAILS['nervous']['Brainstem']}

def selection_notes(spec):
    """Keep current widget selections separate from the original question answer."""
    validate_anatomy(spec.data)
    notes=[]
    for key in spec.data['diagrams']:
        from .anatomy_atlas import visible_parts
        parts={p['label']:p for p in visible_parts(key,spec.data.get('detail','advanced'))}
        for label in spec.data['highlights']:
            if label not in parts: continue
            item=parts[label]; extra=DETAILS.get(key,{}).get(label)
            notes.append(dict(diagram=key,label=label,
                location=extra[0] if extra else item.get('location',''),function=extra[1] if extra else item['function'],
                explanation=extra[2] if extra else '',related=item.get('related',[])))
    return notes


def _section(title,lines):
    return '**'+title+'**\n\n'+'\n'.join('- '+line for line in lines)


def educational_answer(spec):
    """Use the existing validated labels, with focused original teaching prose."""
    validate_anatomy(spec.data)
    notes=selection_notes(spec)
    concepts=[];steps=[];outputs={}
    for index,key in enumerate(spec.data['diagrams'],1):
        from .anatomy_atlas import visible_parts
        parts={p['label']:p for p in visible_parts(key,spec.data.get('detail','advanced'))}
        concept=CONCEPTS.get(key,CATALOG[key]['title']+' contains connected structures with different jobs.')
        concepts.append(concept)
        selected=[n for n in notes if n['diagram']==key]
        sections=[]
        for note in selected:
            lines=[]
            if note['location']: lines.append('Location: '+note['location'])
            lines.append('Function: '+note['function'])
            if note['explanation']: lines.append(note['explanation'])
            if note['related']: lines.append('Related structures: '+', '.join(note['related'])+'.')
            sections.append(_section('Selected structure: '+note['label'],lines))
            # Two teaching steps per selection remain bounded even for eight parts.
            steps.append(note['label']+': '+(note['location']+' ' if note['location'] else '')+note['function'])
            if note['explanation']: steps.append(note['explanation'])
        if not selected:
            steps.extend(GENERAL_STEPS.get(key,[p['label']+': '+p['function'] for p in parts.values()]))
        for title,labels in GROUPS.get(key,[('Structures and functions',list(parts))]):
            active=[label for label in labels if label in parts]
            if not active: continue
            # General questions retain substantive functions; highlighted requests
            # get a brief overview instead of repeating all unrelated functions.
            lines=([', '.join(active)+'.'] if selected else [label+': '+DETAILS.get(key,{}).get(label,('',parts[label]['function'],''))[1] for label in active])
            sections.append(_section(title,lines))
        if key=='heart':
            sections.append(_section('Blood circulation',[
                'Body → right atrium → right ventricle → lungs.',
                'Lungs → left atrium → left ventricle → body.',
                'Valves keep flow one-way; blood does not pass directly between the ventricles.']))
        elif key=='nervous':
            sections.append(_section('Functions',['The CNS processes information; peripheral nerves link it with the body.']))
        elif key=='ear':
            sections.append(_section('Hearing and balance',['The cochlea supports hearing. Vestibular structures support balance; semicircular canals sense rotation.']))
        outputs['anatomy_'+str(index)]='\n\n'.join(sections)
    return dict(concept='\n\n'.join(concepts),steps=steps,
        final_answer='\n\n'.join(outputs.values()),outputs=outputs,status='ok',
        uncertainty='These notes describe normal anatomy. Independent educator review is pending.')
