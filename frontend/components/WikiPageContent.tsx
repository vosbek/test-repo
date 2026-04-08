"use client";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { MermaidDiagram } from "./MermaidDiagram";

interface Props {
  content: string;
}

export function WikiPageContent({ content }: Props) {
  return (
    <div className="prose prose-invert max-w-none">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ className, children, ...props }) {
            const lang = /language-(\w+)/.exec(className || "")?.[1];
            const code = String(children).replace(/\n$/, "");
            if (lang === "mermaid") {
              return <MermaidDiagram code={code} />;
            }
            if (!className) {
              return (
                <code
                  className="bg-gray-800 text-green-400 px-1.5 py-0.5 rounded text-sm font-mono"
                  {...props}
                >
                  {children}
                </code>
              );
            }
            return (
              <code className={`${className} text-sm`} {...props}>
                {children}
              </code>
            );
          },
          pre({ children }) {
            return (
              <pre className="bg-gray-900 border border-gray-800 rounded-xl p-4 overflow-x-auto text-sm">
                {children}
              </pre>
            );
          },
          a({ href, children }) {
            // Citation link: [file.py:1-50]() — href is empty string
            const text = String(children);
            const isCitation = (href === "" || href === undefined) && text.includes(":");
            if (isCitation) {
              return (
                <span className="inline-flex items-center bg-blue-950/60 text-blue-300 border border-blue-800/60 rounded px-1.5 py-0.5 text-xs font-mono mx-0.5 cursor-default">
                  {children}
                </span>
              );
            }
            return (
              <a href={href} className="text-blue-400 hover:text-blue-300 underline underline-offset-2" target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            );
          },
          h1: ({ children }) => <h1 className="text-3xl font-bold text-white mt-8 mb-4 pb-2 border-b border-gray-800">{children}</h1>,
          h2: ({ children }) => <h2 className="text-2xl font-semibold text-white mt-6 mb-3">{children}</h2>,
          h3: ({ children }) => <h3 className="text-xl font-medium text-gray-200 mt-5 mb-2">{children}</h3>,
          h4: ({ children }) => <h4 className="text-lg font-medium text-gray-300 mt-4 mb-2">{children}</h4>,
          p: ({ children }) => <p className="text-gray-300 leading-relaxed mb-4">{children}</p>,
          ul: ({ children }) => <ul className="list-disc list-outside ml-6 text-gray-300 mb-4 space-y-1">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal list-outside ml-6 text-gray-300 mb-4 space-y-1">{children}</ol>,
          li: ({ children }) => <li className="text-gray-300 leading-relaxed">{children}</li>,
          blockquote: ({ children }) => (
            <blockquote className="border-l-4 border-blue-600 pl-4 italic text-gray-400 my-4">
              {children}
            </blockquote>
          ),
          table: ({ children }) => (
            <div className="overflow-x-auto mb-4 rounded-xl border border-gray-800">
              <table className="w-full border-collapse text-sm text-gray-300">{children}</table>
            </div>
          ),
          thead: ({ children }) => <thead className="bg-gray-900">{children}</thead>,
          th: ({ children }) => <th className="border-b border-gray-700 px-4 py-2 text-left font-semibold text-gray-200">{children}</th>,
          td: ({ children }) => <td className="border-b border-gray-800 px-4 py-2">{children}</td>,
          hr: () => <hr className="border-gray-800 my-8" />,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
