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

# Alan hiyerarşisi varsa danışman önerisinde kullanılır, yoksa Jaccard'a düşülür
similarity_fn = None
advisor_mode = "jaccard"
try:
    from analytics.bonus_analytics import DEFAULT_HIERARCHY, FieldHierarchy

    similarity_fn = FieldHierarchy(DEFAULT_HIERARCHY).hierarchical_similarity
    advisor_mode = "hierarchy"
except ImportError:
    pass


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
        try:
            bulunanlar = find_academics_by_field(af_graph, ac_by_id, value)
        except ValueError:
            bulunanlar = []
        matched = []
        for ac in bulunanlar:
            matched.append(_ac_to_dict(ac))
        return {"mode": mode, "query": value, "results": matched}
    if mode == "academic":
        # Sadece akademisyen id'si kabul ediliyor, alan adı verilirse boş döner
        if value not in ac_by_id:
            return {"mode": mode, "query": value, "results": []}
        sonuc = _ac_to_dict(ac_by_id[value])
        sonuc["fields"] = get_fields_of_academic(af_graph, value)
        return {"mode": mode, "query": value, "results": [sonuc]}
    try:
        bulunanlar = find_academics_by_university(academics, value)
    except ValueError:
        bulunanlar = []
    matched = []
    for ac in bulunanlar:
        matched.append(_ac_to_dict(ac))
    return {"mode": mode, "query": value, "results": matched}


@app.get("/api/queries/shortest-path")
def shortest_path(start_id: str, end_id: str) -> dict[str, Any]:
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
        uyeler = []
        for nid in component:
            if nid in ac_by_id:
                uyeler.append(
                    {
                        "id": nid,
                        "full_name": _ac_to_dict(ac_by_id[nid])["full_name"],
                        "university": ac_by_id[nid].university,
                    }
                )
            else:
                uyeler.append({"id": nid, "full_name": nid, "university": ""})
        comps.append(uyeler)
    ozet = component_summary(sim_graph)
    return {
        "count": len(comps),
        "largest_size": ozet["largest_size"],
        "isolated_count": ozet["isolated_count"],
        "components": comps,
    }


@app.get("/api/queries/similar-academics")
def similar_academics(academic_id: str, top_n: int = 8) -> dict[str, Any]:
    try:
        benzerler = top_similar_academics(sim_graph, academic_id, top_n, academics_by_id=ac_by_id)
    except ValueError:
        return {"results": []}
    target_fields = set(ac_by_id[academic_id].fields)
    results = []
    for other_id, sim in benzerler:
        other = ac_by_id[other_id]
        sonuc = _ac_to_dict(other)
        sonuc["similarity"] = round(sim, 4)
        sonuc["shared_fields"] = sorted(target_fields & set(other.fields))
        results.append(sonuc)
    return {"results": results}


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
    recommendations = recommend_advisors(academics, field_set, top_k=top_n, similarity_fn=similarity_fn)
    # Next.js her öneride academic, score ve matched_fields alanlarını okuyor
    results = []
    for ac, score in recommendations:
        results.append({
            "academic": _ac_to_dict(ac),
            "score": score,
            "matched_fields": sorted(ac.fields & field_set),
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
topluluk_raporlari = None


@app.get("/api/bonus/communities")
def communities(min_size: int = Query(3, ge=1)) -> dict[str, Any]:
    global topluluk_raporlari
    from analytics.bonus_analytics import analyze_communities, cross_university_summary, detect_communities

    if topluluk_raporlari is None:
        bulunan_topluluklar = detect_communities(sim_graph)
        topluluk_raporlari = analyze_communities(bulunan_topluluklar, ac_by_id, min_size=1)

    secilenler = []
    for rapor in topluluk_raporlari:
        if rapor.size >= min_size:
            secilenler.append(rapor)

    sonuc_listesi = []
    for rapor in secilenler:
        sonuc_listesi.append(asdict(rapor))
    return {"summary": cross_university_summary(secilenler), "communities": sonuc_listesi}
