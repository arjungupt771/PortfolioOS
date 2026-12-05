import { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  Bot,
  CheckCircle2,
  FolderGit2,
  GitBranch,
  LayoutDashboard,
  MessageSquare,
  RefreshCw,
  Send,
  Settings,
  Sparkles,
  UserCheck,
} from "lucide-react";
import {
  analyzeRepository,
  approveUpdate,
  executeUpdate,
  fetchAgentRuns,
  fetchExperience,
  fetchHealth,
  fetchProjects,
  fetchRepositories,
  fetchSkills,
  fetchUpdates,
  proposeProjectUpdate,
  rejectUpdate,
  sendChatCommand,
  syncRepositories,
  type AgentRunItem,
  type ExperienceItem,
  type HealthStatus,
  type ProjectItem,
  type RepositoryItem,
  type SkillItem,
  type UpdateProposal,
} from "./services/api";

type NavKey =
  | "overview"
  | "github"
  | "projects"
  | "profile"
  | "approvals"
  | "activity"
  | "chat"
  | "settings";

const NAV_ITEMS: { key: NavKey; label: string; icon: typeof LayoutDashboard }[] = [
  { key: "overview", label: "Overview", icon: LayoutDashboard },
  { key: "github", label: "GitHub", icon: GitBranch },
  { key: "projects", label: "Projects", icon: FolderGit2 },
  { key: "profile", label: "Profile", icon: UserCheck },
  { key: "approvals", label: "Approvals", icon: CheckCircle2 },
  { key: "activity", label: "Agent Activity", icon: Activity },
  { key: "chat", label: "Chat", icon: MessageSquare },
  { key: "settings", label: "Settings", icon: Settings },
];

export default function App() {
  const [activeNav, setActiveNav] = useState<NavKey>("overview");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [repos, setRepos] = useState<RepositoryItem[]>([]);
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [updates, setUpdates] = useState<UpdateProposal[]>([]);
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [experience, setExperience] = useState<ExperienceItem[]>([]);
  const [runs, setRuns] = useState<AgentRunItem[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatHistory, setChatHistory] = useState<
    { role: "user" | "agent"; text: string }[]
  >([]);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [h, r, p, u, s, e, a] = await Promise.all([
        fetchHealth(),
        fetchRepositories(),
        fetchProjects(),
        fetchUpdates(),
        fetchSkills(),
        fetchExperience(),
        fetchAgentRuns(),
      ]);
      setHealth(h);
      setRepos(r);
      setProjects(p);
      setUpdates(u);
      setSkills(s);
      setExperience(e);
      setRuns(a);
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const handleSendChat = async () => {
    if (!chatInput.trim()) return;
    const msg = chatInput.trim();
    setChatInput("");
    setChatHistory((prev) => [...prev, { role: "user", text: msg }]);
    try {
      const res = await sendChatCommand(msg);
      setChatHistory((prev) => [
        ...prev,
        { role: "agent", text: `[${res.intent}] ${res.reply}` },
      ]);
      void loadAll();
    } catch (err) {
      setChatHistory((prev) => [
        ...prev,
        { role: "agent", text: `Error: ${(err as Error).message}` },
      ]);
    }
  };

  return (
    <div className="flex min-h-screen bg-[#070d1a] text-slate-100">
      <aside className="w-64 border-r border-slate-800/80 bg-[#0b1324] p-5 flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-2.5 px-2 pb-6">
            <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-violet-500 to-blue-500 flex items-center justify-center">
              <Bot className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-white">
                PortfolioOS
              </h1>
              <p className="text-xs text-slate-400">Command Center</p>
            </div>
          </div>

          <nav className="space-y-1">
            {NAV_ITEMS.map(({ key, label, icon: Icon }) => {
              const active = activeNav === key;
              return (
                <button
                  key={key}
                  onClick={() => setActiveNav(key)}
                  className={`w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    active
                      ? "bg-violet-600/20 text-violet-300 border border-violet-500/30"
                      : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-200"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="rounded-lg border border-slate-800 bg-[#070d1a] p-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">System Status</span>
            {health ? (
              <span className="inline-flex items-center gap-1 text-emerald-400 font-medium">
                <span className="h-2 w-2 rounded-full bg-emerald-400" />
                {health.status}
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-amber-400 font-medium">
                <AlertCircle className="h-3 w-3" />
                offline
              </span>
            )}
          </div>
        </div>
      </aside>

      <main className="flex-1 p-8 overflow-y-auto">
        <header className="mb-8 flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-semibold capitalize text-white">
              {activeNav}
            </h2>
            <p className="text-sm text-slate-400">
              Autonomous AI-powered portfolio management platform
            </p>
          </div>
          <button
            onClick={() => void loadAll()}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </header>

        {error && (
          <div className="mb-6 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">
            Backend unreachable ({error}). Start the stack with{" "}
            <code className="rounded bg-slate-900 px-1.5 py-0.5 text-xs">
              docker compose up
            </code>
            .
          </div>
        )}

        {activeNav === "overview" && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <StatusCard title="Repositories" value={String(repos.length)} healthy />
            <StatusCard title="Analyzed Projects" value={String(projects.length)} healthy />
            <StatusCard
              title="Pending Approvals"
              value={String(updates.filter((u) => u.status === "pending_review").length)}
              healthy={false}
            />
            <StatusCard
              title="LLM Providers"
              value={
                health
                  ? `Gemini: ${health.llm_providers.gemini ? "on" : "off"} · Groq: ${
                      health.llm_providers.groq ? "on" : "off"
                    }`
                  : "offline"
              }
              healthy={Boolean(health?.llm_providers.gemini || health?.llm_providers.groq)}
            />
          </div>
        )}

        {activeNav === "github" && (
          <div className="space-y-4">
            <button
              onClick={() => void syncRepositories().then(loadAll)}
              className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white hover:bg-violet-500"
            >
              Sync GitHub Repositories
            </button>
            <div className="grid gap-3">
              {repos.map((r) => (
                <div
                  key={r.id}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#0b1324] p-4"
                >
                  <div>
                    <p className="font-medium text-white">{r.full_name}</p>
                    <p className="text-xs text-slate-400">
                      Branch: {r.default_branch} · {r.is_private ? "Private" : "Public"}
                    </p>
                  </div>
                  <button
                    onClick={() => void analyzeRepository(r.id).then(loadAll)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/40 bg-blue-500/10 px-3 py-1.5 text-xs font-medium text-blue-300 hover:bg-blue-500/20"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    Analyze
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeNav === "projects" && (
          <div className="grid gap-4 md:grid-cols-2">
            {projects.map((p) => (
              <div
                key={p.id}
                className="rounded-xl border border-slate-800 bg-[#0b1324] p-5 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-white">{p.title}</h3>
                  <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-400">
                    Score {p.quality_score}
                  </span>
                </div>
                <p className="text-sm text-slate-300">{p.description}</p>
                <button
                  onClick={() => void proposeProjectUpdate(p.id).then(loadAll)}
                  className="rounded-lg bg-violet-600/80 px-3 py-1.5 text-xs font-medium text-white hover:bg-violet-500"
                >
                  Propose Portfolio Update
                </button>
              </div>
            ))}
          </div>
        )}

        {activeNav === "profile" && (
          <div className="grid gap-6 md:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-[#0b1324] p-5">
              <h3 className="mb-3 font-semibold text-white">Skills ({skills.length})</h3>
              <div className="flex flex-wrap gap-2">
                {skills.map((s) => (
                  <span
                    key={s.id}
                    className="rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-slate-200"
                  >
                    {s.name} · <span className="text-slate-400">{s.verification_status}</span>
                  </span>
                ))}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-[#0b1324] p-5">
              <h3 className="mb-3 font-semibold text-white">
                Experience ({experience.length})
              </h3>
              <div className="space-y-3">
                {experience.map((exp) => (
                  <div key={exp.id} className="border-b border-slate-800 pb-2">
                    <p className="text-sm font-medium text-white">
                      {exp.role} @ {exp.company}
                    </p>
                    <p className="text-xs text-slate-400">
                      {exp.start_date} — {exp.end_date ?? "Present"}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeNav === "approvals" && (
          <div className="space-y-4">
            {updates.map((u) => (
              <div
                key={u.id}
                className="rounded-xl border border-slate-800 bg-[#0b1324] p-5 space-y-4"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-white">
                    {u.content_type}
                  </span>
                  <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs text-slate-300">
                    {u.status}
                  </span>
                </div>
                <div className="grid gap-4 md:grid-cols-2 text-xs">
                  <pre className="rounded-lg bg-[#070d1a] p-3 text-slate-400 overflow-x-auto">
                    {JSON.stringify(u.old_content, null, 2)}
                  </pre>
                  <pre className="rounded-lg bg-[#070d1a] p-3 text-emerald-300 overflow-x-auto">
                    {JSON.stringify(u.new_content, null, 2)}
                  </pre>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => void approveUpdate(u.id).then(loadAll)}
                    className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => void rejectUpdate(u.id).then(loadAll)}
                    className="rounded-lg bg-rose-600/80 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-500"
                  >
                    Reject
                  </button>
                  {u.status === "approved" && (
                    <button
                      onClick={() => void executeUpdate(u.id).then(loadAll)}
                      className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-500"
                    >
                      Execute PR
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {activeNav === "activity" && (
          <div className="space-y-2">
            {runs.map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#0b1324] p-4 text-sm"
              >
                <span className="font-medium text-white">{r.workflow_type}</span>
                <span className="text-xs text-slate-400">{r.status}</span>
              </div>
            ))}
          </div>
        )}

        {activeNav === "chat" && (
          <div className="rounded-xl border border-slate-800 bg-[#0b1324] p-5 flex flex-col h-[500px]">
            <div className="flex-1 space-y-3 overflow-y-auto mb-4">
              {chatHistory.map((item, idx) => (
                <div
                  key={idx}
                  className={`rounded-lg p-3 text-sm max-w-xl ${
                    item.role === "user"
                      ? "ml-auto bg-violet-600/30 text-violet-100"
                      : "bg-slate-800/80 text-slate-200"
                  }`}
                >
                  {item.text}
                </div>
              ))}
            </div>
            <div className="flex gap-2">
              <input
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && void handleSendChat()}
                placeholder="Ask PortfolioOS (e.g., 'Audit my portfolio' or 'Update my skills')..."
                className="flex-1 rounded-lg border border-slate-700 bg-[#070d1a] px-3 py-2 text-sm text-white focus:outline-none focus:border-violet-500"
              />
              <button
                onClick={() => void handleSendChat()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white hover:bg-violet-500"
              >
                <Send className="h-4 w-4" />
                Send
              </button>
            </div>
          </div>
        )}

        {activeNav === "settings" && (
          <div className="rounded-xl border border-slate-800 bg-[#0b1324] p-5 text-sm text-slate-300 space-y-2">
            <p>
              <strong className="text-white">Database:</strong>{" "}
              {health?.database ?? "unknown"}
            </p>
            <p>
              <strong className="text-white">Redis:</strong> {health?.redis ?? "unknown"}
            </p>
            <p>
              <strong className="text-white">Gemini API:</strong>{" "}
              {health?.llm_providers.gemini ? "Configured" : "Not configured"}
            </p>
            <p>
              <strong className="text-white">Groq API:</strong>{" "}
              {health?.llm_providers.groq ? "Configured" : "Not configured"}
            </p>
          </div>
        )}
      </main>
    </div>
  );
}

function StatusCard({
  title,
  value,
  healthy,
}: {
  title: string;
  value: string;
  healthy: boolean;
}) {
  return (
    <div className="rounded-xl border border-slate-800/80 bg-[#0b1324] p-5">
      <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
        {title}
      </p>
      <p
        className={`mt-2 text-lg font-semibold ${
          healthy ? "text-emerald-400" : "text-slate-200"
        }`}
      >
        {value}
      </p>
    </div>
  );
}
