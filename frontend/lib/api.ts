const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface JobStatus {
  job_id: string;
  status: "pending" | "running" | "done" | "failed";
  progress: number;
  progress_step: string;
  error?: string;
}

export interface WikiPage {
  number: string;
  title: string;
  slug: string;
  description: string;
  source_files: string[];
  content: string;
  citation_accuracy?: number;
}

export interface Wiki {
  repo_url: string;
  owner: string;
  repo_name: string;
  title: string;
  summary: string;
  pages: WikiPage[];
}

export interface GraphData {
  nodes: Array<{ id: string; name: string; kind: string; file_path: string }>;
  edges: Array<{ source: string; target: string; kind: string }>;
}

export async function submitRepo(repoUrl: string, token = ""): Promise<JobStatus> {
  const res = await fetch(`${API_BASE}/api/repos`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_url: repoUrl, token }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getJobStatus(jobId: string): Promise<JobStatus> {
  const res = await fetch(`${API_BASE}/api/repos/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getWiki(owner: string, repo: string): Promise<Wiki> {
  const res = await fetch(`${API_BASE}/api/wiki/${owner}/${repo}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getGraph(owner: string, repo: string): Promise<GraphData> {
  const res = await fetch(`${API_BASE}/api/wiki/${owner}/${repo}/graph`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function* streamChat(
  owner: string,
  repo: string,
  message: string,
  history: Array<{ role: string; content: string }>
) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ owner, repo, message, history }),
  });
  if (!res.ok) throw new Error(await res.text());

  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line.startsWith("data: ")) {
        const data = line.slice(6);
        if (data === "[DONE]") return;
        try {
          const parsed = JSON.parse(data);
          if (parsed.text) yield parsed.text;
        } catch {}
      }
    }
  }
}
