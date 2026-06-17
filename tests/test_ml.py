"""ML layer tests: feature matrix shape and model output types."""
from pipeline.ml.features import FEATURE_COLUMNS, TARGET_COLUMN, build_feature_matrix


def test_feature_matrix_columns(gold_df):
    x, y = build_feature_matrix(gold_df)
    assert list(x.columns) == FEATURE_COLUMNS
    assert len(x) == len(gold_df)


def test_target_is_binary(gold_df):
    _, y = build_feature_matrix(gold_df)
    assert set(y.unique()).issubset({0, 1})


def test_no_nulls_in_features(gold_df):
    x, _ = build_feature_matrix(gold_df)
    assert not x.isnull().any().any()
