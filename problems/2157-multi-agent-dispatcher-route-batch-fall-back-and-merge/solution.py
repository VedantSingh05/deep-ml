def dispatch(subtasks: list, classify, workers: dict, threshold: float, fallback: str) -> dict:
    """Route each sub-task to a worker, call each worker once in a batch, and merge the answers."""
    assignments = []
    batches = {}       # worker_name -> list of (original_index, subtask_text)
    call_order = []    # tracks unique assigned workers in order of first appearance

    # 1. Classify and route each sub-task
    for idx, task in enumerate(subtasks):
        scores = classify(task)
        chosen = fallback

        if scores:
            # Highest score wins; ties broken by alphabetically smallest label
            best_label, best_score = min(
                scores.items(),
                key=lambda item: (-item[1], item[0])
            )
            if best_score >= threshold and best_label in workers:
                chosen = best_label

        assignments.append(chosen)

        if chosen not in batches:
            batches[chosen] = []
            call_order.append(chosen)
        batches[chosen].append((idx, task))

    # 2. Execute batches in first-seen order with fallback handling
    calls = []
    answers = ["[unresolved]"] * len(subtasks)

    def run_worker(worker_name: str, items: list):
        calls.append(worker_name)
        texts = [t for _, t in items]
        try:
            res = workers[worker_name](texts)
            if not isinstance(res, list) or len(res) != len(texts):
                return None
            return res
        except Exception:
            return None

    for worker_name in call_order:
        items = batches[worker_name]
        result = run_worker(worker_name, items)

        # Retry with fallback immediately if a non-fallback specialist failed
        if result is None and worker_name != fallback:
            result = run_worker(fallback, items)

        if result is not None:
            for (orig_idx, _), ans in zip(items, result):
                answers[orig_idx] = ans

    return {
        "assignments": assignments,
        "calls": calls,
        "answers": answers,
    }