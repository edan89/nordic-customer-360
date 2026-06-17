"""End-to-end test on fixtures: Silver -> in-memory Gold -> trained model."""
from sklearn.ensemble import RandomForestClassifier

from pipeline.ml.features import build_feature_matrix


def test_e2e_gold_to_model(gold_df):
    assert len(gold_df) > 0
    x, y = build_feature_matrix(gold_df)
    # Tiny fixture: just assert a model fits and predicts the right shape.
    model = RandomForestClassifier(n_estimators=10, random_state=42)
    model.fit(x, y)
    preds = model.predict_proba(x)
    assert preds.shape == (len(x), 2)
