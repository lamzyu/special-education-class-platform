"""Find optional, local teaching examples for one confirmed preparation request."""

import json
import logging
from pathlib import Path

from classroom_contracts.models import KnowledgeRef
from classroom_contracts.preparation import PreparationBrief, PreparationInputs, TeachingReference

log = logging.getLogger(__name__)
GRAPH_FILE = Path(__file__).with_name("teaching_graph.json")
EXAMPLES_FILE = Path(__file__).parent.parent / "examples" / "lessons.json"
REFERENCES_FILE = Path(__file__).with_name("teaching_examples.json")


def _read_optional(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        log.warning("Optional teaching reference data unavailable: %s", path)
        return None


def _index(items) -> dict[str, dict]:
    if not isinstance(items, list):
        return {}
    return {
        item["id"]: item for item in items
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }


def _strings(values) -> list[str]:
    if not isinstance(values, list):
        return []
    return [value for value in values if isinstance(value, str) and value.strip()]


def _ranked_abilities(graph: dict, query: str, textbook: str):
    """Use named groups as a path to targets, prioritizing explicit topics and goals."""
    groups = graph.get("ability_groups")
    if not isinstance(groups, dict):
        groups = {}
    groups = {key: name for key, name in groups.items() if isinstance(name, str) and name.strip()}
    requested = {key for key, name in groups.items() if name.casefold() in query}
    matches = []
    for ability in graph["abilities"]:
        if not isinstance(ability, dict) or not isinstance(ability.get("label"), str):
            continue
        group_ids = [key for key in _strings(ability.get("group_ids")) if key in groups]
        overlap = len(requested.intersection(group_ids))
        terms = [ability["label"], *_strings(ability.get("aliases"))]
        length = max((len(term) for term in terms if term.casefold() in query), default=0)
        topics = _strings(ability.get("textbook_topics"))
        topic_hit = any(term.casefold() in textbook for term in topics)
        if topic_hit or length or overlap:
            # Direct hits precede group-only paths. Shared goals rank first within a group search.
            score = (topic_hit, length, overlap)
            matches.append((score, ability, [groups[key] for key in group_ids]))
    return sorted(matches, key=lambda match: match[0], reverse=True)


def _lesson_reference(lesson: dict, task_id: str) -> tuple[str, KnowledgeRef] | None:
    for activity in lesson["plan"]["activities"]:
        for task in activity["tasks"]:
            if task["id"] == task_id:
                source = KnowledgeRef(
                    knowledge_id=f"graph-{task_id}", title=lesson["title"],
                    source_title="项目示例教案", source_url=None,
                    source_locator=f"{lesson['title']} · {activity['title']} · {task['title']}",
                    source_kind="project_example", review_status="draft",
                )
                return "\n".join(step["instruction"] for step in task["steps"] if step["instruction"]), source
    return None


def _material(link: dict, examples: dict, references: dict) -> tuple[str, KnowledgeRef] | None:
    ref_id = link.get("reference_id")
    if ref_id:
        item = references.get(ref_id)
        if not item:
            return None
        return item["excerpt"], KnowledgeRef(
            knowledge_id=f"graph-{ref_id}", title=item["title"],
            source_title=item["source_title"], source_url=item.get("source_url"),
            source_locator=item["source_locator"], source_kind=item["source_kind"],
            review_status=item["review_status"],
        )
    lesson = examples.get(link["lesson_id"])
    return _lesson_reference(lesson, link["task_id"]) if lesson else None


def find_teaching_references(
    domain: str, brief: PreparationBrief, inputs: PreparationInputs,
) -> list[TeachingReference]:
    """Return optional references for the confirmed goal in this preparation domain."""
    graph = _read_optional(GRAPH_FILE)
    if not isinstance(graph, dict) or not isinstance(graph.get("abilities"), list):
        return []
    query = " ".join((brief.goals, inputs.requirements, brief.requirements)).casefold()
    matches = _ranked_abilities(graph, query, inputs.textbook.casefold())
    if not matches:
        return []
    examples = _index(_read_optional(EXAMPLES_FILE))
    reference_data = _read_optional(REFERENCES_FILE)
    references = _index(reference_data.get("references")) if isinstance(reference_data, dict) else {}
    results: list[TeachingReference] = []
    seen: set[str] = set()
    for (topic_hit, length, _), ability, groups in matches:
        direct = bool(topic_hit or length)
        # Use the broader path only if no usable direct reference was found in this domain.
        if not direct and results and results[0].match_type == "direct":
            break
        links = ability.get("links")
        if not isinstance(links, list):
            continue
        for link in links:
            try:
                if domain not in link["domains"]:
                    continue
                material = _material(link, examples, references)
                if material is None:
                    continue
                excerpt, source = material
                if source.knowledge_id in seen or not isinstance(excerpt, str) or not excerpt.strip():
                    continue
                results.append(TeachingReference(
                    ability=ability["label"], ability_groups=groups,
                    match_type="direct" if direct else "group",
                    methods=[graph["methods"][method_id] for method_id in link["method_ids"]],
                    excerpt=excerpt, source=source,
                ))
                seen.add(source.knowledge_id)
                if len(results) >= 5:
                    return results
            except (ValueError, TypeError, KeyError, AttributeError):
                log.warning("Skipping invalid optional teaching reference")
    return results
