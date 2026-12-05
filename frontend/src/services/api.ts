export interface HealthStatus {
  status: string;
  app_name: string;
  environment: string;
  database: string;
  redis: string;
  llm_providers: { gemini: boolean; groq: boolean };
}

export interface RepositoryItem {
  id: string;
  github_id: number;
  name: string;
  full_name: string;
  default_branch: string;
  is_private: boolean;
  is_fork: boolean;
  last_scanned_at: string | null;
}

export interface ProjectItem {
  id: string;
  repository_id: string;
  title: string;
  slug: string;
  description: string;
  quality_score: number;
  confidence: number;
  featured: boolean;
  status: string;
}

export interface UpdateProposal {
  id: string;
  content_type: string;
  old_content: Record<string, unknown>;
  new_content: Record<string, unknown>;
  status: string;
  created_at: string;
}

export interface AgentRunItem {
  id: string;
  workflow_type: string;
  status: string;
  started_at: string;
  completed_at: string | null;
}

export interface SkillItem {
  id: string;
  name: string;
  category: string;
  verification_status: string;
}

export interface ExperienceItem {
  id: string;
  company: string;
  role: string;
  start_date: string;
  end_date: string | null;
  description: string;
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!response.ok) {
    throw new Error(`API error ${response.status} on ${path}`);
  }
  return response.json() as Promise<T>;
}

export const fetchHealth = () => apiFetch<HealthStatus>("/api/v1/health");
export const fetchRepositories = () =>
  apiFetch<RepositoryItem[]>("/api/v1/github/repositories");
export const syncRepositories = () =>
  apiFetch<Record<string, unknown>>("/api/v1/github/sync", { method: "POST" });
export const fetchProjects = () => apiFetch<ProjectItem[]>("/api/v1/projects");
export const analyzeRepository = (repository_id: string) =>
  apiFetch<ProjectItem>("/api/v1/projects/analyze", {
    method: "POST",
    body: JSON.stringify({ repository_id }),
  });
export const proposeProjectUpdate = (project_id: string) =>
  apiFetch<Record<string, unknown>>("/api/v1/updates/propose", {
    method: "POST",
    body: JSON.stringify({ project_id }),
  });
export const fetchUpdates = () => apiFetch<UpdateProposal[]>("/api/v1/updates");
export const approveUpdate = (id: string) =>
  apiFetch(`/api/v1/updates/${id}/approve`, { method: "POST" });
export const rejectUpdate = (id: string) =>
  apiFetch(`/api/v1/updates/${id}/reject`, { method: "POST" });
export const executeUpdate = (id: string) =>
  apiFetch(`/api/v1/updates/${id}/execute`, { method: "POST" });
export const fetchSkills = () => apiFetch<SkillItem[]>("/api/v1/skills");
export const fetchExperience = () =>
  apiFetch<ExperienceItem[]>("/api/v1/experience");
export const fetchAgentRuns = () =>
  apiFetch<AgentRunItem[]>("/api/v1/agent/runs");
export const sendChatCommand = (message: string) =>
  apiFetch<{ intent: string; reply: string; data: Record<string, unknown> }>(
    "/api/v1/agent/chat",
    { method: "POST", body: JSON.stringify({ message }) }
  );
