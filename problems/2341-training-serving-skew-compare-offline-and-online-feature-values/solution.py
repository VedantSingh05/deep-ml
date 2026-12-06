import math


def _is_missing(val) -> bool:
    return val is None or (isinstance(val, float) and math.isnan(val))


def _is_number(val) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _values_agree(a, b, rel_tol: float, abs_tol: float) -> bool:
    if _is_number(a) and _is_number(b):
        return abs(a - b) <= max(rel_tol * max(abs(a), abs(b)), abs_tol)
    return type(a) is type(b) and a == b


def skew_report(
    offline_rows,
    online_rows,
    features,
    threshold=0.01,
    rel_tol=1e-6,
    abs_tol=1e-9,
):
    offline_by_id = {row["entity_id"]: row for row in offline_rows}
    online_by_id = {row["entity_id"]: row for row in online_rows}

    shared_ids = [eid for eid in offline_by_id if eid in online_by_id]
    n_compared = len(shared_ids)
    offline_only = len(offline_by_id) - n_compared
    online_only = len(online_by_id) - n_compared

    feature_stats = {}
    skewed_candidates = []

    for feat in features:
        mismatches = 0
        missing_offline = 0
        missing_online = 0

        for eid in shared_ids:
            off_row = offline_by_id[eid]
            on_row = online_by_id[eid]

            a_missing = feat not in off_row or _is_missing(off_row[feat])
            b_missing = feat not in on_row or _is_missing(on_row[feat])

            if a_missing and b_missing:
                continue
            elif a_missing:
                missing_offline += 1
                mismatches += 1
            elif b_missing:
                missing_online += 1
                mismatches += 1
            elif not _values_agree(off_row[feat], on_row[feat], rel_tol, abs_tol):
                mismatches += 1

        raw_rate = (mismatches / n_compared) if n_compared > 0 else 0.0
        feature_stats[feat] = {
            "mismatch_rate": round(raw_rate, 4),
            "missing_offline": missing_offline,
            "missing_online": missing_online,
        }

        if raw_rate > threshold:
            skewed_candidates.append((raw_rate, feat))

    skewed_candidates.sort(key=lambda item: (-item[0], item[1]))
    skewed = [feat for _, feat in skewed_candidates]

    return {
        "n_compared": n_compared,
        "offline_only": offline_only,
        "online_only": online_only,
        "features": feature_stats,
        "skewed": skewed,
    }