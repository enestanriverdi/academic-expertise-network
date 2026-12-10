'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  AlertCircle,
  ArrowRight,
  Award,
  BookOpen,
  Building2,
  CheckCircle2,
  ChevronRight,
  Compass,
  Cpu,
  Download,
  GitBranch,
  Layers,
  Maximize2,
  Network,
  Search,
  Sparkles,
  Users,
  Zap,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';

const API_BASE = 'http://127.0.0.1:8000';

interface Academic {
  id: string;
  title: string;
  name: string;
  full_name: string;
  university: string;
  department: string;
  fields: string[];
}

interface OverviewResponse {
  stats: {
    academics: number;
    universities: number;
    fields: number;
    similarity_nodes: number;
  };
  universities: string[];
  fields: string[];
  academics: Academic[];
}

interface NetworkEdge {
  source: string;
  target: string;
  weight: number;
  shared_fields: string[];
}

const UNI_COLORS = [
  '#38bdf8', // Sky
  '#a78bfa', // Violet
  '#34d399', // Emerald
  '#fbbf24', // Amber
  '#f472b6', // Pink
  '#fb923c', // Orange
  '#22d3ee', // Cyan
  '#c084fc', // Purple
  '#4ade80', // Green
  '#f87171', // Rose
];

export default function AcademicNetworkDashboard() {
  const [activeTab, setActiveTab] = useState<
    'network' | 'overview' | 'basic' | 'advanced' | 'benchmark'
  >('network');
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [error, setError] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);

  // Overview filters
  const [searchTerm, setSearchTerm] = useState('');
  const [overviewUniFilter, setOverviewUniFilter] = useState('ALL');

  // Basic queries state
  const [basicMode, setBasicMode] = useState<'field' | 'academic' | 'university'>('field');
  const [basicValue, setBasicValue] = useState('');
  const [basicResults, setBasicResults] = useState<Academic[]>([]);
  const [bfsStart, setBfsStart] = useState('');
  const [bfsEnd, setBfsEnd] = useState('');
  const [bfsResult, setBfsResult] = useState<{
    found: boolean;
    steps: { id: string; label: string; type: string }[];
    hops: number;
  } | null>(null);
  const [centralityData, setCentralityData] = useState<{
    top_academics: { id: string; full_name: string; university: string; degree: number }[];
    top_fields: { field: string; degree: number }[];
  } | null>(null);
  const [simAcId, setSimAcId] = useState('');
  const [simAcResults, setSimAcResults] = useState<
    (Academic & { similarity: number; shared_fields: string[] })[]
  >([]);

  // Advanced queries state
  const [selectedUni, setSelectedUni] = useState('');
  const [uniTopFields, setUniTopFields] = useState<unknown[]>([]);
  const [simUnis, setSimUnis] = useState<unknown[]>([]);
  const [rareFields, setRareFields] = useState<unknown[]>([]);
  const [advisorFields, setAdvisorFields] = useState<string[]>([]);
  const [advisorResults, setAdvisorResults] = useState<unknown[]>([]);

  // Interactive Network graph state
  const [netUni, setNetUni] = useState('ALL');
  const [netSearch, setNetSearch] = useState('');
  const [netNodes, setNetNodes] = useState<Academic[]>([]);
  const [netEdges, setNetEdges] = useState<NetworkEdge[]>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null);
  const [hoveredEdgeIdx, setHoveredEdgeIdx] = useState<number | null>(null);
  const [nodePositions, setNodePositions] = useState<Record<string, { x: number; y: number }>>({});
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState<boolean>(false);
  const panOriginRef = useRef<{ x: number; y: number }>({ x: 0, y: 0 });
  const svgRef = useRef<SVGSVGElement | null>(null);

  // Benchmark state
  const [benchMode, setBenchMode] = useState<'single' | 'scaling'>('single');
  const [benchData, setBenchData] = useState<unknown>(null);
  const [benchLoading, setBenchLoading] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/api/overview`)
      .then((res) => {
        if (!res.ok) throw new Error('API yanıt vermedi');
        return res.json();
      })
      .then((data: OverviewResponse) => {
        setOverview(data);
        if (data.fields.length > 0) {
          setBasicValue(data.fields[0]);
          setAdvisorFields(data.fields.slice(0, 2));
        }
        if (data.academics.length > 0) {
          setBfsStart(data.academics[0].id);
          setBfsEnd(data.academics[Math.min(2, data.academics.length - 1)].id);
          setSimAcId(data.academics[0].id);
        }
        if (data.universities.length > 0) {
          setSelectedUni(data.universities[0]);
        }
        setLoading(false);
      })
      .catch(() => {
        setError(
          'FastAPI sunucusuna bağlanılamadı. Ayrı bir terminalde "uvicorn api.server:app --reload --port 8000" komutunu çalıştırın.'
        );
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!basicValue) return;
    fetch(
      `${API_BASE}/api/queries/basic?mode=${encodeURIComponent(basicMode)}&value=${encodeURIComponent(
        basicValue
      )}`
    )
      .then((r) => r.json())
      .then((d) => setBasicResults(d.results || []))
      .catch(() => {});
  }, [basicMode, basicValue]);

  useEffect(() => {
    if (activeTab === 'basic' && !centralityData) {
      fetch(`${API_BASE}/api/queries/centrality?top_n=8`)
        .then((r) => r.json())
        .then(setCentralityData)
        .catch(() => {});
    }
  }, [activeTab, centralityData]);

  useEffect(() => {
    if (!simAcId) return;
    fetch(`${API_BASE}/api/queries/similar-academics?academic_id=${encodeURIComponent(simAcId)}`)
      .then((r) => r.json())
      .then((d) => setSimAcResults(d.results || []))
      .catch(() => {});
  }, [simAcId]);

  useEffect(() => {
    if (!selectedUni) return;
    Promise.all([
      fetch(
        `${API_BASE}/api/queries/university-top-fields?university=${encodeURIComponent(selectedUni)}`
      ).then((r) => r.json()),
      fetch(
        `${API_BASE}/api/queries/similar-universities?university=${encodeURIComponent(selectedUni)}`
      ).then((r) => r.json()),
      fetch(`${API_BASE}/api/queries/rare-fields?max_count=2`).then((r) => r.json()),
    ])
      .then(([topF, simU, rareF]) => {
        setUniTopFields(Array.isArray(topF.results) ? topF.results : []);
        setSimUnis(Array.isArray(simU.results) ? simU.results : []);
        setRareFields(Array.isArray(rareF.results) ? rareF.results : []);
      })
      .catch(() => {});
  }, [selectedUni]);

  useEffect(() => {
    if (advisorFields.length === 0) {
      setAdvisorResults([]);
      return;
    }
    fetch(
      `${API_BASE}/api/queries/recommend-advisors?fields=${encodeURIComponent(
        advisorFields.join(',')
      )}&top_n=8`
    )
      .then((r) => r.json())
      .then((d) => setAdvisorResults(Array.isArray(d.results) ? d.results : []))
      .catch(() => {});
  }, [advisorFields]);

  // Load network & compute spacious, auto-fitted force layout
  useEffect(() => {
    fetch(`${API_BASE}/api/network?university=${encodeURIComponent(netUni)}&limit=65`)
      .then((r) => r.json())
      .then((d) => {
        const nodes: Academic[] = d.nodes || [];
        const edges: NetworkEdge[] = d.edges || [];
        setNetNodes(nodes);
        setNetEdges(edges);
        setSelectedNodeId((prev) =>
          prev && nodes.some((n) => n.id === prev) ? prev : nodes[0]?.id || null
        );
        setZoom(1);
        setPan({ x: 0, y: 0 });

        const pts: Record<string, { x: number; y: number }> = {};
        if (nodes.length === 0) {
          setNodePositions(pts);
          return;
        }
        if (nodes.length === 1) {
          pts[nodes[0].id] = { x: 420, y: 260 };
          setNodePositions(pts);
          return;
        }

        // Initial circle
        nodes.forEach((n, i) => {
          const angle = (2 * Math.PI * i) / nodes.length - Math.PI / 2;
          pts[n.id] = {
            x: 420 + 220 * Math.cos(angle),
            y: 260 + 180 * Math.sin(angle),
          };
        });

        // Fruchterman-Reingold style layout with generous spacing
        const k = Math.sqrt((700 * 440) / nodes.length) * 0.85;
        for (let iter = 0; iter < 90; iter++) {
          const disp: Record<string, { dx: number; dy: number }> = {};
          nodes.forEach((n) => (disp[n.id] = { dx: 0, dy: 0 }));

          for (let i = 0; i < nodes.length; i++) {
            for (let j = i + 1; j < nodes.length; j++) {
              const u = nodes[i].id;
              const v = nodes[j].id;
              const vx = pts[u].x - pts[v].x;
              const vy = pts[u].y - pts[v].y;
              const dist = Math.max(Math.hypot(vx, vy), 1);
              const rep = (k * k) / dist;
              disp[u].dx += (vx / dist) * rep;
              disp[u].dy += (vy / dist) * rep;
              disp[v].dx -= (vx / dist) * rep;
              disp[v].dy -= (vy / dist) * rep;
            }
          }

          for (const e of edges) {
            if (!disp[e.source] || !disp[e.target]) continue;
            const vx = pts[e.source].x - pts[e.target].x;
            const vy = pts[e.source].y - pts[e.target].y;
            const dist = Math.max(Math.hypot(vx, vy), 1);
            const attr = ((dist * dist) / k) * (0.35 + e.weight * 0.4);
            disp[e.source].dx -= (vx / dist) * attr;
            disp[e.source].dy -= (vy / dist) * attr;
            disp[e.target].dx += (vx / dist) * attr;
            disp[e.target].dy += (vy / dist) * attr;
          }

          const temp = 35 * (1 - iter / 95);
          for (const n of nodes) {
            const dLen = Math.max(Math.hypot(disp[n.id].dx, disp[n.id].dy), 1);
            pts[n.id].x += (disp[n.id].dx / dLen) * Math.min(dLen, temp);
            pts[n.id].y += (disp[n.id].dy / dLen) * Math.min(dLen, temp);
          }
        }

        // Auto-fit bounding box to fill ~68% of canvas cleanly
        const xs = nodes.map((n) => pts[n.id].x);
        const ys = nodes.map((n) => pts[n.id].y);
        const minX = Math.min(...xs);
        const maxX = Math.max(...xs);
        const minY = Math.min(...ys);
        const maxY = Math.max(...ys);
        const spanX = Math.max(maxX - minX, 1);
        const spanY = Math.max(maxY - minY, 1);
        const targetW = nodes.length <= 8 ? 440 : 580;
        const targetH = nodes.length <= 8 ? 290 : 360;
        const scale = Math.min(targetW / spanX, targetH / spanY);
        const cx = (minX + maxX) / 2;
        const cy = (minY + maxY) / 2;

        for (const n of nodes) {
          pts[n.id] = {
            x: 420 + (pts[n.id].x - cx) * scale,
            y: 255 + (pts[n.id].y - cy) * scale,
          };
        }

        setNodePositions(pts);
      })
      .catch(() => {});
  }, [netUni]);

  const runBfs = () => {
    fetch(
      `${API_BASE}/api/queries/shortest-path?start_id=${encodeURIComponent(
        bfsStart
      )}&end_id=${encodeURIComponent(bfsEnd)}`
    )
      .then((r) => r.json())
      .then(setBfsResult)
      .catch(() => {});
  };

  const runBench = (mode: 'single' | 'scaling') => {
    setBenchMode(mode);
    setBenchLoading(true);
    fetch(`${API_BASE}/api/benchmark?mode=${mode}`)
      .then((r) => r.json())
      .then((d) => {
        setBenchData(d.results);
        setBenchLoading(false);
      })
      .catch(() => setBenchLoading(false));
  };

  const exportAcademicsCsv = () => {
    if (!overview) return;
    const header = 'ID,Unvan_Ad,Universite,Birim,Calisma_Alanlari\n';
    const rows = filteredAcademics
      .map(
        (a) =>
          `"${a.id}","${a.full_name}","${a.university}","${a.department}","${a.fields.join('; ')}"`
      )
      .join('\n');
    const blob = new Blob(['\uFEFF' + header + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'akademik_uzmanlik_agi.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  const filteredAcademics = useMemo(() => {
    if (!overview) return [];
    const q = searchTerm.toLowerCase().trim();
    return overview.academics.filter((ac) => {
      const matchesUni = overviewUniFilter === 'ALL' || ac.university === overviewUniFilter;
      const matchesQuery =
        !q ||
        ac.full_name.toLowerCase().includes(q) ||
        ac.university.toLowerCase().includes(q) ||
        ac.fields.some((f) => f.toLowerCase().includes(q));
      return matchesUni && matchesQuery;
    });
  }, [overview, searchTerm, overviewUniFilter]);

  const uniColorMap = useMemo(() => {
    const map: Record<string, string> = {};
    overview?.universities.forEach((u, idx) => {
      map[u] = UNI_COLORS[idx % UNI_COLORS.length];
    });
    return map;
  }, [overview]);

  const activeLegendUnis = useMemo(() => {
    const counts: Record<string, number> = {};
    netNodes.forEach((n) => {
      if (n.university) counts[n.university] = (counts[n.university] || 0) + 1;
    });
    return Object.entries(counts).map(([uni, count]) => ({
      uni,
      count,
      color: uniColorMap[uni] || '#38bdf8',
    }));
  }, [netNodes, uniColorMap]);

  const nodeDegrees = useMemo(() => {
    const deg: Record<string, number> = {};
    netEdges.forEach((e) => {
      deg[e.source] = (deg[e.source] || 0) + 1;
      deg[e.target] = (deg[e.target] || 0) + 1;
    });
    return deg;
  }, [netEdges]);

  const focusNodeId = hoveredNodeId || selectedNodeId;

  const selectedNode = useMemo(
    () => netNodes.find((n) => n.id === selectedNodeId) || null,
    [netNodes, selectedNodeId]
  );

  const selectedNodeEdges = useMemo(() => {
    if (!selectedNodeId) return [];
    return netEdges
      .filter((e) => e.source === selectedNodeId || e.target === selectedNodeId)
      .sort((a, b) => b.weight - a.weight);
  }, [netEdges, selectedNodeId]);

  const hoveredEdge = hoveredEdgeIdx !== null ? netEdges[hoveredEdgeIdx] || null : null;

  const clientToSvgPoint = (clientX: number, clientY: number) => {
    const svg = svgRef.current;
    if (!svg) return { x: 420, y: 270 };
    const rect = svg.getBoundingClientRect();
    const viewX = ((clientX - rect.left) / rect.width) * 840;
    const viewY = ((clientY - rect.top) / rect.height) * 540;
    return {
      x: (viewX - pan.x) / zoom,
      y: (viewY - pan.y) / zoom,
    };
  };

  const handleSvgPointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (draggingId) {
      const pt = clientToSvgPoint(e.clientX, e.clientY);
      setNodePositions((prev) => ({
        ...prev,
        [draggingId]: {
          x: Math.max(45, Math.min(795, pt.x)),
          y: Math.max(45, Math.min(495, pt.y)),
        },
      }));
    } else if (isPanning) {
      setPan({
        x: e.clientX - panOriginRef.current.x,
        y: e.clientY - panOriginRef.current.y,
      });
    }
  };

  const handleSvgPointerUp = () => {
    setDraggingId(null);
    setIsPanning(false);
  };

  const navItems = [
    {
      id: 'network',
      label: 'Etkileşimli Ağ',
      desc: 'Graf & İş Birliği Haritası',
      icon: Network,
    },
    {
      id: 'overview',
      label: 'Akademisyen Dizini',
      desc: 'Kayıtlar & Filtreleme',
      icon: Users,
    },
    {
      id: 'basic',
      label: 'Temel Graf Sorguları',
      desc: 'Sorgu 1–5 • BFS & Jaccard',
      icon: GitBranch,
    },
    {
      id: 'advanced',
      label: 'İleri Analiz & Danışman',
      desc: 'Sorgu 6–10 • Akıllı Öneri',
      icon: Compass,
    },
    {
      id: 'benchmark',
      label: 'Performans Testi',
      desc: 'O(N²) vs Inverted Index',
      icon: Zap,
    },
  ] as const;

  const currentNavMeta = navItems.find((item) => item.id === activeTab)!;

  if (loading) {
    return (
      <div className="min-h-screen bg-[#060913] text-slate-200 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="p-3 rounded-2xl bg-sky-500/10 border border-sky-500/20 text-sky-400">
            <Network className="w-7 h-7 animate-pulse" />
          </div>
          <span className="text-sm font-medium text-slate-300">
            Akademik Uzmanlık Ağı hazırlanıyor...
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100 flex flex-col lg:flex-row selection:bg-sky-500/30">
      {/* LEFT SIDEBAR (App Shell) */}
      <aside className="w-full lg:w-68 lg:shrink-0 border-b lg:border-b-0 lg:border-r border-slate-800/80 bg-[#0a0f1d] flex flex-col justify-between">
        <div className="p-4 lg:p-5 space-y-6">
          {/* Brand */}
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-gradient-to-br from-sky-500/25 to-indigo-500/20 border border-sky-400/30 text-sky-400 shadow-lg shadow-sky-500/10">
              <Network className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-sm text-white tracking-tight">
                Akademik Uzmanlık Ağı
              </div>
              <div className="text-[11px] text-slate-400">BTÜ Bilgisayar Müh.</div>
            </div>
          </div>

          {/* Vertical Navigation */}
          <nav className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-1 gap-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`group flex items-center justify-between px-3 py-2.5 rounded-xl text-left transition-all ${
                    isActive
                      ? 'bg-sky-500/15 border border-sky-400/35 text-white shadow-sm'
                      : 'border border-transparent text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <Icon
                      className={`w-4 h-4 shrink-0 ${
                        isActive ? 'text-sky-400' : 'text-slate-500 group-hover:text-slate-300'
                      }`}
                    />
                    <div className="truncate">
                      <div className="text-xs font-semibold truncate">{item.label}</div>
                      <div className="text-[10px] text-slate-500 truncate hidden lg:block">
                        {item.desc}
                      </div>
                    </div>
                  </div>
                  {isActive && <ChevronRight className="w-3.5 h-3.5 text-sky-400 hidden lg:block" />}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Bottom Compact Dataset Summary (Always visible, never overlaps) */}
        {overview && (
          <div className="hidden lg:block p-4 m-4 rounded-2xl bg-slate-950/90 border border-slate-800/90 space-y-3">
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400 font-medium flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                Graf Motoru Aktif
              </span>
              <span className="text-slate-500 font-mono">v1.0</span>
            </div>

            <div className="grid grid-cols-2 gap-2 pt-1">
              <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/70">
                <div className="text-[10px] text-slate-400">Akademisyen</div>
                <div className="text-base font-bold text-white">{overview.stats.academics}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/70">
                <div className="text-[10px] text-slate-400">Üniversite</div>
                <div className="text-base font-bold text-violet-300">
                  {overview.stats.universities}
                </div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/70">
                <div className="text-[10px] text-slate-400">Uzmanlık Alanı</div>
                <div className="text-base font-bold text-emerald-300">{overview.stats.fields}</div>
              </div>
              <div className="p-2.5 rounded-xl bg-slate-900/90 border border-slate-800/70">
                <div className="text-[10px] text-slate-400">Graf Düğümü</div>
                <div className="text-base font-bold text-amber-300">
                  {overview.stats.similarity_nodes}
                </div>
              </div>
            </div>
          </div>
        )}
      </aside>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Clean Contextual Top Bar (No overlap) */}
        <header className="border-b border-slate-800/80 bg-[#080d1a]/80 backdrop-blur px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <span>Çalışma Alanı</span>
              <ChevronRight className="w-3.5 h-3.5 text-slate-600" />
              <span className="text-sky-400 font-medium">{currentNavMeta.label}</span>
            </div>
            <h1 className="text-base font-bold text-white mt-0.5">{currentNavMeta.desc}</h1>
          </div>

          <div className="flex items-center gap-2.5">
            {overview && (
              <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-300">
                <Layers className="w-3.5 h-3.5 text-sky-400" />
                <span>
                  <strong className="text-white">{overview.stats.academics}</strong> Kayıt •{' '}
                  <strong className="text-white">{overview.stats.fields}</strong> Alan
                </span>
              </div>
            )}
            <button
              onClick={exportAcademicsCsv}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700/80 text-xs font-medium text-slate-200 transition"
            >
              <Download className="w-3.5 h-3.5 text-sky-400" />
              CSV İndir
            </button>
          </div>
        </header>

        <main className="flex-1 p-5 lg:p-6 max-w-[1400px] w-full mx-auto space-y-5">
          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 flex items-center gap-3 text-sm">
              <AlertCircle className="w-5 h-5 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          {/* TAB 1: INTERACTIVE NETWORK (SPACIOUS AUTO-FIT CANVAS) */}
          {activeTab === 'network' && overview && (
            <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-stretch">
              <section className="xl:col-span-8 rounded-2xl bg-[#0a101f] border border-slate-800/90 p-4 flex flex-col justify-between space-y-3 shadow-2xl">
                {/* Toolbar */}
                <div className="flex flex-wrap items-center justify-between gap-2.5">
                  <div className="relative flex-1 min-w-[200px] max-w-xs">
                    <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="text"
                      value={netSearch}
                      onChange={(e) => {
                        const val = e.target.value;
                        setNetSearch(val);
                        if (val.trim()) {
                          const found = netNodes.find((n) =>
                            n.full_name.toLowerCase().includes(val.toLowerCase())
                          );
                          if (found) setSelectedNodeId(found.id);
                        }
                      }}
                      placeholder="Ağda akademisyen bul..."
                      className="w-full pl-8 pr-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-100 focus:outline-none focus:border-sky-500"
                    />
                  </div>

                  <div className="flex items-center gap-2">
                    <select
                      value={netUni}
                      onChange={(e) => setNetUni(e.target.value)}
                      className="px-3 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-200"
                    >
                      <option value="ALL">Tüm Üniversiteler ({netNodes.length} Düğüm)</option>
                      {overview.universities.map((u) => (
                        <option key={u} value={u}>
                          {u}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* SVG Stage */}
                <div className="relative rounded-2xl bg-[#050811] border border-slate-800/90 overflow-hidden select-none">
                  {/* Top-Left Edge Hover Pill */}
                  {hoveredEdge && (
                    <div className="absolute top-3 left-3 z-10 px-3 py-1.5 rounded-xl bg-slate-900/95 border border-sky-500/40 text-xs text-slate-200 shadow-lg">
                      <span className="text-sky-400 font-bold">
                        %{Math.round(hoveredEdge.weight * 100)} Benzerlik
                      </span>{' '}
                      • Ortak: {hoveredEdge.shared_fields.join(', ')}
                    </div>
                  )}

                  {/* Top-Right Zoom & Auto-Fit Controls */}
                  <div className="absolute top-3 right-3 z-10 flex items-center gap-1 bg-slate-900/90 backdrop-blur border border-slate-800 p-1 rounded-xl">
                    <button
                      onClick={() => setZoom((z) => Math.min(2.4, +(z + 0.2).toFixed(1)))}
                      title="Yakınlaştır"
                      className="p-1.5 rounded-lg text-slate-300 hover:bg-slate-800 hover:text-white transition"
                    >
                      <ZoomIn className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-[11px] text-slate-400 px-1.5 font-mono">
                      {Math.round(zoom * 100)}%
                    </span>
                    <button
                      onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.2).toFixed(1)))}
                      title="Uzaklaştır"
                      className="p-1.5 rounded-lg text-slate-300 hover:bg-slate-800 hover:text-white transition"
                    >
                      <ZoomOut className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => {
                        setZoom(1);
                        setPan({ x: 0, y: 0 });
                      }}
                      title="Ekrana Sığdır"
                      className="p-1.5 rounded-lg text-sky-400 hover:bg-slate-800 transition"
                    >
                      <Maximize2 className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  {/* Bottom Legend */}
                  <div className="absolute bottom-3 left-3 right-3 z-10 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
                    <div className="pointer-events-auto bg-slate-900/85 backdrop-blur border border-slate-800/90 px-3 py-1.5 rounded-xl flex flex-wrap gap-x-3 gap-y-1">
                      {activeLegendUnis.map((item) => (
                        <div
                          key={item.uni}
                          className="flex items-center gap-1.5 text-[11px] text-slate-300"
                        >
                          <span
                            className="w-2 h-2 rounded-full shrink-0"
                            style={{ backgroundColor: item.color }}
                          />
                          <span className="truncate max-w-[150px]">{item.uni}</span>
                          <span className="text-slate-500">({item.count})</span>
                        </div>
                      ))}
                    </div>
                    <span className="text-[10px] text-slate-500 bg-slate-950/80 px-2.5 py-1 rounded-lg border border-slate-800/60 hidden sm:inline">
                      Sürükle • Yakınlaştır • Tıkla
                    </span>
                  </div>

                  <svg
                    ref={svgRef}
                    viewBox="0 0 840 520"
                    onPointerDown={(e) => {
                      if (e.target === e.currentTarget || (e.target as Element).tagName === 'rect') {
                        setIsPanning(true);
                        panOriginRef.current = { x: e.clientX - pan.x, y: e.clientY - pan.y };
                      }
                    }}
                    onPointerMove={handleSvgPointerMove}
                    onPointerUp={handleSvgPointerUp}
                    onPointerLeave={handleSvgPointerUp}
                    onWheel={(e) => {
                      e.preventDefault();
                      const delta = e.deltaY < 0 ? 0.15 : -0.15;
                      setZoom((z) => Math.max(0.5, Math.min(2.4, +(z + delta).toFixed(2))));
                    }}
                    className="w-full h-[520px] cursor-grab active:cursor-grabbing"
                  >
                    <defs>
                      <pattern id="dotGrid" width="28" height="28" patternUnits="userSpaceOnUse">
                        <circle cx="2" cy="2" r="1" fill="#172033" />
                      </pattern>
                      <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
                        <feGaussianBlur stdDeviation="6" result="blur" />
                        <feMerge>
                          <feMergeNode in="blur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>
                    </defs>

                    <rect width="840" height="520" fill="url(#dotGrid)" />

                    <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
                      {/* Edges */}
                      {netEdges.map((edge, idx) => {
                        const p1 = nodePositions[edge.source];
                        const p2 = nodePositions[edge.target];
                        if (!p1 || !p2) return null;
                        const isEdgeHovered = hoveredEdgeIdx === idx;
                        const highlighted =
                          isEdgeHovered ||
                          focusNodeId === edge.source ||
                          focusNodeId === edge.target;
                        const midX = (p1.x + p2.x) / 2;
                        const midY = (p1.y + p2.y) / 2;

                        return (
                          <g
                            key={idx}
                            onPointerEnter={() => setHoveredEdgeIdx(idx)}
                            onPointerLeave={() => setHoveredEdgeIdx(null)}
                            className="cursor-pointer"
                          >
                            {/* Invisible thicker hit area for easy edge hover */}
                            <line
                              x1={p1.x}
                              y1={p1.y}
                              x2={p2.x}
                              y2={p2.y}
                              stroke="transparent"
                              strokeWidth="12"
                            />
                            <line
                              x1={p1.x}
                              y1={p1.y}
                              x2={p2.x}
                              y2={p2.y}
                              stroke={isEdgeHovered ? '#fbbf24' : highlighted ? '#38bdf8' : '#263349'}
                              strokeWidth={isEdgeHovered ? 3 : highlighted ? 2.2 : 1.2}
                              strokeOpacity={focusNodeId && !highlighted ? 0.15 : 0.85}
                            />
                            {isEdgeHovered && (
                              <g transform={`translate(${midX}, ${midY})`}>
                                <rect
                                  x="-20"
                                  y="-10"
                                  width="40"
                                  height="20"
                                  rx="6"
                                  fill="#090e1a"
                                  stroke="#fbbf24"
                                  strokeWidth="1.2"
                                />
                                <text
                                  textAnchor="middle"
                                  dy="3.5"
                                  fill="#fde68a"
                                  fontSize="10"
                                  fontWeight="700"
                                >
                                  %{Math.round(edge.weight * 100)}
                                </text>
                              </g>
                            )}
                          </g>
                        );
                      })}

                      {/* Nodes */}
                      {netNodes.map((node) => {
                        const p = nodePositions[node.id];
                        if (!p) return null;
                        const isSelected = node.id === selectedNodeId;
                        const isHovered = node.id === hoveredNodeId;
                        const isSearchMatch =
                          netSearch.trim().length > 0 &&
                          node.full_name.toLowerCase().includes(netSearch.toLowerCase());
                        const deg = nodeDegrees[node.id] || 0;
                        const baseRadius = Math.min(16, 9 + deg * 1.4);
                        const r = isSelected ? baseRadius + 4 : isHovered ? baseRadius + 2 : baseRadius;
                        const color = uniColorMap[node.university] || '#38bdf8';

                        return (
                          <g
                            key={node.id}
                            onPointerDown={(e) => {
                              e.stopPropagation();
                              setSelectedNodeId(node.id);
                              setDraggingId(node.id);
                            }}
                            onPointerEnter={() => setHoveredNodeId(node.id)}
                            onPointerLeave={() => setHoveredNodeId(null)}
                            className="cursor-pointer"
                          >
                            {(isSelected || isSearchMatch) && (
                              <circle
                                cx={p.x}
                                cy={p.y}
                                r={r + 7}
                                fill="none"
                                stroke={isSelected ? '#fbbf24' : '#38bdf8'}
                                strokeWidth="1.5"
                                strokeDasharray="3 3"
                              />
                            )}
                            <circle
                              cx={p.x}
                              cy={p.y}
                              r={r}
                              fill={isSelected ? '#fbbf24' : color}
                              stroke="#060913"
                              strokeWidth="2.2"
                              filter={isSelected || isHovered ? 'url(#nodeGlow)' : undefined}
                            />
                            <text
                              x={p.x}
                              y={p.y - r - 8}
                              textAnchor="middle"
                              fill={isSelected ? '#ffffff' : '#e2e8f0'}
                              fontSize={isSelected ? '12' : '10.5'}
                              fontWeight={isSelected ? '700' : '500'}
                            >
                              {node.name}
                            </text>
                          </g>
                        );
                      })}
                    </g>
                  </svg>
                </div>
              </section>

              {/* Right Inspector Panel */}
              <aside className="xl:col-span-4 rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 flex flex-col justify-between space-y-4 shadow-xl">
                <div className="space-y-4">
                  <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Seçili Akademisyen Profili
                    </span>
                    {selectedNode && (
                      <span className="px-2.5 py-0.5 rounded-full bg-amber-400/15 text-amber-300 text-xs font-semibold">
                        {selectedNodeEdges.length} Bağlantı
                      </span>
                    )}
                  </div>

                  {selectedNode ? (
                    <div className="space-y-4">
                      <div className="p-4 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-950 border border-slate-800 space-y-1.5">
                        <div className="font-bold text-white text-base leading-snug">
                          {selectedNode.full_name}
                        </div>
                        <div className="text-xs font-medium text-sky-400 flex items-center gap-1.5">
                          <span
                            className="w-2 h-2 rounded-full shrink-0"
                            style={{
                              backgroundColor: uniColorMap[selectedNode.university] || '#38bdf8',
                            }}
                          />
                          {selectedNode.university}
                        </div>
                        <div className="text-xs text-slate-400">{selectedNode.department}</div>
                      </div>

                      <div>
                        <div className="text-xs font-medium text-slate-400 mb-2">
                          Uzmanlık Alanları ({selectedNode.fields.length})
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {selectedNode.fields.map((f) => (
                            <span
                              key={f}
                              className="px-2.5 py-1 rounded-lg bg-sky-500/10 border border-sky-500/25 text-sky-300 text-xs"
                            >
                              {f}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div>
                        <div className="text-xs font-medium text-slate-400 mb-2">
                          Ortak Çalışma Bağlantıları
                        </div>
                        <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                          {selectedNodeEdges.length === 0 ? (
                            <div className="text-xs text-slate-500 p-3 rounded-xl bg-slate-950 border border-slate-800">
                              Ortak alan bağlantısı bulunmuyor.
                            </div>
                          ) : (
                            selectedNodeEdges.map((e, i) => {
                              const peerId = e.source === selectedNode.id ? e.target : e.source;
                              const peer = netNodes.find((n) => n.id === peerId);
                              return (
                                <button
                                  key={i}
                                  onClick={() => setSelectedNodeId(peerId)}
                                  className="w-full text-left p-3 rounded-xl bg-slate-950 hover:bg-slate-900 border border-slate-800 hover:border-sky-500/40 transition space-y-1.5"
                                >
                                  <div className="flex items-center justify-between gap-2">
                                    <span className="font-semibold text-slate-100 text-xs">
                                      {peer?.full_name || peerId}
                                    </span>
                                    <span className="text-[11px] font-bold text-emerald-400">
                                      %{Math.round(e.weight * 100)}
                                    </span>
                                  </div>
                                  <div className="w-full h-1 rounded-full bg-slate-900 overflow-hidden">
                                    <div
                                      className="h-full bg-gradient-to-r from-sky-400 to-emerald-400 rounded-full"
                                      style={{ width: `${Math.min(100, e.weight * 100)}%` }}
                                    />
                                  </div>
                                  <div className="text-[11px] text-slate-400">
                                    Ortak: {e.shared_fields.join(', ')}
                                  </div>
                                </button>
                              );
                            })
                          )}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">
                      İncelemek için soldaki ağ haritasından bir düğüme tıklayın.
                    </p>
                  )}
                </div>

                {selectedNode && (
                  <div className="grid grid-cols-2 gap-2 pt-2">
                    <button
                      onClick={() => {
                        setSimAcId(selectedNode.id);
                        setActiveTab('basic');
                      }}
                      className="py-2 px-3 rounded-xl bg-sky-500/15 hover:bg-sky-500/25 border border-sky-500/30 text-sky-300 text-xs font-semibold transition"
                    >
                      Benzerlerini Gör
                    </button>
                    <button
                      onClick={() => {
                        setBfsStart(selectedNode.id);
                        setActiveTab('basic');
                      }}
                      className="py-2 px-3 rounded-xl bg-violet-500/15 hover:bg-violet-500/25 border border-violet-500/30 text-violet-300 text-xs font-semibold transition"
                    >
                      BFS Yolu Bul
                    </button>
                  </div>
                )}
              </aside>
            </div>
          )}

          {/* TAB 2: OVERVIEW DIRECTORY */}
          {activeTab === 'overview' && overview && (
            <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-4 shadow-xl">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="relative flex-1 min-w-[240px] max-w-md">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    placeholder="Akademisyen, kurum veya çalışma alanı ara..."
                    className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-sm text-slate-100 focus:outline-none focus:border-sky-500"
                  />
                </div>

                <select
                  value={overviewUniFilter}
                  onChange={(e) => setOverviewUniFilter(e.target.value)}
                  className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-200"
                >
                  <option value="ALL">Tüm Üniversiteler ({overview.academics.length})</option>
                  {overview.universities.map((u) => (
                    <option key={u} value={u}>
                      {u}
                    </option>
                  ))}
                </select>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 text-xs uppercase">
                      <th className="py-3 px-3">Akademisyen</th>
                      <th className="py-3 px-3">Üniversite</th>
                      <th className="py-3 px-3">Birim</th>
                      <th className="py-3 px-3">Uzmanlık Alanları</th>
                      <th className="py-3 px-3 text-right">İşlem</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {filteredAcademics.map((ac) => (
                      <tr key={ac.id} className="hover:bg-slate-800/30 transition">
                        <td className="py-3 px-3 font-medium text-white">{ac.full_name}</td>
                        <td className="py-3 px-3 text-slate-300">
                          <span className="inline-flex items-center gap-2">
                            <span
                              className="w-2 h-2 rounded-full"
                              style={{ backgroundColor: uniColorMap[ac.university] || '#38bdf8' }}
                            />
                            {ac.university}
                          </span>
                        </td>
                        <td className="py-3 px-3 text-slate-400">{ac.department || '-'}</td>
                        <td className="py-3 px-3">
                          <div className="flex flex-wrap gap-1.5">
                            {ac.fields.map((f) => (
                              <span
                                key={f}
                                className="px-2 py-0.5 rounded-md bg-sky-500/10 border border-sky-500/20 text-sky-300 text-xs"
                              >
                                {f}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 px-3 text-right">
                          <button
                            onClick={() => {
                              setSelectedNodeId(ac.id);
                              setActiveTab('network');
                            }}
                            className="px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-sky-500/20 border border-slate-800 hover:border-sky-500/40 text-xs text-sky-400 transition"
                          >
                            Ağda Göster
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* TAB 3: BASIC QUERIES (1-5) */}
          {activeTab === 'basic' && overview && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* Sorgu 1 */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-4">
                <h3 className="text-sm font-bold text-white">
                  Sorgu 1 • Alan / Akademisyen / Üniversite Filtreleme
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <select
                    value={basicMode}
                    onChange={(e) => {
                      const m = e.target.value as typeof basicMode;
                      setBasicMode(m);
                      if (m === 'field' && overview.fields[0]) setBasicValue(overview.fields[0]);
                      if (m === 'university' && overview.universities[0])
                        setBasicValue(overview.universities[0]);
                      if (m === 'academic' && overview.academics[0])
                        setBasicValue(overview.academics[0].id);
                    }}
                    className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                  >
                    <option value="field">Bir alandaki akademisyenler</option>
                    <option value="university">Bir üniversitedeki akademisyenler</option>
                    <option value="academic">Bir akademisyenin alanları</option>
                  </select>

                  <select
                    value={basicValue}
                    onChange={(e) => setBasicValue(e.target.value)}
                    className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                  >
                    {basicMode === 'field' &&
                      overview.fields.map((f) => (
                        <option key={f} value={f}>
                          {f}
                        </option>
                      ))}
                    {basicMode === 'university' &&
                      overview.universities.map((u) => (
                        <option key={u} value={u}>
                          {u}
                        </option>
                      ))}
                    {basicMode === 'academic' &&
                      overview.academics.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.full_name}
                        </option>
                      ))}
                  </select>
                </div>
                <div className="space-y-2 max-h-56 overflow-y-auto">
                  {basicResults.map((ac) => (
                    <div
                      key={ac.id}
                      className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                    >
                      <div className="font-semibold text-white">
                        {ac.full_name}{' '}
                        <span className="text-slate-400 font-normal">• {ac.university}</span>
                      </div>
                      <div className="text-sky-300 mt-1">{ac.fields.join(', ')}</div>
                    </div>
                  ))}
                </div>
              </section>

              {/* Sorgu 2: BFS */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-4">
                <h3 className="text-sm font-bold text-white">
                  Sorgu 2 • En Kısa Bağlantı Yolu (BFS)
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <select
                    value={bfsStart}
                    onChange={(e) => setBfsStart(e.target.value)}
                    className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                  >
                    {overview.academics.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.full_name}
                      </option>
                    ))}
                  </select>
                  <select
                    value={bfsEnd}
                    onChange={(e) => setBfsEnd(e.target.value)}
                    className="px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                  >
                    {overview.academics.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.full_name}
                      </option>
                    ))}
                  </select>
                </div>
                <button
                  onClick={runBfs}
                  className="px-4 py-2 rounded-xl bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs transition"
                >
                  En Kısa Yolu Hesapla
                </button>
                {bfsResult && (
                  <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 text-xs">
                    {bfsResult.found ? (
                      <div className="space-y-2">
                        <div className="text-emerald-400 font-semibold flex items-center gap-1.5">
                          <CheckCircle2 className="w-4 h-4" />
                          Yol Bulundu ({bfsResult.hops} adım)
                        </div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          {bfsResult.steps.map((s, idx) => (
                            <React.Fragment key={`${s.id}-${idx}`}>
                              <span
                                className={`px-2.5 py-1 rounded-lg font-medium ${
                                  s.type === 'field'
                                    ? 'bg-violet-500/20 text-violet-300 border border-violet-500/30'
                                    : 'bg-sky-500/20 text-sky-300 border border-sky-500/30'
                                }`}
                              >
                                {s.label}
                              </span>
                              {idx < bfsResult.steps.length - 1 && (
                                <ArrowRight className="w-3.5 h-3.5 text-slate-500" />
                              )}
                            </React.Fragment>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <div className="text-amber-400">Bağlantı yolu bulunamadı.</div>
                    )}
                  </div>
                )}
              </section>

              {/* Sorgu 3: Centrality */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-3">
                <h3 className="text-sm font-bold text-white">
                  Sorgu 3 • Merkezi Düğümler & En Popüler Alanlar
                </h3>
                {centralityData && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    <div className="space-y-1.5">
                      <div className="text-slate-400 font-semibold">Çok Yönlü Akademisyenler</div>
                      {centralityData.top_academics.map((item) => (
                        <div
                          key={item.id}
                          className="flex justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800"
                        >
                          <span className="text-slate-200 truncate pr-2">{item.full_name}</span>
                          <span className="text-sky-400 font-bold shrink-0">{item.degree} alan</span>
                        </div>
                      ))}
                    </div>
                    <div className="space-y-1.5">
                      <div className="text-slate-400 font-semibold">Popüler Çalışma Alanları</div>
                      {centralityData.top_fields.map((item) => (
                        <div
                          key={item.field}
                          className="flex justify-between p-2.5 rounded-lg bg-slate-950 border border-slate-800"
                        >
                          <span className="text-slate-200 truncate pr-2">{item.field}</span>
                          <span className="text-emerald-400 font-bold shrink-0">
                            {item.degree} kişi
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </section>

              {/* Sorgu 5: Similar Academics */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-3">
                <h3 className="text-sm font-bold text-white">
                  Sorgu 5 • Benzer Akademisyenler (Jaccard)
                </h3>
                <select
                  value={simAcId}
                  onChange={(e) => setSimAcId(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                >
                  {overview.academics.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.full_name} ({a.university})
                    </option>
                  ))}
                </select>
                <div className="space-y-2 max-h-56 overflow-y-auto">
                  {simAcResults.map((item) => (
                    <div
                      key={item.id}
                      className="p-3 rounded-xl bg-slate-950 border border-slate-800 space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-3">
                        <div className="text-xs font-semibold text-white">{item.full_name}</div>
                        <span className="px-2 py-0.5 rounded-md bg-emerald-500/15 text-emerald-300 text-[11px] font-bold shrink-0">
                          %{(item.similarity * 100).toFixed(1)}
                        </span>
                      </div>
                      <div className="w-full h-1.5 rounded-full bg-slate-900 overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-sky-400 to-emerald-400 rounded-full"
                          style={{ width: `${Math.min(100, item.similarity * 100)}%` }}
                        />
                      </div>
                      <div className="text-[11px] text-slate-400">
                        Ortak: {item.shared_fields.join(', ')}
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}

          {/* TAB 4: ADVANCED QUERIES (6-10) */}
          {activeTab === 'advanced' && overview && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* Sorgu 10: Advisor Recommendation */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-4 lg:col-span-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-amber-400" />
                    <h3 className="text-sm font-bold text-white">
                      Sorgu 10 • Akıllı Tez / Proje Danışmanı Önerisi
                    </h3>
                  </div>
                  {advisorFields.length > 0 && (
                    <button
                      onClick={() => setAdvisorFields([])}
                      className="text-xs text-slate-400 hover:text-white"
                    >
                      Seçimi Temizle ({advisorFields.length})
                    </button>
                  )}
                </div>

                <div className="flex flex-wrap gap-2 max-h-36 overflow-y-auto p-3 rounded-xl bg-slate-950 border border-slate-800">
                  {overview.fields.map((f) => {
                    const selected = advisorFields.includes(f);
                    return (
                      <button
                        key={f}
                        onClick={() =>
                          setAdvisorFields((prev) =>
                            selected ? prev.filter((x) => x !== f) : [...prev, f]
                          )
                        }
                        className={`px-2.5 py-1 rounded-lg text-xs transition ${
                          selected
                            ? 'bg-amber-400 text-slate-950 font-semibold shadow-sm'
                            : 'bg-slate-900 text-slate-300 border border-slate-800 hover:border-slate-700'
                        }`}
                      >
                        {f}
                      </button>
                    );
                  })}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {advisorResults.map((raw, idx) => {
                    const item = (typeof raw === 'object' && raw !== null ? raw : { value: raw }) as Record<
                      string,
                      unknown
                    >;
                    const acObj = (item.academic as Record<string, unknown>) || item;
                    const titleName = `${acObj.title || ''} ${
                      acObj.name || acObj.full_name || `Öneri #${idx + 1}`
                    }`.trim();
                    const uni = String(acObj.university || '');
                    const score = Number(item.score ?? item.similarity ?? 0);
                    const matched = Array.isArray(item.matched_fields)
                      ? item.matched_fields
                      : Array.isArray(acObj.fields)
                      ? acObj.fields
                      : [];

                    return (
                      <div
                        key={idx}
                        className="p-4 rounded-xl bg-slate-950 border border-slate-800 hover:border-amber-400/40 transition space-y-2.5"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <div className="text-[11px] text-amber-400 font-semibold flex items-center gap-1">
                              <Award className="w-3.5 h-3.5" /> #{idx + 1} Önerilen Danışman
                            </div>
                            <div className="text-sm font-bold text-white mt-0.5">{titleName}</div>
                            {uni && <div className="text-xs text-slate-400">{uni}</div>}
                          </div>
                          {score > 0 && (
                            <span className="px-2 py-0.5 rounded-lg bg-amber-400/15 text-amber-300 text-xs font-bold">
                              {score <= 1 ? `%${(score * 100).toFixed(0)}` : score.toFixed(2)}
                            </span>
                          )}
                        </div>
                        {matched.length > 0 && (
                          <div className="flex flex-wrap gap-1">
                            {matched.map((mf, i) => (
                              <span
                                key={i}
                                className="px-2 py-0.5 rounded bg-sky-500/10 text-sky-300 text-[11px]"
                              >
                                {String(mf)}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Sorgu 6 & 7 */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-4">
                <h3 className="text-sm font-bold text-white">
                  Sorgu 6 & 7 • Üniversite Profili ve Benzer Kurumlar
                </h3>
                <select
                  value={selectedUni}
                  onChange={(e) => setSelectedUni(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                >
                  {overview.universities.map((u) => (
                    <option key={u} value={u}>
                      {u}
                    </option>
                  ))}
                </select>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                    <div className="font-semibold text-sky-400">Öne Çıkan Alanlar</div>
                    {uniTopFields.length === 0 ? (
                      <div className="text-slate-500">Kayıt bulunamadı</div>
                    ) : (
                      uniTopFields.map((entry, idx) => {
                        const label = Array.isArray(entry)
                          ? String(entry[0])
                          : typeof entry === 'object' && entry !== null
                          ? String(
                              (entry as Record<string, unknown>).field ?? Object.values(entry)[0]
                            )
                          : String(entry);
                        const count = Array.isArray(entry)
                          ? String(entry[1])
                          : typeof entry === 'object' && entry !== null
                          ? String((entry as Record<string, unknown>).count ?? '')
                          : '';
                        return (
                          <div
                            key={idx}
                            className="flex justify-between items-center py-1.5 border-b border-slate-900 last:border-0"
                          >
                            <span className="text-slate-200">{label}</span>
                            {count && <span className="text-sky-400 font-bold">{count}</span>}
                          </div>
                        );
                      })
                    )}
                  </div>

                  <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
                    <div className="font-semibold text-violet-400">Benzer Üniversiteler</div>
                    {simUnis.length === 0 ? (
                      <div className="text-slate-500">Benzer kurum bulunamadı</div>
                    ) : (
                      simUnis.map((entry, idx) => {
                        const label = Array.isArray(entry)
                          ? String(entry[0])
                          : typeof entry === 'object' && entry !== null
                          ? String(
                              (entry as Record<string, unknown>).university ??
                                Object.values(entry)[0]
                            )
                          : String(entry);
                        const val = Array.isArray(entry)
                          ? Number(entry[1])
                          : typeof entry === 'object' && entry !== null
                          ? Number((entry as Record<string, unknown>).similarity ?? 0)
                          : 0;
                        return (
                          <div
                            key={idx}
                            className="flex justify-between items-center py-1.5 border-b border-slate-900 last:border-0"
                          >
                            <span className="text-slate-200 truncate pr-2">{label}</span>
                            {val > 0 && (
                              <span className="text-violet-400 font-bold shrink-0">
                                %{(val * 100).toFixed(0)}
                              </span>
                            )}
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              </section>

              {/* Sorgu 9 */}
              <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-4">
                <h3 className="text-sm font-bold text-white">
                  Sorgu 9 • Nadir / Niş Uzmanlık Alanları
                </h3>
                <p className="text-xs text-slate-400">
                  Ağ genelinde yalnızca 1 veya 2 akademisyenin çalıştığı niş araştırma konuları:
                </p>
                <div className="flex flex-wrap gap-2 max-h-60 overflow-y-auto">
                  {rareFields.map((entry, idx) => {
                    const label = Array.isArray(entry)
                      ? `${entry[0]} (${entry[1]})`
                      : typeof entry === 'object' && entry !== null
                      ? String((entry as Record<string, unknown>).field ?? JSON.stringify(entry))
                      : String(entry);
                    return (
                      <span
                        key={idx}
                        className="px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 text-xs font-medium"
                      >
                        {label}
                      </span>
                    );
                  })}
                </div>
              </section>
            </div>
          )}

          {/* TAB 5: BENCHMARK */}
          {activeTab === 'benchmark' && (
            <section className="rounded-2xl bg-[#0a101f] border border-slate-800/90 p-5 space-y-5 shadow-xl">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <Cpu className="w-5 h-5 text-emerald-400" />
                  <div>
                    <h3 className="text-sm font-bold text-white">
                      Algoritma Performans Kıyaslaması: All-Pairs O(N²) vs Inverted Index
                    </h3>
                    <p className="text-xs text-slate-400">
                      Mevcut veri seti ve ölçekleme senaryoları üzerinde canlı hız testi
                    </p>
                  </div>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => runBench('single')}
                    className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
                      benchMode === 'single'
                        ? 'bg-sky-500 text-slate-950'
                        : 'bg-slate-800 text-slate-200'
                    }`}
                  >
                    Mevcut Veri Testi
                  </button>
                  <button
                    onClick={() => runBench('scaling')}
                    className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
                      benchMode === 'scaling'
                        ? 'bg-emerald-400 text-slate-950'
                        : 'bg-slate-800 text-slate-200'
                    }`}
                  >
                    Ölçekleme Testi (50–400)
                  </button>
                </div>
              </div>

              {benchLoading ? (
                <div className="text-xs text-sky-400 py-8">Benchmark hesaplanıyor...</div>
              ) : benchData ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {(Array.isArray(benchData) ? benchData : [benchData]).map((raw, idx) => {
                    const rec = (typeof raw === 'object' && raw !== null ? raw : {}) as Record<
                      string,
                      unknown
                    >;
                    const nCount = Number(
                      rec.academic_count ?? rec.num_academics ?? rec.n ?? rec.count ?? 0
                    );
                    const allPairs = Number(
                      rec.all_pairs_ms ?? rec.all_pairs_time_ms ?? rec.all_pairs_time ?? 0
                    );
                    const invIdx = Number(
                      rec.inverted_index_ms ??
                        rec.inverted_index_time_ms ??
                        rec.inverted_index_time ??
                        0
                    );
                    const speedup =
                      Number(rec.speedup ?? 0) || (invIdx > 0 ? allPairs / invIdx : 0);
                    const maxTime = Math.max(allPairs, invIdx, 0.0001);

                    return (
                      <div
                        key={idx}
                        className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-3"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-white">
                            {nCount > 0 ? `N = ${nCount} Akademisyen` : `Test Sonucu #${idx + 1}`}
                          </span>
                          {speedup > 0 && (
                            <span className="px-2.5 py-0.5 rounded-lg bg-emerald-500/15 text-emerald-300 text-xs font-bold">
                              {speedup.toFixed(1)}x Daha Hızlı
                            </span>
                          )}
                        </div>

                        <div className="space-y-2.5 text-xs">
                          <div>
                            <div className="flex justify-between text-slate-400 mb-1">
                              <span>All-Pairs O(N²)</span>
                              <span className="text-rose-300 font-mono">
                                {allPairs.toFixed(4)} ms
                              </span>
                            </div>
                            <div className="w-full h-2 rounded-full bg-slate-900 overflow-hidden">
                              <div
                                className="h-full bg-rose-400 rounded-full"
                                style={{ width: `${(allPairs / maxTime) * 100}%` }}
                              />
                            </div>
                          </div>

                          <div>
                            <div className="flex justify-between text-slate-400 mb-1">
                              <span>Inverted Index</span>
                              <span className="text-emerald-300 font-mono">
                                {invIdx.toFixed(4)} ms
                              </span>
                            </div>
                            <div className="w-full h-2 rounded-full bg-slate-900 overflow-hidden">
                              <div
                                className="h-full bg-emerald-400 rounded-full"
                                style={{ width: `${Math.max(4, (invIdx / maxTime) * 100)}%` }}
                              />
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="p-6 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-400">
                  Testi başlatmak için sağ üstteki butonlardan birine tıklayın.
                </div>
              )}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}