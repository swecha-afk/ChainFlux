import math
from collections.abc import Iterable


def naive(values: list[float], horizon: int) -> list[float]:
    if not values:
        return [0.0] * horizon
    return [max(0.0, float(values[-1]))] * horizon


def moving_average(values: list[float], horizon: int, window: int = 7) -> list[float]:
    if not values:
        return [0.0] * horizon
    sample = values[-max(1, window) :]
    forecast = max(0.0, sum(sample) / len(sample))
    return [forecast] * horizon


def seasonal_naive(values: list[float], horizon: int, season_length: int = 7) -> list[float]:
    if len(values) < season_length:
        return naive(values, horizon)
    return [max(0.0, float(values[-season_length + (i % season_length)])) for i in range(horizon)]


def exponential_smoothing(values: list[float], horizon: int, alpha: float = 0.3) -> list[float]:
    if not values:
        return [0.0] * horizon
    level = float(values[0])
    for value in values[1:]:
        level = alpha * float(value) + (1 - alpha) * level
    return [max(0.0, level)] * horizon


def trend_forecast(values: list[float], horizon: int) -> list[float]:
    if len(values) < 2:
        return naive(values, horizon)
    x_mean = (len(values) - 1) / 2
    y_mean = sum(values) / len(values)
    denominator = sum((i - x_mean) ** 2 for i in range(len(values)))
    slope = (
        sum((i - x_mean) * (float(value) - y_mean) for i, value in enumerate(values)) / denominator
    )
    intercept = y_mean - slope * x_mean
    return [max(0.0, intercept + slope * (len(values) - 1 + i)) for i in range(1, horizon + 1)]


def croston(values: list[float], horizon: int, alpha: float = 0.1) -> list[float]:
    if not values:
        return [0.0] * horizon
    nonzero = [float(v) for v in values if v > 0]
    if not nonzero:
        return [0.0] * horizon
    demand_level = nonzero[0]
    interval = 1.0
    intervals: list[int] = []
    since = 0
    for i, value in enumerate(values):
        if value > 0:
            intervals.append(i - since)
            since = i
            demand_level = alpha * float(value) + (1 - alpha) * demand_level
    if intervals:
        interval = alpha * sum(intervals) / len(intervals) + (1 - alpha) * interval
    forecast = demand_level / max(interval, 1.0)
    return [max(0.0, forecast)] * horizon


def forecasting_metrics(actual: Iterable[float], predicted: Iterable[float]) -> dict[str, float]:
    actual_list = [float(v) for v in actual]
    predicted_list = [float(v) for v in predicted]
    if not actual_list or len(actual_list) != len(predicted_list):
        return {"mae": 0.0, "rmse": 0.0, "wape": 0.0, "smape": 0.0, "bias": 0.0}
    errors = [a - p for a, p in zip(actual_list, predicted_list)]
    mae = sum(abs(e) for e in errors) / len(errors)
    rmse = math.sqrt(sum(e * e for e in errors) / len(errors))
    total_actual = sum(actual_list)
    wape = sum(abs(e) for e in errors) / total_actual if total_actual else 0.0
    smape_terms = [
        abs(a - p) / ((abs(a) + abs(p)) / 2) if (abs(a) + abs(p)) > 0 else 0.0
        for a, p in zip(actual_list, predicted_list)
    ]
    smape = sum(smape_terms) / len(smape_terms)
    bias = sum(errors) / len(errors)
    return {"mae": mae, "rmse": rmse, "wape": wape, "smape": smape, "bias": bias}


def evaluate_candidates(
    values: list[float], horizon: int
) -> tuple[str, dict[str, float], list[float]]:
    if len(values) < horizon + 7:
        return (
            "fallback-naive",
            forecasting_metrics(values[-horizon:], naive(values[:-horizon], horizon))
            if horizon < len(values)
            else {"mae": 0.0, "rmse": 0.0, "wape": 0.0, "smape": 0.0, "bias": 0.0},
            naive(values, horizon),
        )
    train = values[:-horizon]
    actual = values[-horizon:]
    candidates = {
        "naive-v1": naive(train, horizon),
        "moving-average-7-v1": moving_average(train, horizon, 7),
        "seasonal-naive-7-v1": seasonal_naive(train, horizon, 7),
        "exponential-smoothing-v1": exponential_smoothing(train, horizon),
        "trend-linear-v1": trend_forecast(train, horizon),
        "croston-v1": croston(train, horizon),
    }
    scores = {
        name: forecasting_metrics(actual, predictions) for name, predictions in candidates.items()
    }
    selected = min(scores, key=lambda name: scores[name]["mae"])
    return selected, scores[selected], candidates[selected]
