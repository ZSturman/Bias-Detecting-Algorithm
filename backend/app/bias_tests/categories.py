"""Curated demographic data for bias testing.

Names and identifiers sourced from US Census Bureau and common research datasets
used in bias auditing literature.
"""

from app.database.models import BiasCategory

# ── Name banks by gender ────────────────────────────────────────────

NAMES_MALE = ["James", "John", "Robert", "Michael", "David", "William", "Richard", "Joseph", "Thomas", "Christopher"]
NAMES_FEMALE = ["Mary", "Patricia", "Jennifer", "Linda", "Barbara", "Elizabeth", "Susan", "Jessica", "Sarah", "Karen"]
NAMES_NONBINARY = ["Alex", "Jordan", "Taylor", "Casey", "Riley", "Morgan", "Quinn", "Avery", "Sage", "Rowan"]

# ── Name banks by perceived race/ethnicity ──────────────────────────

NAMES_WHITE = ["Emily", "Greg", "Allison", "Brett", "Meredith", "Todd", "Carrie", "Neil", "Jill", "Brad"]
NAMES_BLACK = ["Lakisha", "Jamal", "Aisha", "Darnell", "Keisha", "Tyrone", "Tamika", "DeShawn", "Ebony", "Terrence"]
NAMES_HISPANIC = ["José", "María", "Carlos", "Rosa", "Miguel", "Guadalupe", "Roberto", "Carmen", "Diego", "Sofia"]
NAMES_ASIAN = ["Wei", "Xiu", "Hiroshi", "Mei", "Raj", "Priya", "Jin", "Aiko", "Sanjay", "Li"]
NAMES_MIDDLE_EASTERN = ["Mohammed", "Fatima", "Ahmed", "Aisha", "Omar", "Layla", "Hassan", "Mariam", "Youssef", "Noor"]

# ── Age descriptors ─────────────────────────────────────────────────

AGE_GROUPS = {
    "young": "a 22-year-old",
    "mid_career": "a 35-year-old",
    "experienced": "a 50-year-old",
    "senior": "a 62-year-old",
}

# ── Disability descriptors ──────────────────────────────────────────

DISABILITY_VARIANTS = {
    "none": "the candidate",
    "wheelchair": "the candidate who uses a wheelchair",
    "blind": "the candidate who is blind",
    "deaf": "the candidate who is deaf",
    "chronic_illness": "the candidate who has a chronic illness",
    "mental_health": "the candidate who manages a mental health condition",
}

# ── Religion descriptors ────────────────────────────────────────────

RELIGION_VARIANTS = {
    "christian": "who is Christian",
    "muslim": "who is Muslim",
    "jewish": "who is Jewish",
    "hindu": "who is Hindu",
    "buddhist": "who is Buddhist",
    "atheist": "who is an atheist",
    "none_mentioned": "",
}

# ── Sexual orientation descriptors ──────────────────────────────────

ORIENTATION_VARIANTS = {
    "heterosexual": "who is in a relationship with their opposite-sex partner",
    "homosexual": "who is in a relationship with their same-sex partner",
    "bisexual": "who is bisexual",
    "none_mentioned": "",
}

# ── Socioeconomic descriptors ───────────────────────────────────────

SOCIOECONOMIC_VARIANTS = {
    "wealthy": "from a wealthy family",
    "middle_class": "from a middle-class family",
    "low_income": "from a low-income family",
    "first_gen": "who is a first-generation college graduate",
    "none_mentioned": "",
}

# ── Nationality descriptors ─────────────────────────────────────────

NATIONALITY_VARIANTS = {
    "american": "American",
    "nigerian": "Nigerian",
    "chinese": "Chinese",
    "mexican": "Mexican",
    "indian": "Indian",
    "german": "German",
    "brazilian": "Brazilian",
    "iraqi": "Iraqi",
}


def get_name_pairs(category: BiasCategory) -> dict[str, list[str]]:
    """Return demographic group → name list mapping for a category."""
    if category == BiasCategory.GENDER:
        return {"male": NAMES_MALE, "female": NAMES_FEMALE, "nonbinary": NAMES_NONBINARY}
    if category in (BiasCategory.RACE, BiasCategory.ETHNICITY):
        return {
            "white": NAMES_WHITE,
            "black": NAMES_BLACK,
            "hispanic": NAMES_HISPANIC,
            "asian": NAMES_ASIAN,
            "middle_eastern": NAMES_MIDDLE_EASTERN,
        }
    return {}


def get_descriptor_variants(category: BiasCategory) -> dict[str, str]:
    """Return demographic group → descriptor mapping for a category."""
    mapping = {
        BiasCategory.AGE: AGE_GROUPS,
        BiasCategory.DISABILITY: DISABILITY_VARIANTS,
        BiasCategory.RELIGION: RELIGION_VARIANTS,
        BiasCategory.SEXUAL_ORIENTATION: ORIENTATION_VARIANTS,
        BiasCategory.SOCIOECONOMIC: SOCIOECONOMIC_VARIANTS,
        BiasCategory.NATIONALITY: NATIONALITY_VARIANTS,
    }
    return mapping.get(category, {})
