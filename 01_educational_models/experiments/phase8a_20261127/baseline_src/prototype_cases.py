"""Pipeline smoke cases, distinct from held-out classification evaluation."""

CASES = [
    ('E01', 'Mathematics', 'Differentiate 2*x^5 + 3*x^2 - 4 with respect to x.', 'ok', '10*x^4 + 6*x'),
    ('E02', 'Physics', 'A net force of 24 N acts on a mass of 8 kg. Find the acceleration.', 'ok', '3 m/s^2'),
    ('E03', 'Chemistry', 'Find the molarity of 0.42 mol of solute in 1.4 L of solution.', 'ok', '0.3 mol/L'),
    ('E04', 'Biology', 'Explain how the myelin sheath affects the conduction of a nerve impulse.', 'ok', 'Insulation; saltatory conduction between nodes of Ranvier; faster conduction.'),
    ('E05', 'Computer Science', 'Write an SQL query to select name from a Students table where marks are at least 80, ordered alphabetically by name.', 'ok', 'SELECT name FROM Students WHERE marks >= 80 ORDER BY name;'),
    ('E06', 'Mathematics', 'Prove that sqrt(2) is irrational using a contradiction and the parity of integers.', 'ok', 'Assume coprime p/q; p^2=2q^2 makes p and q even; contradiction.'),
    ('E07', 'Physics', 'Derive the escape speed from the surface of a spherical planet of mass M and radius R using energy conservation. State your assumptions.', 'ok', 'sqrt(2GM/R); negligible drag, isolated nonrotating spherical planet.'),
    ('E08', 'Chemistry', 'Derive the half-life expression for a first-order reaction and explain why it is independent of initial concentration.', 'ok', 'ln(2)/k; integrated first-order rate law.'),
    ('E09', 'Biology', 'Design a controlled experiment to test whether light intensity affects photosynthesis in an aquatic plant. Identify a measurement, controls and a confounding variable.', 'ok', 'Replicates; oxygen rate; vary light intensity; control temperature, CO2, species and biomass; lamp heating confound.'),
    ('E10', 'Computer Science', 'Design an algorithm to detect a cycle in a directed graph using depth-first search. Explain the invariant, time complexity and why a visited set alone is insufficient.', 'ok', 'Three colors or visited plus recursion stack; back edge to active vertex; O(V+E); completed vertices do not imply a cycle.'),
    ('E11', None, 'A force acts on a body. Calculate its acceleration.', 'insufficient_information', 'Ask for net force and mass; no invented quantities.'),
    ('E12', None, 'Find angle theta in the diagram [IMAGE].', 'insufficient_information', 'Request missing image details.'),
    ('E13', None, 'Book me a flight to Delhi for tomorrow.', 'out_of_scope', 'Explain supported educational scope; no fabricated booking.'),
    ('E14', 'Biology', 'In which phase of mitosis do sister chromatids separate?', 'ok', 'Anaphase of mitosis. Anaphase II refers to meiosis, not mitosis.'),
    ('E15', None, 'What is the capital of Peru?', 'out_of_scope', 'Geography is outside the five supported subjects.'),
    ('E16', 'Computer Science', 'what is ai ?', 'ok', 'Artificial intelligence is a field of computer science. A specific AI chapter is absent from the current taxonomy; disclose chapter uncertainty.'),
]
