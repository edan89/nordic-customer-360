"""Model evaluation + model-card artifacts (ROC, confusion matrix, importances)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from pipeline.config import DOCS_DIR, get_logger
from pipeline.ml.features import FEATURE_COLUMNS

logger = get_logger(__name__)


def _save_plots(model, x_test: pd.DataFrame, y_test: pd.Series, y_prob: np.ndarray) -> None:
    """Save ROC curve and feature-importance PNGs to docs/ (best-effort)."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        DOCS_DIR.mkdir(parents=True, exist_ok=True)

        fpr, tpr, _ = roc_curve(y_test, y_prob)
        plt.figure(figsize=(5, 4))
        plt.plot(fpr, tpr, label=f"AUC={roc_auc_score(y_test, y_prob):.3f}")
        plt.plot([0, 1], [0, 1], "--", color="grey")
        plt.xlabel("False Positive Rate"); plt.ylabel("True Positive Rate")
        plt.title("Churn Model ROC"); plt.legend(); plt.tight_layout()
        plt.savefig(DOCS_DIR / "roc_curve.png", dpi=120); plt.close()

        importances = pd.Series(model.feature_importances_, index=FEATURE_COLUMNS)
        importances = importances.sort_values().tail(10)
        plt.figure(figsize=(6, 4))
        importances.plot(kind="barh")
        plt.title("Top 10 Feature Importances"); plt.tight_layout()
        plt.savefig(DOCS_DIR / "feature_importance.png", dpi=120); plt.close()
    except Exception as exc:  # plotting must never break the pipeline
        logger.warning("Plot generation skipped: %s", exc)


def evaluate(model, x_test: pd.DataFrame, y_test: pd.Series, country=None) -> dict:
    """Compute churn metrics at thresholds 0.5 and 0.7 plus a per-country bias check."""
    y_prob = model.predict_proba(x_test)[:, 1]
    metrics: dict = {"auc": float(roc_auc_score(y_test, y_prob))}

    for thr in (0.5, 0.7):
        y_pred = (y_prob >= thr).astype(int)
        metrics[f"precision@{thr}"] = float(precision_score(y_test, y_pred, zero_division=0))
        metrics[f"recall@{thr}"] = float(recall_score(y_test, y_pred, zero_division=0))
        metrics[f"f1@{thr}"] = float(f1_score(y_test, y_pred, zero_division=0))

    cm = confusion_matrix(y_test, (y_prob >= 0.5).astype(int))
    metrics["confusion_matrix"] = cm.tolist()

    # Bias check: precision@0.5 by country_iso, if available.
    if country is not None:
        aligned = pd.Series(country).reindex(x_test.index)
        bias = {}
        for c, idx in aligned.groupby(aligned).groups.items():
            mask = x_test.index.isin(idx)
            if mask.sum() > 0:
                bias[str(c)] = float(
                    precision_score(y_test[mask], (y_prob[mask] >= 0.5).astype(int), zero_division=0)
                )
        metrics["precision_by_country"] = bias

    _save_plots(model, x_test, y_test, y_prob)
    logger.info("Eval AUC=%.3f precision@0.7=%.3f", metrics["auc"], metrics["precision@0.7"])
    return metrics
