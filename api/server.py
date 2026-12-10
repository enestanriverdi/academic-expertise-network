from __future__ import annotations

import inspect
import sys
from collections import deque
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from analytics.advanced_queries import (
    compute_jaccard_similarity,
    get_inter_university_collaborations,
    get_rare_fields,
    get_similar_universities,
    get_university_top_fields,
    recommend_advisors,
)
from analytics.benchmark import run_scaling_benchmark, run_single_benchmark
from main import _build_graphs, _load_academics

app = FastAPI(title="Academic Expertise Network API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

academics = _load_academics()
af_graph, sim_graph, field_graph, uni_field_graph = _build_graphs(academics)
ac_by_id = {ac.id: ac for ac in academics}
all_universities = sorted({ac.university for ac in academics if ac.university})
all_fields = sorted({f for ac in academics for f in ac.fields})


def _serialize(obj: Any) -> Any:
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (set, tuple, list)):
        return [_serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): _serialize(v) for k, v in obj.items()}
    if is_dataclass(obj):
        return _serialize(asdict(obj))
    if hasattr(obj, "__dict__"):
        return {k: _serialize(v) for k, v in vars(obj).items() if not k.startswith("_")}
    return str(obj)


def _ac_to_dict(ac: Any) -> dict[str, Any]:
    return {
        "id": ac.id,
        "title": getattr(ac, "title", ""),
        "name": getattr(ac, "name", ""),
        "full_name": f"{getattr(ac, 'title', '')} {getattr(ac, 'name', '')}".strip(),
        "university": getattr(ac, "university", ""),
        "department": getattr(ac, "department", ""),
        "fields": sorted(list(getattr(ac, "fields", []))),
    }


def _call_smart(fn: Any, **kwargs: Any) -> Any:
    sig = inspect.signature(fn)
    pool = {
        "academics": academics,
        "af_graph": af_graph,
        "academic_field_graph": af_graph,
        "graph": af_graph,
        "sim_graph": sim_graph,
        "similarity_graph": sim_graph,
        "field_graph": field_graph,
        "uni_field_graph": uni_field_graph,
        "university_field_graph": uni_field_graph,
        **kwargs,
    }
    aliases = {
        "uni_name": "university",
        "university_name": "university",
        "target_fields": "fields",
        "query_fields": "fields",
        "student_fields": "fields",
        "interests": "fields",
        "limit": "top_n",
        "k": "top_n",
        "n": "top_n",
        "max_academics": "max_count",
        "threshold": "max_count",
        "sample_sizes": "sizes",
    }
    call_args: dict[str, Any] = {}
    for pname in sig.parameters:
        if pname in pool:
            call_args[pname] = pool[pname]
        elif pname in aliases and aliases[pname] in pool:
            call_args[pname] = pool[aliases[pname]]
    return _serialize(fn(**call_args))


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "academics_count": len(academics)}


@app.get("/api/overview")
def overview() -> dict[str, Any]:
    return {
        "stats": {
            "academics": len(academics),
            "universities": len(all_universities),
            "fields": len(all_fields),
            "similarity_nodes": len(list(sim_graph.nodes())),
        },
        "universities": all_universities,
        "fields": all_fields,
        "academics": [_ac_to_dict(ac) for ac in academics],
    }


@app.get("/api/queries/basic")
def basic_query(mode: str = "field", value: str = "") -> dict[str, Any]:
    if mode == "field":
        neighbors = af_graph.get_neighbors(value)
        matched = [_ac_to_dict(ac_by_id[nid]) for nid in neighbors if nid in ac_by_id]
        return {"mode": mode, "query": value, "results": matched}
    if mode == "academic":
        ac = ac_by_id.get(value)
        return {"mode": mode, "query": value, "results": [_ac_to_dict(ac)] if ac else []}
    matched = [_ac_to_dict(ac) for ac in academics if ac.university == value]
    return {"mode": mode, "query": value, "results": matched}


@app.get("/api/queries/shortest-path")
def shortest_path(start_id: str, end_id: str) -> dict[str, Any]:
    if start_id not in ac_by_id or end_id not in ac_by_id:
        return {"found": False, "steps": [], "hops": 0}
    visited = {start_id}
    queue: deque[list[str]] = deque([[start_id]])
    while queue:
        path = queue.popleft()
        if path[-1] == end_id:
            steps = [
                {
                    "id": node,
                    "label": _ac_to_dict(ac_by_id[node])["full_name"] if node in ac_by_id else node,
                    "type": "academic" if node in ac_by_id else "field",
                }
                for node in path
            ]
            return {"found": True, "steps": steps, "hops": len(path) - 1}
        for nxt in af_graph.get_neighbors(path[-1]):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(path + [nxt])
    return {"found": False, "steps": [], "hops": 0}


@app.get("/api/queries/centrality")
def centrality(top_n: int = Query(10, ge=1, le=50)) -> dict[str, Any]:
    top_academics = sorted(
        [
            {
                "id": ac.id,
                "full_name": f"{ac.title} {ac.name}".strip(),
                "university": ac.university,
                "degree": af_graph.degree(ac.id),
            }
            for ac in academics
        ],
        key=lambda x: -x["degree"],
    )[:top_n]
    top_fields = sorted(
        [{"field": f, "degree": af_graph.degree(f)} for f in all_fields],
        key=lambda x: -x["degree"],
    )[:top_n]
    return {"top_academics": top_academics, "top_fields": top_fields}


@app.get("/api/queries/components")
def connected_components() -> dict[str, Any]:
    visited: set[str] = set()
    comps: list[list[dict[str, str]]] = []
    for node in sim_graph.nodes():
        if node not in visited:
            comp_nodes: list[str] = []
            q: deque[str] = deque([node])
            visited.add(node)
            while q:
                curr = q.popleft()
                comp_nodes.append(curr)
                for nxt in sim_graph.get_neighbors(curr):
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append(nxt)
            comps.append(
                [
                    {
                        "id": nid,
                        "full_name": _ac_to_dict(ac_by_id[nid])["full_name"] if nid in ac_by_id else nid,
                        "university": ac_by_id[nid].university if nid in ac_by_id else "",
                    }
                    for nid in comp_nodes
                ]
            )
    comps.sort(key=len, reverse=True)
    return {"count": len(comps), "components": comps}


@app.get("/api/queries/similar-academics")
def similar_academics(academic_id: str, top_n: int = 8) -> dict[str, Any]:
    target = ac_by_id.get(academic_id)
    if not target:
        return {"results": []}
    target_fields = set(target.fields)
    scored = []
    for ac in academics:
        if ac.id == academic_id:
            continue
        other_fields = set(ac.fields)
        sim = compute_jaccard_similarity(target_fields, other_fields)
        if sim > 0:
            scored.append(
                {
                    **_ac_to_dict(ac),
                    "similarity": round(sim, 4),
                    "shared_fields": sorted(list(target_fields & other_fields)),
                }
            )
    scored.sort(key=lambda x: -x["similarity"])
    return {"results": scored[:top_n]}


@app.get("/api/queries/university-top-fields")
def uni_top_fields(university: str, top_n: int = 10) -> dict[str, Any]:
    res = _call_smart(get_university_top_fields, university=university, top_n=top_n)
    return {"university": university, "results": res}


@app.get("/api/queries/similar-universities")
def sim_universities(university: str, top_n: int = 10) -> dict[str, Any]:
    res = _call_smart(get_similar_universities, university=university, top_n=top_n)
    return {"university": university, "results": res}


@app.get("/api/queries/collaborations")
def collaborations(top_n: int = 15) -> dict[str, Any]:
    res = _call_smart(get_inter_university_collaborations, top_n=top_n)
    return {"results": res}


@app.get("/api/queries/rare-fields")
def rare_fields(max_count: int = 2) -> dict[str, Any]:
    res = _call_smart(get_rare_fields, max_count=max_count)
    return {"results": res}


@app.get("/api/queries/recommend-advisors")
def advisors(fields: str = "", top_n: int = 10) -> dict[str, Any]:
    field_set = {f.strip() for f in fields.split(",") if f.strip()}
    res = _call_smart(recommend_advisors, fields=field_set, top_n=top_n)
    return {"query_fields": sorted(list(field_set)), "results": res}


@app.get("/api/network")
def network_data(university: str = "ALL", limit: int = 75) -> dict[str, Any]:
    filtered = [
        ac for ac in academics if university == "ALL" or ac.university == university
    ][:limit]
    nodes = [_ac_to_dict(ac) for ac in filtered]
    edges = []
    for i in range(len(filtered)):
        f_a = set(filtered[i].fields)
        if not f_a:
            continue
        for j in range(i + 1, len(filtered)):
            f_b = set(filtered[j].fields)
            shared = sorted(list(f_a & f_b))
            if shared:
                sim = compute_jaccard_similarity(f_a, f_b)
                edges.append(
                    {
                        "source": filtered[i].id,
                        "target": filtered[j].id,
                        "weight": round(sim, 3),
                        "shared_fields": shared,
                    }
                )
    return {"nodes": nodes, "edges": edges}


@app.get("/api/benchmark")
def benchmark(mode: str = "single") -> dict[str, Any]:
    if mode == "scaling":
        res = _call_smart(run_scaling_benchmark, sizes=[50, 100, 200, 400])
        return {"mode": "scaling", "results": res}
    res = _call_smart(run_single_benchmark)
    return {"mode": "single", "results": res}
