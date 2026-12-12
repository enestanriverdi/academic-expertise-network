from __future__ import annotations

import inspect
import sys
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
from analytics.bonus_analytics import (
    DEFAULT_HIERARCHY,
    FieldHierarchy,
    analyze_communities,
    cross_university_summary,
    detect_communities,
)
from analytics.core_queries import (
    bfs_shortest_path,
    component_summary,
    connected_components,
    find_academics_by_field,
    find_academics_by_university,
    get_fields_of_academic,
    top_academics_by_degree,
    top_fields_by_degree,
    top_similar_academics,
)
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

# Danışman önerisinde Jaccard yerine alan hiyerarşisi kullanılır (Bonus 4)
hierarchy = FieldHierarchy(DEFAULT_HIERARCHY)
advisor_mode = "hierarchy"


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
        "academic_similarity_graph": sim_graph,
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
        "top_k": "top_n",
        "max_universities": "max_count",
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
        try:
            found = find_academics_by_field(af_graph, ac_by_id, value)
        except ValueError:
            found = []
        matched = []
        for ac in found:
            matched.append(_ac_to_dict(ac))
        return {"mode": mode, "query": value, "results": matched}
    if mode == "academic":
        # Sadece akademisyen id'si kabul ediliyor, alan adı verilirse boş döner
        if value not in ac_by_id:
            return {"mode": mode, "query": value, "results": []}
        result = _ac_to_dict(ac_by_id[value])
        result["fields"] = get_fields_of_academic(af_graph, value)
        return {"mode": mode, "query": value, "results": [result]}
    try:
        found = find_academics_by_university(academics, value)
    except ValueError:
        found = []
    matched = []
    for ac in found:
        matched.append(_ac_to_dict(ac))
    return {"mode": mode, "query": value, "results": matched}


@app.get("/api/queries/shortest-path")
def shortest_path(start_id: str, end_id: str) -> dict[str, Any]:
    # Arayüz sadece iki akademisyen arasındaki yolu soruyor
    if start_id not in ac_by_id or end_id not in ac_by_id:
        return {"found": False, "steps": [], "hops": 0}
    try:
        path = bfs_shortest_path(af_graph, start_id, end_id)
    except ValueError:
        path = None
    if path is None:
        return {"found": False, "steps": [], "hops": 0}
    steps = []
    for node in path:
        if node in ac_by_id:
            steps.append({"id": node, "label": _ac_to_dict(ac_by_id[node])["full_name"], "type": "academic"})
        else:
            steps.append({"id": node, "label": node, "type": "field"})
    return {"found": True, "steps": steps, "hops": len(path) - 1}


@app.get("/api/queries/centrality")
def centrality(top_n: int = Query(10, ge=1, le=50)) -> dict[str, Any]:
    top_academics = []
    for ac, degree in top_academics_by_degree(af_graph, academics, top_n):
        top_academics.append(
            {
                "id": ac.id,
                "full_name": f"{ac.title} {ac.name}".strip(),
                "university": ac.university,
                "degree": degree,
            }
        )
    top_fields = []
    for field, degree in top_fields_by_degree(af_graph, all_fields, top_n):
        top_fields.append({"field": field, "degree": degree})
    return {"top_academics": top_academics, "top_fields": top_fields}


@app.get("/api/queries/components")
def components() -> dict[str, Any]:
    comps = []
    for component in connected_components(sim_graph):
        members = []
        for nid in component:
            if nid in ac_by_id:
                members.append(
                    {
                        "id": nid,
                        "full_name": _ac_to_dict(ac_by_id[nid])["full_name"],
                        "university": ac_by_id[nid].university,
                    }
                )
            else:
                members.append({"id": nid, "full_name": nid, "university": ""})
        comps.append(members)
    summary = component_summary(sim_graph)
    return {
        "count": len(comps),
        "largest_size": summary["largest_size"],
        "isolated_count": summary["isolated_count"],
        "components": comps,
    }


@app.get("/api/queries/similar-academics")
def similar_academics(academic_id: str, top_n: int = 8) -> dict[str, Any]:
    try:
        similar = top_similar_academics(sim_graph, academic_id, top_n, academics_by_id=ac_by_id)
    except ValueError:
        return {"results": []}
    target_fields = set(ac_by_id[academic_id].fields)
    results = []
    for other_id, sim in similar:
        other = ac_by_id[other_id]
        result = _ac_to_dict(other)
        result["similarity"] = round(sim, 4)
        result["shared_fields"] = sorted(target_fields & set(other.fields))
        results.append(result)
    return {"results": results}


@app.get("/api/queries/university-top-fields")
def uni_top_fields(university: str, top_n: int = Query(10, ge=1, le=50)) -> dict[str, Any]:
    try:
        top_fields = get_university_top_fields(uni_field_graph, academics, university_name=university, top_k=top_n)
    except ValueError:
        return {"university": university, "results": []}
    # Fonksiyon {üniversite: [(alan, sayı)]} döndürüyor, Next.js ise düz liste bekliyor
    results = []
    for field_list in top_fields.values():
        for field_name, count in field_list:
            results.append({"field": field_name, "count": count})
    return {"university": university, "results": results}


@app.get("/api/queries/similar-universities")
def sim_universities(university: str, top_n: int = Query(10, ge=1, le=50)) -> dict[str, Any]:
    # Fonksiyon tüm üniversite çiftlerini veriyor, seçilen üniversitenin geçtiği çiftleri alıyoruz
    pair_count = len(all_universities) * len(all_universities)
    pairs = get_similar_universities(uni_field_graph, academics, top_k=pair_count)
    target = university.strip().lower()
    results = []
    for uni_a, uni_b, similarity, shared_fields in pairs:
        if uni_a.lower() == target:
            other = uni_b
        elif uni_b.lower() == target:
            other = uni_a
        else:
            continue
        results.append({"university": other, "similarity": similarity, "shared_fields": shared_fields})
        if len(results) == top_n:
            break
    return {"university": university, "results": results}


@app.get("/api/queries/collaborations")
def collaborations(top_n: int = 15) -> dict[str, Any]:
    res = _call_smart(get_inter_university_collaborations, top_n=top_n)
    return {"results": res}


@app.get("/api/queries/rare-fields")
def rare_fields(max_count: int = 2) -> dict[str, Any]:
    res = _call_smart(get_rare_fields, max_count=max_count)
    return {"results": res}


def _parse_fields(text: str) -> set[str]:
    """Virgülle ayrılmış alanları okur. Adında virgül olan alanlar bölünmesin diye
    parçalar, bilinen bir alan adı oluşana kadar birleştirilir."""
    known_fields = set(all_fields)
    pieces = []
    for piece in text.split(","):
        if piece.strip():
            pieces.append(piece.strip())

    field_set = set()
    i = 0
    while i < len(pieces):
        # En uzun birleşimden başlayıp bilinen bir alan adı arıyoruz
        found_end = i
        for end in range(len(pieces) - 1, i, -1):
            if ", ".join(pieces[i:end + 1]) in known_fields:
                found_end = end
                break
        field_set.add(", ".join(pieces[i:found_end + 1]))
        i = found_end + 1
    return field_set


def _matched_fields(academic_fields: set[str], query_fields: set[str]) -> list[str]:
    """Hocanın, sorgu alanlarından biriyle aynı ya da hiyerarşide ilişkili alanları."""
    query_lower = set()
    for query_field in query_fields:
        query_lower.add(query_field.lower())
    matched = []
    for field_name in academic_fields:
        if field_name.lower() in query_lower:
            matched.append(field_name)
            continue
        for query_field in query_fields:
            if hierarchy.match_score(query_field, field_name) > 0:
                matched.append(field_name)
                break
    return sorted(matched)


@app.get("/api/queries/recommend-advisors")
def advisors(fields: str = "", top_n: int = Query(10, ge=1, le=50)) -> dict[str, Any]:
    field_set = _parse_fields(fields)
    recommendations = recommend_advisors(
        academics, field_set, top_k=top_n, similarity_fn=hierarchy.hierarchical_similarity
    )
    # Next.js her öneride academic, score ve matched_fields alanlarını okuyor
    results = []
    for ac, score in recommendations:
        results.append({
            "academic": _ac_to_dict(ac),
            "score": score,
            "matched_fields": _matched_fields(ac.fields, field_set),
        })
    return {"query_fields": sorted(list(field_set)), "mode": advisor_mode, "results": results}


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


# Topluluk tespiti yavaş olduğu için ilk istekte bir kez hesaplanıp burada saklanır
community_reports = None


@app.get("/api/bonus/communities")
def communities(min_size: int = Query(3, ge=1)) -> dict[str, Any]:
    global community_reports
    if community_reports is None:
        found = detect_communities(sim_graph)
        community_reports = analyze_communities(found, ac_by_id, min_size=1)

    selected = []
    report_dicts = []
    for report in community_reports:
        if report.size >= min_size:
            selected.append(report)
            report_dicts.append(asdict(report))
    return {"summary": cross_university_summary(selected), "communities": report_dicts}
