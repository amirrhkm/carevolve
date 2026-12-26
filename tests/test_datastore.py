"""The data source: files and PostgreSQL must give the engine the same data, and a broken database must not be hidden.

The equivalence tests need a seeded database: set CAREVOLVE_TEST_DB=1 and the PG* variables (tests/db_tests.sh).
"""
import os
import unittest
import warnings
from unittest import mock

import numpy as np
import pandas as pd

from carevolve.config import MODEL_DIR
from carevolve.data import store
from carevolve.data.assets import load_app_assets
from carevolve.data.role_data import load_role_data
from carevolve.data.tables import TABLES
from carevolve.services.research import research_figures

HAS_DB = os.environ.get("CAREVOLVE_TEST_DB") == "1"


def source(name):
    return mock.patch.dict(os.environ, {"CAREVOLVE_DATA_SOURCE": name})


class SourceChoice(unittest.TestCase):
    def test_files_is_the_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(store.source(), "files")

    def test_unknown_source_is_refused(self):
        with source("database"), self.assertRaises(ValueError):
            store.source()

    def test_unreachable_database_is_an_error_not_a_fallback(self):
        with mock.patch.dict(os.environ, {"CAREVOLVE_DATA_SOURCE": "db", "PGHOST": "127.0.0.1", "PGPORT": "1",
                                          "PGPASSWORD": "x"}):
            with self.assertRaises(Exception):
                store.table("skill_feature")


class PublishedFigures(unittest.TestCase):
    def test_every_quoted_result_has_a_value(self):
        fig = research_figures(MODEL_DIR)
        self.assertEqual(
            (fig["popular_skills_recall"], fig["gap_recall_right_career"], fig["other_jobs_top3"],
             fig["other_jobs_baseline"], fig["ai_ads_outside_it"], fig["data_ads_outside_it"]),
            (28, 40, "33-48", 19, 52, 75))


@unittest.skipUnless(HAS_DB, "no database: see tests/db_tests.sh")
class DatabaseMatchesFiles(unittest.TestCase):
    def setUp(self):
        catch = warnings.catch_warnings()
        catch.__enter__()
        self.addCleanup(catch.__exit__, None, None, None)
        warnings.filterwarnings("error", "Mismatched null-like", FutureWarning)    # None is not NaN here

    def test_every_table(self):
        for name, spec in TABLES.items():
            with self.subTest(table=name):
                with source("files"):
                    files = store.table(name)
                with source("db"):
                    db = store.table(name)
                pd.testing.assert_frame_equal(db, files, check_exact=True)

    def test_role_data(self):
        with source("files"):
            X, rows, features, roles = load_role_data()
        with source("db"):
            X2, rows2, features2, roles2 = load_role_data()
        self.assertEqual(roles2, roles)
        self.assertEqual((X != X2).nnz, 0)
        pd.testing.assert_frame_equal(rows2, rows)
        pd.testing.assert_frame_equal(features2, features)

    def test_app_assets(self):
        with source("files"):
            a, figures = load_app_assets(), research_figures(MODEL_DIR)
        with source("db"):
            b, figures2 = load_app_assets(), research_figures(MODEL_DIR)
        self.assertEqual(a.keys(), b.keys())
        self.assertEqual(figures2, {k: list(v) if isinstance(v, tuple) else v for k, v in figures.items()})
        for key, value in a.items():
            with self.subTest(asset=key):
                same(self, value, b[key])


def same(test, x, y):
    if isinstance(x, pd.DataFrame):
        pd.testing.assert_frame_equal(y, x)
    elif isinstance(x, pd.Series):
        pd.testing.assert_series_equal(y, x)
    elif isinstance(x, np.ndarray):
        np.testing.assert_array_equal(y, x)
    elif isinstance(x, dict):
        test.assertEqual(x.keys(), y.keys())
        for k in x:
            same(test, x[k], y[k])
    elif isinstance(x, (str, int, float, bool, type(None), list, tuple, set)):
        test.assertEqual(y, x)
    else:
        test.assertIs(type(y), type(x))       # model objects: loaded from the same files


if __name__ == "__main__":
    unittest.main()
