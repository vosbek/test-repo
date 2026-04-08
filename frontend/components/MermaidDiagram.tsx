"use client";
import { useEffect, useRef, useState } from "react";

export function MermaidDiagram({ code }: { code: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!ref.current || !code.trim()) return;
    let cancelled = false;

    const render = async () => {
      try {
        const mermaid = (await import("mermaid")).default;
        mermaid.initialize({
          startOnLoad: false,
          theme: "dark",
          securityLevel: "loose",
          fontFamily: "inherit",
        });
        const id = `mermaid-${Math.random().toString(36).slice(2, 9)}`;
        const { svg } = await mermaid.render(id, code.trim());
        if (!cancelled && ref.current) {
          ref.current.innerHTML = svg;
        }
      } catch (e: unknown) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Diagram render failed");
      }
    };

    render();
    return () => { cancelled = true; };
  }, [code]);

  if (error) {
    return (
      <div className="my-4 p-3 bg-yellow-950/30 border border-yellow-800/40 rounded-lg">
        <p className="text-yellow-500 text-xs font-mono">Diagram unavailable: {error}</p>
        <pre className="text-gray-500 text-xs mt-2 overflow-auto">{code}</pre>
      </div>
    );
  }

  return (
    <div
      ref={ref}
      className="my-6 flex justify-center overflow-x-auto bg-gray-900/50 rounded-xl p-4 border border-gray-800"
    />
  );
}
