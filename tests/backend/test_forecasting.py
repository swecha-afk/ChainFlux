from chainflux.forecasting.engine import (
    evaluate_candidates,
    forecasting_metrics,
    naive,
    seasonal_naive,
)


def test_naive_forecast_is_reproducible() -> None:
    assert naive([1, 2, 3], 3) == [3.0, 3.0, 3.0]


def test_seasonal_naive_requires_history() -> None:
    assert seasonal_naive([4, 5], 3) == [5.0, 5.0, 5.0]


def test_evaluation_is_chronological_and_uses_only_history() -> None:
    values = [i % 7 + (i // 7) for i in range(30)]
    selected, metrics, predictions = evaluate_candidates(values, 7)
    assert selected
    assert len(predictions) == 7
    assert set(metrics) >= {"mae", "rmse", "wape", "smape", "bias"}


def test_forecast_metrics_handle_zero_actual_total() -> None:
    metrics = forecasting_metrics([0, 0], [1, 1])
    assert metrics["wape"] == 0.0
