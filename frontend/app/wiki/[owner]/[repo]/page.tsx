"use client";
import { Suspense } from "react";
import { useEffect, useState } from "react";
import { useSearchParams, useParams } from "next/navigation";
import { getWiki, Wiki } from "@/lib/api";
import { ProgressTracker } from "@/components/ProgressTracker";
import Link from "next/link";

function WikiIndexContent() {
  const params = useParams();
  const searchParams = useSearchParams();
  const owner = params.owner as string;
  const repo = params.repo as string;
  const jobId = searchParams.get("job");

  const [wiki, setWiki] = useState<Wiki | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadWiki = async () => {
    try {
      const w = await getWiki(owner, repo);
      setWiki(w);
    } catch {
      setError("Wiki not ready yet");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!jobId) {
      loadWiki();
    } else {
      // Wait for job to complete, then load wiki
      setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [owner, repo]);

  if (jobId && !wiki) {
    return (
      <main className="min-h-screen bg-gray-950 flex items-center justify-center p-8">
        <div className="w-full max-w-lg">
          <h2 className="text-2xl font-bold text-white mb-2 text-center">Generating Wiki</h2>
          <p className="text-gray-400 text-center mb-8">for {owner}/{repo}</p>
          <ProgressTracker jobId={jobId} onDone={loadWiki} />
        </div>
      </main>
    );
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="h-8 w-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </main>
    );
  }

  if (!wiki) {
    return (
      <main className="min-h-screen bg-gray-950 flex items-center justify-center p-8">
        <div className="text-center">
          <p className="text-gray-400 mb-4">{error || "Wiki not found"}</p>
          <Link href="/" className="text-blue-400 hover:underline">← Back to home</Link>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-gray-950">
      <div className="max-w-5xl mx-auto px-6 py-12">
        <div className="mb-8">
          <p className="text-gray-500 text-sm mb-1">
            <Link href="/" className="hover:text-gray-400">DeepWiki</Link> / {owner}/{repo}
          </p>
          <h1 className="text-4xl font-bold text-white">{wiki.title}</h1>
          <p className="text-gray-400 mt-2 text-lg">{wiki.summary}</p>
        </div>

        <div className="flex gap-4 mb-8">
          <Link
            href={`/wiki/${owner}/${repo}/graph`}
            className="flex items-center gap-2 bg-gray-800 hover:bg-gray-700 text-gray-300 px-4 py-2 rounded-lg text-sm transition-colors border border-gray-700"
          >
            Knowledge Graph →
          </Link>
          <Link
            href={`/wiki/${owner}/${repo}/chat`}
            className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg text-sm transition-colors"
          >
            Chat with Codebase →
          </Link>
        </div>

        <div className="grid gap-3">
          {wiki.pages.map((page) => (
            <Link
              key={page.slug}
              href={`/wiki/${owner}/${repo}/${page.slug}`}
              className="group flex items-start gap-4 bg-gray-900 hover:bg-gray-800 border border-gray-800 hover:border-gray-700 rounded-xl p-5 transition-all"
            >
              <span className="text-blue-500 font-mono text-sm font-bold min-w-[2rem]">
                {page.number}.
              </span>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold text-white group-hover:text-blue-300 transition-colors">
                    {page.title}
                  </h3>
                  {page.citation_accuracy !== undefined && page.citation_accuracy < 1 && (
                    <span className="text-xs text-yellow-600 bg-yellow-950/30 px-2 py-0.5 rounded-full">
                      {Math.round(page.citation_accuracy * 100)}% accuracy
                    </span>
                  )}
                </div>
                <p className="text-gray-500 text-sm mt-0.5 truncate">{page.description}</p>
              </div>
              <span className="text-gray-600 group-hover:text-gray-400 text-xl">→</span>
            </Link>
          ))}
        </div>
      </div>
    </main>
  );
}

export default function WikiIndexPage() {
  return (
    <Suspense
      fallback={
        <main className="min-h-screen bg-gray-950 flex items-center justify-center">
          <div className="h-8 w-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        </main>
      }
    >
      <WikiIndexContent />
    </Suspense>
  );
}
