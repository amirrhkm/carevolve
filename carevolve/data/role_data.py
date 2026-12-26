"""Load the vacancy x skill matrix the role model uses (Phase 7)."""
import numpy as np
import pandas as pd
import scipy.sparse as sp

from carevolve.config import PROCESSED_DIR


def load_role_data():
    """Return (X, rows, features, roles).

    X        : CSR matrix, one row per vacancy (copies left out), one 0/1 column per student-enterable skill.
    rows     : vacancy key, date, year, split, occupation code, role name and label y (row i of X).
    features : one row per column of X (skill id, English label, type, group).
    roles    : role names in label order (roles[y] is the name of label y).
    """
    X = sp.load_npz(PROCESSED_DIR / "04_role_X.npz").tocsr().astype(np.float32)
    rows = pd.read_parquet(PROCESSED_DIR / "04_role_rows.parquet").sort_values("row").reset_index(drop=True)
    features = pd.read_parquet(PROCESSED_DIR / "04_role_features.parquet").sort_values("col").reset_index(drop=True)
    assert X.shape == (len(rows), len(features)) and (rows.row.values == np.arange(len(rows))).all()
    roles = rows.drop_duplicates("y").set_index("y").role.sort_index().tolist()
    rows["split"] = rows["split"].astype(str)
    return X, rows, features, roles
