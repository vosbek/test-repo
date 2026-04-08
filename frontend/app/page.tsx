"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { submitRepo } from "@/lib/api";

export default function Home() {
  const [url, setUrl] = useState("");
  const [token, setToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError("");
    try {
      const job = await submitRepo(url.trim(), token);
      const match = url.match(/github\.com\/([^/]+)\/([^/\s.]+)/);
      if (match) {
        const owner = match[1];
        const repo = match[2].replace(".git", "");
        router.push(`/wiki/${owner}/${repo}?job=${job.job_id}`);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to submit repository");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-gradient-to-br from-gray-950 via-gray-900 to-gray-950 flex items-center justify-center p-8">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-12">
          <h1 className="text-6xl font-bold text-white mb-3 tracking-tight">DeepWiki</h1>
          <p className="text-gray-400 text-xl">
            Deep, accurate wikis for any GitHub repository
          </p>
          <div className="flex items-center justify-center gap-6 mt-4 text-sm text-gray-500">
            <span>✦ Concept-organized</span>
            <span>✦ Citation-verified</span>
            <span>✦ Mermaid diagrams</span>
            <span>✦ Chat with code</span>
          </div>
        </div>
        <form onSubmit={handleSubmit} className="space-y-3">
          <input
            type="text"
            placeholder="https://github.com/owner/repo"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="w-full bg-gray-900 text-white border border-gray-700 rounded-xl px-5 py-4 text-lg focus:outline-none focus:ring-2 focus:ring-blue-500 placeholder-gray-600 transition-colors"
          />
          <input
            type="password"
            placeholder="GitHub token (optional, for private repos)"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="w-full bg-gray-900 text-white border border-gray-700 rounded-xl px-5 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 placeholder-gray-600 transition-colors"
          />
          {error && (
            <p className="text-red-400 text-sm bg-red-950/30 border border-red-800/50 rounded-lg px-4 py-2">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={loading || !url.trim()}
            className="w-full bg-blue-600 hover:bg-blue-500 text-white font-semibold py-4 rounded-xl text-lg transition-all disabled:opacity-40 disabled:cursor-not-allowed active:scale-[0.99]"
          >
            {loading ? "Submitting…" : "Generate Wiki →"}
          </button>
        </form>
      </div>
    </main>
  );
}
