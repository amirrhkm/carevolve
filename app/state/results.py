"""The loaded models (shared) and this session's engine answers."""
import streamlit as st

from carevolve import engine as rec
from carevolve import services as ah
from carevolve.config import MODEL_DIR
from state.keys import RESULTS_KEY
from state.session import skills


@st.cache_resource(show_spinner="Loading the models (first time only)...")
def load_assets():
    """The trained models and tables (Phases 5-8), loaded once for all students and pages."""
    return rec.load_app_assets()


@st.cache_resource(show_spinner=False)
def load_skill_table():
    return ah.skill_table(load_assets()["features"])


@st.cache_resource(show_spinner=False)
def load_catalogue():
    """The skills the studio offers (the same 436 as the search box), with what it needs to search and sort them."""
    return ah.studio_catalogue(load_skill_table(), load_assets())


@st.cache_resource(show_spinner=False)
def offered():
    return frozenset(load_skill_table().label)


@st.cache_resource(show_spinner=False)
def figures():
    """The tested results saved with the models (read, never typed again)."""
    return ah.research_figures(MODEL_DIR)

# The engine's answers are kept in the student's own session only (15 Dec 2026). They used to be in st.cache_data,
# which keeps them in the server's memory for every session, keyed by a student's skills, after the page is closed;
# About says the skills are forgotten when the page is closed, and the brief asks for nothing to be cached across
# sessions. A few recent skill sets are kept, so moving between screens does not run the models again.
SESSION_RESULTS = 6


def _remember(key, work, spinner=None):
    memo = st.session_state.setdefault(RESULTS_KEY, {})
    if key not in memo:
        if spinner:
            with st.spinner(spinner):
                memo[key] = work()
        else:
            memo[key] = work()
        while len(memo) > SESSION_RESULTS:
            memo.pop(next(iter(memo)))
    return memo[key]


def result_for(skill_tuple):
    """The engine's answer for one set of skills (careers, skill gaps, jobs beyond IT) and the career cards."""
    def work():
        a = load_assets()
        result = rec.recommend(list(skill_tuple), a)
        return {"result": result, "cards": ah.career_cards(result, list(skill_tuple), a)}
    return _remember(("result", skill_tuple), work, "Finding your careers...")


def current_result():
    # A new skill list shows "Finding your careers..." here. The fixed slot keeps the elements after it in
    # place, so the screen is updated in place (open panels and the scroll position stay).
    with st.container():
        return result_for(tuple(sorted(skills())))


def gaps_for(skill_tuple, role, group):
    """Both gap lists for any IT career (the engine's skill_gap, same lengths as for the top 3: 10 and 5)."""
    def work():
        a = load_assets()
        cols, _ = rec.skill_columns(list(skill_tuple), a["features"])
        full = rec.expand_skills(cols, a["implies"])
        return {kind: rec.skill_gap(role, group, full, a, n=10 if i == 0 else 5, kinds=types)
                for i, (kind, types) in enumerate(rec.GAP_KINDS.items())}
    return _remember(("gaps", skill_tuple, role, group), work)


def career_gaps(opt):
    """The two gap lists for a career option: from the cached result for the top 3, computed for any other career."""
    res = current_result()["result"]
    if opt["rank"] is not None and opt["career"] in res["gaps"]:
        return res["gaps"][opt["career"]]
    return gaps_for(tuple(sorted(skills())), opt["role"], opt["group"])
