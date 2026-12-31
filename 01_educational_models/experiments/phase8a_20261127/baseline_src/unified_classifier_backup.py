
import json
from pathlib import Path

import joblib
import requests
import streamlit as st
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)


# =====================================================
# CONFIGURATION
# =====================================================

BASE = Path(__file__).resolve().parent.parent
MODELS = BASE / "models"

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:3b"


# =====================================================
# CHAPTER LISTS
# =====================================================

CHAPTERS = {
    "Biology": [
        "The Living World",
        "Biological Classification",
        "Plant Kingdom",
        "Animal Kingdom",
        "Morphology of Flowering Plants",
        "Anatomy of Flowering Plants",
        "Structural Organisation in Animals",
        "Cell: The Unit of Life",
        "Biomolecules",
        "Cell Cycle and Cell Division",
        "Photosynthesis in Higher Plants",
        "Respiration in Plants",
        "Plant Growth and Development",
        "Breathing and Exchange of Gases",
        "Body Fluids and Circulation",
        "Excretory Products and Their Elimination",
        "Neural Control and Coordination",
        "Chemical Coordination and Integration",
        "Reproduction",
        "Genetics and Evolution",
        "Biotechnology",
        "Ecology",
    ],

    "Chemistry": [
        "Some Basic Concepts of Chemistry",
        "Structure of Atom",
        "Classification of Elements and Periodicity",
        "Chemical Bonding and Molecular Structure",
        "Thermodynamics",
        "Equilibrium",
        "Redox Reactions",
        "Organic Chemistry: Basic Principles",
        "Hydrocarbons",
        "Solutions",
        "Electrochemistry",
        "Chemical Kinetics",
        "Coordination Compounds",
        "Haloalkanes and Haloarenes",
        "Alcohols, Phenols and Ethers",
        "Aldehydes, Ketones and Carboxylic Acids",
        "Amines",
        "Biomolecules",
    ],

    "Computer Science": [
        "Python Programming",
        "Data Types and Operators",
        "Conditional Statements",
        "Loops",
        "Functions",
        "Strings",
        "Lists and Tuples",
        "Dictionaries",
        "File Handling",
        "Data Structures",
        "Algorithms",
        "Database Management",
        "SQL",
        "Computer Networks",
        "Boolean Logic",
        "Cyber Security",
    ],
}


# =====================================================
# V3 CHAPTER DESCRIPTIONS
# =====================================================

DESCRIPTIONS = {
    "Biology": {
        "Cell: The Unit of Life":
            "Cell structure, cell membrane, nucleus, "
            "mitochondria, ribosomes, organelles.",

        "Biomolecules":
            "Proteins, amino acids, carbohydrates, "
            "lipids, enzymes, nucleic acids.",

        "Cell Cycle and Cell Division":
            "Mitosis, meiosis, interphase, "
            "chromosomes, cell division.",

        "Photosynthesis in Higher Plants":
            "Chlorophyll, light reactions, "
            "Calvin cycle, photosynthesis.",

        "Body Fluids and Circulation":
            "Blood, plasma, heart, arteries, "
            "veins, cardiac cycle.",
    },

    "Chemistry": {
        "Equilibrium": "pH, pOH, acid-base, ionic equilibrium, buffers, Ka, Kb, Ksp.",
        "Solutions": "Molarity, concentration, colligative properties.",
        "Redox Reactions": "Oxidation states, oxidation numbers, reduction.",
        "Chemical Kinetics": "Rate laws, order, half-life, first order reactions.",
        "Thermodynamics":
            "Enthalpy, entropy, heat, energy, "
            "Gibbs free energy.",

        "Electrochemistry":
            "Electrochemical cells, electrodes, "
            "electrolysis, cell potential.",

        "Chemical Bonding and Molecular Structure":
            "Ionic bonds, covalent bonds, "
            "Lewis structures, molecular geometry.",
    },

    "Computer Science": {
        "Python Programming":
            "Python syntax and basic programming concepts.",

        "Lists and Tuples":
            "Python lists, tuples, indexing, slicing.",

        "Functions":
            "Defining functions, arguments, parameters, "
            "return values.",

        "SQL":
            "SELECT, INSERT, UPDATE, DELETE, SQL queries.",

        "Computer Networks":
            "IP addresses, protocols, routers, network topology.",
    },
}


# =====================================================
# LOAD TRAINED MODELS
# =====================================================

@st.cache_resource
def load_models():

    tokenizer = AutoTokenizer.from_pretrained(
        MODELS / "mmlu_distilbert"
    )

    subject_model = (
        AutoModelForSequenceClassification.from_pretrained(
            MODELS / "mmlu_distilbert"
        )
    )

    subject_model.eval()

    math_model = joblib.load(
        MODELS /
        "jee_math_topic_balanced_logistic_regression.joblib"
    )

    physics_model = joblib.load(
        MODELS /
        "jee_physics_topic_balanced.joblib"
    )

    difficulty_model = joblib.load(
        MODELS /
        "jee_difficulty_balanced.joblib"
    )

    return (
        tokenizer,
        subject_model,
        math_model,
        physics_model,
        difficulty_model,
    )


# =====================================================
# SUBJECT CLASSIFICATION
# =====================================================

def predict_subject(question, tokenizer, model):

    inputs = tokenizer(
        question,
        return_tensors="pt",
        truncation=True,
        max_length=256,
    )

    with torch.no_grad():
        logits = model(**inputs).logits
        probabilities = torch.softmax(
            logits,
            dim=-1
        )

    index = probabilities.argmax(dim=-1).item()

    confidence = probabilities[0, index].item()

    subject = model.config.id2label[index]

    return subject, confidence


# =====================================================
# QWEN V3 CHAPTER CLASSIFICATION
# =====================================================

@st.cache_data(ttl=86400, show_spinner=False)
def predict_qwen_chapter(question, subject):

    chapters = CHAPTERS[subject]

    chapter_info = "\n".join(
        f"- {chapter}: "
        f"{DESCRIPTIONS.get(subject, {}).get(chapter, 'General chapter')}"
        for chapter in chapters
    )

    prompt = f"""
You are a careful educational chapter classifier.

Choose the chapter based on the concept NEEDED TO ANSWER, not surface words.
For pH, pOH, acid-base calculations choose Equilibrium.
For organelles or mitochondria choose Cell: The Unit of Life.
For oxidation numbers choose Redox Reactions.
For reaction rate and half-life choose Chemical Kinetics.
Prefer specific chapter labels.

Subject: {subject}

Available chapters and descriptions:
{chapter_info}

Question:
{question}

Return ONLY JSON with the exact chapter name:
{{"chapter": "chapter name"}}

The chapter must be copied exactly from the list.
Do not invent a new chapter.
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0
            },
        },
        timeout=180,
    )

    response.raise_for_status()

    result = json.loads(
        response.json()["response"]
    )

    chapter = result.get("chapter", "")

    if chapter not in chapters:
        return "Uncertain chapter"

    return chapter

@st.cache_data(ttl=86400, show_spinner=False)
def review_physics_chapter(question, ml_chapter, chapters):
    chapters = list(chapters)

    prompt = f"""
You are an expert Physics question classifier.

Identify the MAIN Physics concept required to solve the question.

Question:
{question}

Available chapters:
{chr(10).join("- " + c for c in chapters)}

Important classification rules:
- Force, mass, acceleration, F = ma, friction,
  and Newton's laws -> Newton's Laws of Motion.
- Centre of mass, system of particles, momentum
  distribution -> Centre of Mass.
- Rotational motion, torque, moment of inertia
  -> Rigid Body Dynamics.
- Electrical circuits, resistance, Ohm's law
  -> Current Electricity.
- Work, kinetic energy, potential energy, power
  -> Work Power & Energy.
- Gravitational attraction, satellites, orbital motion
  -> Gravitation.

Choose the chapter based on the question's main concept,
not on isolated keywords.

Return ONLY JSON:
{{"chapter": "exact chapter name"}}
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "qwen2.5:3b",
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
        },
        timeout=180,
    )

    response.raise_for_status()
    result = json.loads(response.json()["response"])
    reviewed_chapter = result.get("chapter", "")

    if reviewed_chapter not in chapters:
        return ml_chapter, "Trained Physics classifier"

    if reviewed_chapter == ml_chapter:
        return ml_chapter, "ML + Qwen agreement"

    return reviewed_chapter, "Qwen-reviewed Physics classifier"


@st.cache_data(ttl=86400, show_spinner=False)
def review_math_chapter(question, ml_chapter, chapters):
    chapters = list(chapters)
    prompt = f"""Classify this Mathematics question for school/JEE.
Choose based on what the question ASKS TO DO, not surface symbols.
A derivative is Differentiation/Derivatives, not Quadratic Equations.
An integral is Integration, not Quadratic Equations.
Choose ONLY an exact label from this list:
{chr(10).join('- ' + c for c in chapters)}
Question: {question}
Return ONLY JSON: {{"chapter": "exact chapter name"}}"""
    response = requests.post(OLLAMA_URL, json={
        "model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
        "format": "json", "options": {"temperature": 0, "num_predict": 100}
    }, timeout=90)
    response.raise_for_status()
    chapter = json.loads(response.json()["response"]).get("chapter", "")
    if chapter not in chapters:
        return ml_chapter, "Trained Mathematics classifier (review fallback)"
    if chapter == ml_chapter:
        return ml_chapter, "ML + Qwen agreement"
    return chapter, "Qwen-reviewed Mathematics classifier"


# =====================================================
# DIFFICULTY CLASSIFICATION
# =====================================================

def predict_difficulty(question, difficulty_model):

    return difficulty_model.predict([question])[0]


# =====================================================
# ANSWER GENERATION USING QWEN
# =====================================================

from answer_generator import generate_answer as local_generate_answer


def generate_answer(question, subject, chapter, difficulty):
    return local_generate_answer(
        question=question,
        subject=subject,
        chapter=chapter,
        difficulty=difficulty,
        class_level="Class 11-12 / JEE / NEET / General",
    )


# =====================================================
# STREAMLIT USER INTERFACE
# =====================================================

st.set_page_config(
    page_title="RoboVaani Educational AI",
    page_icon="📚",
    layout="centered",
)

st.title("📚 RoboVaani Educational AI")

st.subheader(
    "Unified Question Classification and Answer Generation"
)

st.write(
    "Enter an educational question to predict its "
    "subject, chapter and difficulty, then generate "
    "a step-by-step explanation."
)


# =====================================================
# QUESTION INPUT
# =====================================================

question = st.text_area(
    "Enter your educational question",
    placeholder=(
        "Example: What is the derivative "
        "of x squared plus 3x?"
    ),
    height=140,
)


# =====================================================
# CLASSIFY QUESTION
# =====================================================

if st.button("🔍 Classify Question", type="primary"):

    if not question.strip():
        st.warning("Please enter a question.")

    else:
        # Clear previous classification when starting a new one.
        st.session_state.pop(
            "last_classification",
            None
        )
        st.session_state.pop(
            "generated_answer",
            None
        )

        try:
            with st.spinner(
                "Classifying your question..."
            ):

                (
                    tokenizer,
                    subject_model,
                    math_model,
                    physics_model,
                    difficulty_model,
                ) = load_models()

                subject, confidence = predict_subject(
                    question,
                    tokenizer,
                    subject_model,
                )

                if subject == "Mathematics":

                    ml_chapter = math_model.predict([question])[0]
                    try:
                        chapter, chapter_method = review_math_chapter(
                            question, ml_chapter,
                            tuple(str(c) for c in math_model.classes_),
                        )
                    except (requests.RequestException, ValueError, KeyError):
                        chapter = ml_chapter
                        chapter_method = "Trained Mathematics classifier (fallback)"

                elif subject == "Physics":

                    ml_chapter = physics_model.predict(
                        [question]
                    )[0]

                    chapter, chapter_method = review_physics_chapter(
                        question,
                        ml_chapter,
                        tuple(str(c) for c in physics_model.classes_),
                    )

                else:

                    chapter = predict_qwen_chapter(
                        question,
                        subject,
                    )

                    chapter_method = (
                        "Qwen V3 zero-shot classifier"
                    )

                difficulty = predict_difficulty(
                    question,
                    difficulty_model,
                )

                st.session_state[
                    "last_classification"
                ] = {
                    "question": question,
                    "subject": subject,
                    "chapter": chapter,
                    "difficulty": difficulty,
                    "confidence": confidence,
                    "chapter_method": chapter_method,
                }

        except requests.exceptions.RequestException:
            st.error(
                "Cannot connect to Ollama. "
                "Make sure Ollama is running and "
                "the required Qwen models are installed."
            )

        except Exception as error:
            st.error(
                f"Classification failed: {error}"
            )


# =====================================================
# DISPLAY CLASSIFICATION RESULTS
# =====================================================

if "last_classification" in st.session_state:

    info = st.session_state[
        "last_classification"
    ]

    st.success("Classification complete!")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Subject",
            info["subject"]
        )

        st.metric(
            "Difficulty",
            info["difficulty"]
        )

    with col2:
        st.metric(
            "Subject confidence",
            f"{info['confidence'] * 100:.2f}%"
        )

        st.metric(
            "Chapter",
            info["chapter"]
        )

    st.caption(
        f"Chapter method: "
        f"{info['chapter_method']}"
    )

    st.info(
        "Difficulty prediction is experimental. "
        "The current model achieved 52.38% "
        "test accuracy."
    )

    if info["chapter_method"] == (
        "Qwen V3 zero-shot classifier"
    ):
        st.warning(
            "Qwen V3 was evaluated on a small "
            "30-question development dataset. "
            "Its predictions require further validation."
        )

    if info["chapter"] == "Uncertain chapter":
        st.warning(
            "The model could not select a valid "
            "chapter. Answer generation can still proceed."
        )


# =====================================================
# ANSWER GENERATION INTERFACE
# =====================================================

st.divider()

st.header("🤖 RoboVaani AI Answer Generation")

if "last_classification" in st.session_state:

    info = st.session_state[
        "last_classification"
    ]

    st.write("Question:")
    st.info(info["question"])

    if st.button("✨ Generate Answer"):

        try:
            with st.spinner(
                "Generating step-by-step answer..."
            ):

                answer = generate_answer(
                    info["question"],
                    info["subject"],
                    info["chapter"],
                    info["difficulty"],
                )

                st.session_state[
                    "generated_answer"
                ] = answer

        except requests.exceptions.RequestException:
            st.error(
                "Could not connect to Ollama. "
                "Check that the local model is running."
            )

        except Exception as error:
            st.error(
                f"Answer generation failed: {error}"
            )

    if "generated_answer" in st.session_state:

        st.subheader("AI Generated Answer")

        st.markdown(
            st.session_state["generated_answer"]
        )

        st.warning(
            "AI-generated answers may contain errors. "
            "Verify important facts and calculations."
        )

else:

    st.info(
        "First classify a question to enable "
        "AI answer generation."
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "RoboVaani Educational AI | "
    "DistilBERT + Logistic Regression + Qwen2.5"
)
