"""Load the trained models and tables the app needs, once."""
import joblib
import pandas as pd

from carevolve.config import MODEL_DIR, PROCESSED_DIR, ROLE_MASCO, TABLE_DIR
from carevolve.data.role_data import load_role_data
from carevolve.domain import roles as rl
from carevolve.domain.scoring import DEFAULT_RANKER, RECENT_START, implied_skills, target_shares

RANKER_FILE = MODEL_DIR / "08_gap_ranker.json"   # the ranker chosen in Phase 8 Step 4 (the app uses it when present)

OTHER_FILE = MODEL_DIR / "08_other_jobs.joblib"   # the non-IT lookup built in Phase 8 Step 5 (used when present)


# ---------------------------------------------------------------- the app copy
def load_app_assets():
    """Everything the prototype needs, built from all data (Phases 5-7 outputs)."""
    import xgboost as xgb
    X, rows, feats, roles = load_role_data()
    model = xgb.XGBClassifier()
    model.load_model(MODEL_DIR / "07_role_model.json")
    specs = joblib.load(MODEL_DIR / "07_specialisations.joblib")
    ads = pd.read_parquet(PROCESSED_DIR / "07_ad_specialisations.parquet")
    assert (ads.vac_key.values == rows.vac_key.values).all()
    end = str(pd.to_datetime(rows.date).max().date())
    shares = target_shares(X, rows, ads.specialisation.values, RECENT_START, end)
    shap = pd.read_parquet(PROCESSED_DIR / "07_skill_role_shap.parquet")[["role", "col", "push_when_present"]]
    market = pd.read_parquet(PROCESSED_DIR / "06_market_skill_gaps.parquet")
    related = pd.read_parquet(PROCESSED_DIR / "05_related_skills.parquet")
    implies = implied_skills(X, rl.split_index(rows, "train"))
    spec_out = pd.read_parquet(PROCESSED_DIR / "07_specialisation_outlook.parquet")
    import json
    ranker = json.loads(RANKER_FILE.read_text())["ranker"] if RANKER_FILE.exists() else DEFAULT_RANKER
    other = joblib.load(OTHER_FILE) if OTHER_FILE.exists() else None
    # for the app (Phase 9): what sets each career apart (Phase 7 Step 6), its yearly demand (Phase 7 Step 7), MASCO titles
    spec_info = pd.read_csv(TABLE_DIR / "07_specialisation_names.csv", dtype={"ISCO": str}).set_index("specialisation")
    dem = pd.read_parquet(PROCESSED_DIR / "07_specialisation_demand.parquet").assign(year=lambda d: pd.to_datetime(d.period).dt.year)
    spec_yearly = dem.groupby(["specialisation", "year"])[["ads", "total"]].sum().reset_index()
    spec_yearly["share_%"] = 100 * spec_yearly.ads / spec_yearly.total
    # yearly share of IT ads for every skill (Phase 9 small charts): the mean over the periods of its Phase 6 forecast
    # series, so 2025 matches the outlook table, or over its monthly shares when it was too rare to forecast
    sm = pd.read_parquet(PROCESSED_DIR / "04_skill_month.parquet", columns=["skill", "date", "share"])
    by_month = sm.assign(year=sm.date.dt.year).groupby(["skill", "year"])["share"].mean()
    ser = pd.read_parquet(PROCESSED_DIR / "06_series.parquet", columns=["name", "kind", "year", "y"])
    by_series = ser[ser.kind == "skill"].groupby(["name", "year"])["y"].mean().rename_axis(["skill", "year"])
    skill_yearly = by_series.combine_first(by_month).rename("share_%").reset_index()
    from carevolve.data.esco import cached_isco_titles
    masco_titles = {code: title for code, title in ROLE_MASCO.values()}
    masco_titles.update({k: v for k, v in cached_isco_titles().items() if v})
    return {"spec_info": spec_info, "spec_yearly": spec_yearly, "skill_yearly": skill_yearly, "masco_titles": masco_titles, "other_jobs": other, "model": model, "features": feats, "roles": roles, "specs": specs, "shares": shares, "push": shap,
            "market": market, "related": related, "implies": implies, "spec_outlook": spec_out, "ranker": ranker,
            "recent": f"{RECENT_START[:4]} - {end[:7]}", "ads": len(rows),
            "period": (str(pd.to_datetime(rows.date).min().date())[:7], end[:7])}
