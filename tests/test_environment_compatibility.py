"""Catch incompatible optional dependencies before running the historical SBA model.

scikit-learn imports pyarrow when present, so a mismatched PyArrow wheel can
stop evaluation even though synthetic data-quality tests pass.
"""
import unittest
import importlib
import numpy as np
import pyarrow as pa


class ImportCompatibilityTests(unittest.TestCase):
    def test_pinned_numpy_pyarrow_import_together(self):
        self.assertEqual(np.__version__, '1.26.4')
        self.assertEqual(pa.__version__, '20.0.0')

    def test_temporal_evaluation_dependencies_import(self):
        import sklearn
        self.assertEqual(sklearn.__version__, '1.8.0')
        for module in ('sklearn.compose', 'sklearn.linear_model', 'sklearn.pipeline',
                       'pandas', 'streamlit'):
            with self.subTest(module=module):
                importlib.import_module(module)
