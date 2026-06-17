"""Gold layer tests: RFM ranges, churn-flag logic, schema completeness."""


def test_rfm_scores_in_range(gold_df):
    for col in ["recency_score", "frequency_score", "monetary_score"]:
        assert gold_df[col].between(1, 5).all()


def test_rfm_total_score_range(gold_df):
    assert gold_df["rfm_total_score"].between(3, 15).all()


def test_high_risk_flag_logic(gold_df):
    flagged = gold_df[gold_df["high_risk_flag"] == 1]
    assert (flagged["balance"] < 5000).all()
    assert (flagged["is_active_member"] == 0).all()
    assert (flagged["tenure"] < 2).all()


def test_one_row_per_customer(gold_df):
    assert gold_df["customer_id"].nunique() == len(gold_df)


def test_churn_label_present(gold_df):
    assert gold_df["churn_label"].isin([0, 1]).all()
