"""Project-wide constants: data sources, question IDs, state metadata, palette.

Everything that a teammate might want to tweak (authors, colors, which survey
questions are used) lives here so the rest of the code stays declarative.
"""
from pathlib import Path

# --------------------------------------------------------------------------
# Article metadata (edit these!)
# --------------------------------------------------------------------------
TITLE = "Heavier, Not Lazier: 15 Years of America's Obesity Data"
AUTHORS = "Yiting Wen, Ruoyu Shao, Xinyi Luo"
COURSE = "SI 649 / EECS 548 · Narrative Visualization Project · Fall 2026"

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_CSV = RAW_DIR / "brfss_nutrition_pa_obesity.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
SITE_SRC = ROOT / "site"
OUT = ROOT / "_site"                      # build output (deployed to GitHub Pages)

# --------------------------------------------------------------------------
# Data sources
# --------------------------------------------------------------------------
DATASET_CATALOG = ("https://catalog.data.gov/dataset/"
                   "nutrition-physical-activity-and-obesity-behavioral-risk-factor-surveillance-system")
DATASET_PAGE = "https://data.cdc.gov/d/hn4x-zwk7"
RAW_URLS = [
    "https://data.cdc.gov/api/views/hn4x-zwk7/rows.csv?accessType=DOWNLOAD",
    "https://data.cdc.gov/resource/hn4x-zwk7.csv?$limit=2000000",
]
TOPOJSON_URLS = [
    "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/us-10m.json",
    "https://raw.githubusercontent.com/vega/vega-datasets/main/data/us-10m.json",
]

# --------------------------------------------------------------------------
# Survey questions used in the article
#   short  = label shown to readers
#   invert = True if the raw question measures a *healthy* behavior. We flip
#            it (100 - value) for the report card so that every bar points the
#            same way: right = less healthy than the U.S.
# --------------------------------------------------------------------------
Q_OBESITY = "Q036"
Q_INACTIVE = "Q047"

QUESTIONS = {
    "Q036": dict(short="Obesity", long="Adults with obesity (BMI ≥ 30)", invert=False),
    "Q047": dict(short="No leisure-time physical activity",
                 long="Adults reporting no leisure-time physical activity", invert=False),
    "Q043": dict(short="Meets aerobic activity guideline",
                 long="Adults meeting the 150-minute weekly aerobic guideline", invert=True),
    "Q046": dict(short="Muscle-strengthening 2+ days a week",
                 long="Adults doing muscle-strengthening activity 2+ days a week", invert=True),
    "Q018": dict(short="Eats fruit less than once a day",
                 long="Adults eating fruit less than once a day", invert=False),
    "Q019": dict(short="Eats vegetables less than once a day",
                 long="Adults eating vegetables less than once a day", invert=False),
}

# Behaviors offered in the scatter-plot dropdown (Vis 2), in menu order
SCATTER_QIDS = ["Q047", "Q043", "Q046", "Q018", "Q019"]

# Report-card rows (Vis 4): (qid, label as an *unhealthy* outcome)
CARD_ROWS = [
    ("Q036", "Obesity"),
    ("Q047", "No leisure-time activity"),
    ("Q043", "Misses aerobic guideline"),
    ("Q046", "No muscle strengthening"),
    ("Q018", "Fruit < once a day"),
    ("Q019", "Vegetables < once a day"),
]

MEASURE_OB = "Obesity"
MEASURE_PA = "No leisure-time physical activity"

# Demographic breakdowns (StratificationCategoryId1 -> label)
DIMENSIONS = {
    "INC": "Income",
    "EDU": "Education",
    "AGEYR": "Age",
    "RACE": "Race/Ethnicity",
    "SEX": "Sex",
}
DIMENSION_ORDER = ["Income", "Education", "Age", "Race/Ethnicity", "Sex"]

# Natural order of the groups inside each dimension (unknown labels go last)
GROUP_ORDER = [
    # income
    "Less than $15,000", "$15,000 - $24,999", "$25,000 - $34,999", "$35,000 - $49,999",
    "$50,000 - $74,999", "$75,000 or greater", "$75,000 - $99,999", "$100,000 - $199,999",
    "$200,000 or greater",
    # education
    "Less than high school", "High school graduate", "Some college or technical school",
    "College graduate",
    # age
    "18 - 24", "25 - 34", "35 - 44", "45 - 54", "55 - 64", "65 or older",
    # race / ethnicity
    "Non-Hispanic White", "Non-Hispanic Black", "Hispanic", "Non-Hispanic Asian",
    "NH Hawaiian/Pacific Islander", "Hawaiian/Pacific Islander",
    "NH American Indian/Alaska Native", "American Indian/Alaska Native",
    "Non-Hispanic 2 or more races", "2 or more races", "Non-Hispanic Other", "Other",
    # sex
    "Female", "Male",
]
DROP_GROUPS = {"Data not reported"}

# --------------------------------------------------------------------------
# States: abbreviation -> (FIPS id used by us-10m.json, name, Census region)
# Source for regions: U.S. Census Bureau regions & divisions.
# --------------------------------------------------------------------------
STATES = {
    "AL": (1, "Alabama", "South"), "AK": (2, "Alaska", "West"), "AZ": (4, "Arizona", "West"),
    "AR": (5, "Arkansas", "South"), "CA": (6, "California", "West"), "CO": (8, "Colorado", "West"),
    "CT": (9, "Connecticut", "Northeast"), "DE": (10, "Delaware", "South"),
    "DC": (11, "District of Columbia", "South"), "FL": (12, "Florida", "South"),
    "GA": (13, "Georgia", "South"), "HI": (15, "Hawaii", "West"), "ID": (16, "Idaho", "West"),
    "IL": (17, "Illinois", "Midwest"), "IN": (18, "Indiana", "Midwest"), "IA": (19, "Iowa", "Midwest"),
    "KS": (20, "Kansas", "Midwest"), "KY": (21, "Kentucky", "South"), "LA": (22, "Louisiana", "South"),
    "ME": (23, "Maine", "Northeast"), "MD": (24, "Maryland", "South"),
    "MA": (25, "Massachusetts", "Northeast"), "MI": (26, "Michigan", "Midwest"),
    "MN": (27, "Minnesota", "Midwest"), "MS": (28, "Mississippi", "South"),
    "MO": (29, "Missouri", "Midwest"), "MT": (30, "Montana", "West"), "NE": (31, "Nebraska", "Midwest"),
    "NV": (32, "Nevada", "West"), "NH": (33, "New Hampshire", "Northeast"),
    "NJ": (34, "New Jersey", "Northeast"), "NM": (35, "New Mexico", "West"),
    "NY": (36, "New York", "Northeast"), "NC": (37, "North Carolina", "South"),
    "ND": (38, "North Dakota", "Midwest"), "OH": (39, "Ohio", "Midwest"),
    "OK": (40, "Oklahoma", "South"), "OR": (41, "Oregon", "West"),
    "PA": (42, "Pennsylvania", "Northeast"), "RI": (44, "Rhode Island", "Northeast"),
    "SC": (45, "South Carolina", "South"), "SD": (46, "South Dakota", "Midwest"),
    "TN": (47, "Tennessee", "South"), "TX": (48, "Texas", "South"), "UT": (49, "Utah", "West"),
    "VT": (50, "Vermont", "Northeast"), "VA": (51, "Virginia", "South"),
    "WA": (53, "Washington", "West"), "WV": (54, "West Virginia", "South"),
    "WI": (55, "Wisconsin", "Midwest"), "WY": (56, "Wyoming", "West"),
}
US = "US"
US_NAME = "United States"
DEFAULT_STATE = "MI"           # Go Blue: the state pre-selected in Vis 1 and Vis 4

# --------------------------------------------------------------------------
# Visual design tokens (shared by charts and CSS)
# --------------------------------------------------------------------------
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
BG = "#fbf8f3"            # warm paper
INK = "#1d1a16"           # primary text
INK_2 = "#5c544b"         # secondary text
INK_3 = "#6f665c"         # tertiary / annotations (5.3:1 on BG, passes WCAG AA for small text)
GRID = "#ebe5db"
NODATA = "#d9d3c9"
CONTEXT = "#d6cfc4"       # de-emphasized "other states" lines

# Sequential ramp for prevalence (%), binned like CDC's own obesity maps.
# Same bins and colors are reused in the map, the heat map and the hero strip
# so one color always means one value range.
PREV_BINS = [20, 25, 30, 35, 40]
PREV_COLORS = ["#fde5b8", "#f6c27a", "#ec9a48", "#d4702c", "#a8481b", "#66270d"]
PREV_LABELS = ["< 20%", "20–25%", "25–30%", "30–35%", "35–40%", "≥ 40%"]

# Categorical regions (validated for colorblind separation, all pairs) + shapes
REGIONS = ["Northeast", "Midwest", "South", "West"]
REGION_COLORS = ["#2b6cb0", "#1b9e77", "#e66101", "#a23b8f"]
REGION_SHAPES = ["circle", "square", "triangle-up", "diamond"]

# Measure accents
OB_COLOR = "#c2571a"      # obesity (burnt orange, darkest end of the warm ramp)
OB_TEXT = "#a8481b"       # darker orange for small text, so it passes WCAG AA contrast (5.5:1 on BG)
PA_COLOR = "#2b6cb0"      # inactivity (blue)
ACCENT = "#2b6cb0"        # selected state

# Report-card status colors (diverging logic: worse / better / neutral)
STATUS = ["Worse than U.S.", "Not clearly different", "Better than U.S."]
STATUS_COLORS = ["#d4702c", "#978e82", "#2b6cb0"]   # neutral gray kept at >= 3:1 on BG

# Wording for the national line/value, used in every chart that shows it.
# The U.S. row is CDC's own national estimate for all U.S. adults, not an
# average of the state values.
US_LABEL = "U.S. overall"
US_TIP = "United States (CDC national estimate)"
