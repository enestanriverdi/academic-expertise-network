export interface Academic {
  id: string;
  title: string;
  name: string;
  full_name: string;
  university: string;
  department: string;
  fields: string[];
}

export interface Overview {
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

export interface NetworkEdge {
  source: string;
  target: string;
  weight: number;
  shared_fields: string[];
}

export interface NetworkData {
  nodes: Academic[];
  edges: NetworkEdge[];
}

export interface BasicQueryResult {
  mode: string;
  query: string;
  results: Academic[];
}

export interface PathStep {
  id: string;
  label: string;
  type: 'academic' | 'field';
}

export interface PathResult {
  found: boolean;
  steps: PathStep[];
  hops: number;
}

export interface Centrality {
  top_academics: { id: string; full_name: string; university: string; degree: number }[];
  top_fields: { field: string; degree: number }[];
}

export interface ComponentsResult {
  count: number;
  largest_size: number;
  isolated_count: number;
  components: { id: string; full_name: string; university: string }[][];
}

export interface SimilarAcademic extends Academic {
  similarity: number;
  shared_fields: string[];
}

export interface FieldCount {
  field: string;
  count: number;
}

export interface SimilarUniversity {
  university: string;
  similarity: number;
  shared_fields: string[];
}

// [akademisyen, akademisyen, benzerlik, ortak alanlar]. Bu uç noktada full_name gelmiyor.
type CollaborationAcademic = Omit<Academic, 'full_name'>;
export type Collaboration = [CollaborationAcademic, CollaborationAcademic, number, string[]];

// [alan, üniversite sayısı, [üniversite, akademisyen sayısı] listesi]
export type RareField = [string, number, [string, number][]];

export interface AdvisorResult {
  query_fields: string[];
  mode: string;
  results: { academic: Academic; score: number; matched_fields: string[] }[];
}

export interface Benchmark {
  dataset_label: string;
  academic_count: number;
  field_count: number;
  all_pairs_comparisons: number;
  inverted_index_candidates: number;
  similar_pairs_found: number;
  all_pairs_ms: number;
  inverted_index_ms: number;
  speedup_ratio: number;
  results_identical: boolean;
}

export interface Community {
  community_id: number;
  size: number;
  university_count: number;
  top_university: string;
  top_university_ratio: number;
  top_fields: string[];
  crosses_universities: boolean;
}

export interface CommunitiesResult {
  summary: {
    total: number;
    cross_count: number;
    cross_ratio: number;
    avg_university_count: number;
  };
  communities: Community[];
}
