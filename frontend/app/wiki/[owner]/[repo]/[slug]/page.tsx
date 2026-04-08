"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getWiki, Wiki, WikiPage } from "@/lib/api";
import { WikiPageContent } from "@/components/WikiPageContent";
import Link from "next/link";

export default function WikiPageView() {
  const params = useParams();
  const owner = params.owner as string;
  const repo = params.repo as string;
  const slug = params.slug as string;

  const [wiki, setWiki] = useState<Wiki | null>(null);
  const [page, setPage] = useState<WikiPage | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getWiki(owner, repo)
      .then(w => {
        setWiki(w);
        const p = w.pages.find(p => p.slug === slug);
        setPage(p ?? null);
      })
      .finally(() => setLoading(false));
  }, [owner, repo, slug]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="h-8 w-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!page || !wiki) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <p className="text-gray-400">Page not found</p>
      </div>
    );
  }

  const currentIdx = wiki.pages.findIndex(p => p.slug === slug);
  const prevPage = currentIdx > 0 ? wiki.pages[currentIdx - 1] : null;
  const nextPage = currentIdx < wiki.pages.length - 1 ? wiki.pages[currentIdx + 1] : null;

  return (
    <div className="min-h-screen bg-gray-950 flex">
      {/* Sidebar */}
      <aside className="hidden lg:block w-64 xl:w-72 shrink-0 border-r border-gray-800 bg-gray-950 sticky top-0 h-screen overflow-y-auto">
        <div className="p-4 border-b border-gray-800">
          <Link href={`/wiki/${owner}/${repo}`} className="text-sm text-blue-400 hover:text-blue-300">
            ← {owner}/{repo}
          </Link>
        </div>
        <nav className="p-3">
          {wiki.pages.map(p => (
            <Link
              key={p.slug}
              href={`/wiki/${owner}/${repo}/${p.slug}`}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors mb-0.5 ${
                p.slug === slug
                  ? "bg-blue-600/20 text-blue-300 border border-blue-800/50"
                  : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
              }`}
            >
              <span className="text-xs font-mono text-gray-600 w-6 text-right shrink-0">{p.number}</span>
              <span className="truncate">{p.title}</span>
            </Link>
          ))}
          <div className="mt-4 pt-4 border-t border-gray-800 space-y-1">
            <Link
              href={`/wiki/${owner}/${repo}/graph`}
              className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-gray-500 hover:text-gray-300 hover:bg-gray-800 transition-colors"
            >
              Knowledge Graph
            </Link>
            <Link
              href={`/wiki/${owner}/${repo}/chat`}
              className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-gray-500 hover:text-gray-300 hover:bg-gray-800 transition-colors"
            >
              Chat with Code
            </Link>
          </div>
        </nav>
      </aside>

      {/* Main content */}
      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-3xl mx-auto px-6 py-12">
          <div className="mb-8">
            <span className="text-blue-500 font-mono text-sm font-bold">Section {page.number}</span>
            <h1 className="text-4xl font-bold text-white mt-1">{page.title}</h1>
            <p className="text-gray-400 mt-2">{page.description}</p>
            {page.source_files.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-3">
                {page.source_files.map(f => (
                  <span key={f} className="text-xs font-mono bg-gray-800 text-gray-400 border border-gray-700 px-2 py-1 rounded">
                    {f}
                  </span>
                ))}
              </div>
            )}
          </div>

          <WikiPageContent content={page.content} />

          <div className="flex justify-between mt-12 pt-8 border-t border-gray-800">
            {prevPage ? (
              <Link
                href={`/wiki/${owner}/${repo}/${prevPage.slug}`}
                className="flex flex-col items-start group"
              >
                <span className="text-gray-600 text-xs mb-1">← Previous</span>
                <span className="text-blue-400 group-hover:text-blue-300 text-sm font-medium">
                  {prevPage.number}. {prevPage.title}
                </span>
              </Link>
            ) : <div />}
            {nextPage ? (
              <Link
                href={`/wiki/${owner}/${repo}/${nextPage.slug}`}
                className="flex flex-col items-end group"
              >
                <span className="text-gray-600 text-xs mb-1">Next →</span>
                <span className="text-blue-400 group-hover:text-blue-300 text-sm font-medium">
                  {nextPage.number}. {nextPage.title}
                </span>
              </Link>
            ) : <div />}
          </div>
        </div>
      </main>
    </div>
  );
}
