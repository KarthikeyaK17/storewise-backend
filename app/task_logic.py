import asyncio
from collections import defaultdict
from datetime import date, timedelta
from difflib import SequenceMatcher

from fastapi import HTTPException


def _task_to_dict(task):
    return {
        "id": task.id,
        "name": task.name,
        "description": task.description,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "priority": task.priority,
        "status": task.status,
        "parent_id": task.parent_id,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "duration": task.duration,
    }


def _soundex(value: str) -> str:
    if not value:
        return ""

    normalized = "".join(char.upper() for char in value if char.isalpha())
    if not normalized:
        return ""

    mappings = {
        **dict.fromkeys(list("BFPV"), "1"),
        **dict.fromkeys(list("CGJKQSXZ"), "2"),
        **dict.fromkeys(list("DT"), "3"),
        **dict.fromkeys(list("L"), "4"),
        **dict.fromkeys(list("MN"), "5"),
        **dict.fromkeys(list("R"), "6"),
    }

    first_letter = normalized[0]
    encoded = []
    previous_code = mappings.get(first_letter, "")

    for char in normalized[1:]:
        code = mappings.get(char, "")
        if code != previous_code and code:
            encoded.append(code)
        previous_code = code

    return (first_letter + "".join(encoded) + "000")[:4]


def question2(tasks):
    grouped_tasks = defaultdict(list)
    for task in sorted(tasks, key=lambda item: item.created_at, reverse=True):
        grouped_tasks[task.parent_id].append(_task_to_dict(task))
    return dict(grouped_tasks)


def question3(tasks):
    today = date.today()
    tomorrow = today + timedelta(days=1)

    matching_tasks = []
    for task in tasks:
        if task.priority != 1 or not task.due_date:
            continue
        due_day = task.due_date.date()
        if due_day in {today, tomorrow}:
            matching_tasks.append(_task_to_dict(task))

    return matching_tasks


def question4(tasks):
    parent_ids = {task.parent_id for task in tasks if task.parent_id is not None}
    return [
        _task_to_dict(task)
        for task in tasks
        if task.parent_id is None and task.id not in parent_ids
    ]


def question5(tasks, task_id: int):
    task_map = {task.id: task for task in tasks}
    task = task_map.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    sibling_count = sum(
        1
        for candidate in tasks
        if candidate.parent_id == task.parent_id and candidate.id != task.id
    )
    return {"task_id": task_id, "sibling_count": sibling_count}


def question6(tasks, query: str):
    normalized_query = query.strip()
    if not normalized_query:
        return []

    query_lower = normalized_query.lower()
    query_soundex = _soundex(normalized_query)
    matches = []

    for task in tasks:
        name = task.name or ""
        name_lower = name.lower()
        tokens = name.split()
        token_soundexes = {_soundex(token) for token in tokens}
        similarity = max(
            SequenceMatcher(None, name_lower, query_lower).ratio(),
            *[SequenceMatcher(None, token.lower(), query_lower).ratio() for token in tokens],
        )
        sounds_similar = query_soundex in token_soundexes or _soundex(name) == query_soundex
        contains_query = query_lower in name_lower

        if contains_query or sounds_similar or similarity >= 0.55:
            score = similarity
            if contains_query:
                score += 0.35
            if sounds_similar:
                score += 0.25
            matches.append((score, task))

    matches.sort(key=lambda item: (-item[0], item[1].created_at))
    return [_task_to_dict(task) for _, task in matches]


def question7(tasks, task_a_id: int, task_b_id: int):
    task_map = {task.id: task for task in tasks}
    task_a = task_map.get(task_a_id)
    task_b = task_map.get(task_b_id)

    if task_a is None or task_b is None:
        raise HTTPException(status_code=404, detail="One or both tasks were not found")

    def is_descendant(descendant_id: int, ancestor_id: int) -> bool:
        current = task_map.get(descendant_id)
        visited = set()

        while current and current.parent_id is not None and current.id not in visited:
            if current.parent_id == ancestor_id:
                return True
            visited.add(current.id)
            current = task_map.get(current.parent_id)

        return False

    if is_descendant(task_a_id, task_b_id):
        return {
            "task_id": task_a_id,
            "related_to": task_b_id,
            "relationship": "subtask",
        }
    if is_descendant(task_b_id, task_a_id):
        return {
            "task_id": task_b_id,
            "related_to": task_a_id,
            "relationship": "subtask",
        }

    return {"relationship": "NONE", "task_a_id": task_a_id, "task_b_id": task_b_id}


def question8(tasks, criteria: dict, sort_by: str):
    raise HTTPException(
        status_code=401,
        detail="For task 8, return the SQLAlchemy query result directly from the route.",
    )


def question9(tasks, worker_threads: int):
    if worker_threads < 1:
        raise HTTPException(status_code=400, detail="worker_threads must be at least 1")

    async def run_simulation():
        semaphore = asyncio.Semaphore(worker_threads)
        execution_log = []

        async def execute_task(task):
            async with semaphore:
                execution_log.append(
                    {
                        "task_id": task.id,
                        "task_name": task.name,
                        "event": "started",
                    }
                )
                await asyncio.sleep(max(task.duration, 0) / 10)
                execution_log.append(
                    {
                        "task_id": task.id,
                        "task_name": task.name,
                        "event": "completed",
                    }
                )

        await asyncio.gather(*(execute_task(task) for task in tasks))
        return execution_log

    return {
        "worker_threads": worker_threads,
        "tasks_processed": len(tasks),
        "execution_log": asyncio.run(run_simulation()),
    }
