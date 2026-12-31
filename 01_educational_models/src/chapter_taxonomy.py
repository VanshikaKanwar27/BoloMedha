"""Shared exact chapter labels and descriptions; legacy AST readers supported."""
CHAPTERS = {'Biology': ['The Living World',
             'Biological Classification',
             'Plant Kingdom',
             'Animal Kingdom',
             'Morphology of Flowering Plants',
             'Anatomy of Flowering Plants',
             'Structural Organisation in Animals',
             'Cell: The Unit of Life',
             'Biomolecules',
             'Cell Cycle and Cell Division',
             'Photosynthesis in Higher Plants',
             'Respiration in Plants',
             'Plant Growth and Development',
             'Breathing and Exchange of Gases',
             'Body Fluids and Circulation',
             'Excretory Products and Their Elimination',
             'Neural Control and Coordination',
             'Chemical Coordination and Integration',
             'Reproduction',
             'Genetics and Evolution',
             'Biotechnology',
             'Ecology'],
 'Chemistry': ['Some Basic Concepts of Chemistry',
               'Structure of Atom',
               'Classification of Elements and Periodicity',
               'Chemical Bonding and Molecular Structure',
               'Thermodynamics',
               'Equilibrium',
               'Redox Reactions',
               'Organic Chemistry: Basic Principles',
               'Hydrocarbons',
               'Solutions',
               'Electrochemistry',
               'Chemical Kinetics',
               'Coordination Compounds',
               'Haloalkanes and Haloarenes',
               'Alcohols, Phenols and Ethers',
               'Aldehydes, Ketones and Carboxylic Acids',
               'Amines',
               'Biomolecules'],
 'Computer Science': ['Python Programming',
                      'Data Types and Operators',
                      'Conditional Statements',
                      'Loops',
                      'Functions',
                      'Strings',
                      'Lists and Tuples',
                      'Dictionaries',
                      'File Handling',
                      'Data Structures',
                      'Algorithms',
                      'Database Management',
                      'SQL',
                      'Computer Networks',
                      'Boolean Logic',
                      'Cyber Security']}

DESCRIPTIONS = {'Biology': {'Cell: The Unit of Life': 'Cell structure, cell membrane, nucleus, mitochondria, '
                                       'ribosomes, organelles.',
             'Biomolecules': 'Proteins, amino acids, carbohydrates, lipids, enzymes, nucleic '
                             'acids.',
             'Cell Cycle and Cell Division': 'Mitosis, meiosis, interphase, chromosomes, cell '
                                             'division.',
             'Photosynthesis in Higher Plants': 'Chlorophyll, light reactions, Calvin cycle, '
                                                'photosynthesis.',
             'Body Fluids and Circulation': 'Blood, plasma, heart, arteries, veins, cardiac '
                                            'cycle.'},
 'Chemistry': {'Equilibrium': 'Chemical equilibrium, equilibrium constants Kc and Kp, Le Chatelier '
                              'principle, pH, buffers, acids and bases, ionic equilibrium and '
                              'solubility product.',
               'Solutions': 'Concentration, molarity, molality, Raoult law, colligative properties '
                            'and osmotic pressure.',
               'Redox Reactions': 'Oxidation and reduction, oxidation numbers, oxidizing agents, '
                                  'reducing agents and balancing redox equations.',
               'Chemical Kinetics': 'Reaction rates, rate laws, reaction order, rate constants, '
                                    'half-life, activation energy and Arrhenius equation.',
               'Thermodynamics': 'Heat, work, internal energy, enthalpy, entropy, Gibbs free '
                                 'energy, calorimetry and spontaneity.',
               'Electrochemistry': 'Electrochemical cells, electrode potentials, Nernst equation, '
                                   'electrolysis, Faraday laws, conductivity and molar '
                                   'conductivity.',
               'Chemical Bonding and Molecular Structure': 'Ionic and covalent bonds, '
                                                           'hybridization, sigma and pi bonds, '
                                                           'VSEPR, molecular geometry, Lewis '
                                                           'structures and bond order.',
               'Some Basic Concepts of Chemistry': 'Mole concept, molar mass, stoichiometry, '
                                                   'chemical equations, limiting reagents, '
                                                   'percentage composition and quantitative '
                                                   'calculations.',
               'Structure of Atom': 'Atomic models, photons, atomic spectra, Bohr model, quantum '
                                    'numbers, orbitals, electronic configuration.',
               'Classification of Elements and Periodicity': 'Periodic table, periodic trends, '
                                                             'atomic radius, ionization energy, '
                                                             'electron affinity and '
                                                             'electronegativity.',
               'Organic Chemistry: Basic Principles': 'IUPAC nomenclature, organic reaction '
                                                      'mechanisms, inductive effects, resonance, '
                                                      'isomerism, carbocations and carbanions.',
               'Hydrocarbons': 'Alkanes, alkenes, alkynes, aromatic hydrocarbons, their '
                               'preparation, reactions and properties.',
               'Coordination Compounds': 'Coordination complexes, ligands, coordination number, '
                                         'crystal field theory, magnetic properties and isomerism.',
               'Haloalkanes and Haloarenes': 'Alkyl halides, aryl halides, nucleophilic '
                                             'substitution, SN1, SN2 and reactions of haloalkanes '
                                             'and haloarenes.',
               'Alcohols, Phenols and Ethers': 'Alcohols, phenols, ethers, their preparation, '
                                               'oxidation, dehydration, acidity and characteristic '
                                               'reactions.',
               'Aldehydes, Ketones and Carboxylic Acids': 'Carbonyl compounds, aldehydes, ketones, '
                                                          'carboxylic acids, nucleophilic '
                                                          'addition, oxidation and reduction.',
               'Amines': 'Primary, secondary and tertiary amines, basicity, diazonium salts and '
                         'reactions of nitrogen compounds.',
               'Biomolecules': 'Carbohydrates, proteins, amino acids, peptides, enzymes, vitamins, '
                               'nucleic acids and biological molecules.'},
 'Computer Science': {'Python Programming': 'Python syntax and basic programming concepts.',
                      'Lists and Tuples': 'Python lists, tuples, indexing, slicing.',
                      'Functions': 'Defining functions, arguments, parameters, return values.',
                      'SQL': 'SELECT, INSERT, UPDATE, DELETE, SQL queries.',
                      'Computer Networks': 'IP addresses, protocols, routers, network topology.'}}

from chapter_descriptions import BIOLOGY, COMPUTER_SCIENCE, MATHEMATICS, PHYSICS
DESCRIPTIONS["Biology"].update(BIOLOGY)
DESCRIPTIONS["Computer Science"].update(COMPUTER_SCIENCE)
DESCRIPTIONS["Mathematics"] = MATHEMATICS
DESCRIPTIONS["Physics"] = PHYSICS
