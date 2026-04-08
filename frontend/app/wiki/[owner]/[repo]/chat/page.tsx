"use client";
import { useParams } from "next/navigation";
import { ChatPanel } from "@/components/ChatPanel";
import Link from "next/link";

export default function ChatPage() {
  const params = useParams();
  const owner = params.owner as string;
  const repo = params.repo as string;

  return (
    <main className="min-h-screen bg-gray-950 p-6">
      <div className="max-w-3xl mx-auto">
        <div className="mb-6">
          <Link href={`/wiki/${owner}/${repo}`} className="text-blue-400 text-sm hover:text-blue-300">
            ← Back to {owner}/{repo}
          </Link>
          <h1 className="text-2xl font-bold text-white mt-2">Chat with {repo}</h1>
        </div>
        <ChatPanel owner={owner} repo={repo} />
      </div>
    </main>
  );
}
