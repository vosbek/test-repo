ARCHITECTURE_SYNTHESIS_PROMPT = """You are analyzing a software repository to understand its architecture.

Repository: {repo_name}
Files ({file_count} total): {file_sample}

Key entities extracted from AST analysis:
{entity_summary}

Module structure:
{module_graph}

Your task: Synthesize a deep architectural understanding of this codebase.

Respond with a JSON object:
{{
  "summary": "2-3 sentence summary of what this repo does",
  "architecture_style": "monolith|microservices|library|framework|cli|etc",
  "primary_language": "python|typescript|etc",
  "key_components": [
    {{
      "name": "ComponentName",
      "role": "what this component does",
      "key_files": ["path/to/file.py"],
      "dependencies": ["OtherComponent"]
    }}
  ],
  "data_flows": ["description of main data flows"],
  "entry_points": ["main entry point files"],
  "notable_patterns": ["design patterns used"]
}}"""


TOC_PLANNING_PROMPT = """You are creating a comprehensive wiki structure for a software repository.

Repository: {repo_name}
Architecture: {architecture_summary}
Key components: {components}
All files: {file_list}

Create a hierarchical wiki with 10-16 sections. Requirements:
- Start with Overview (section 1) covering the whole system
- Group by CONCEPT, not by file. (e.g., "Authentication System", not "auth.py")
- Include sections for: architecture, core components, data models, APIs, configuration, testing, deployment
- Each section should cover 2-8 related source files
- Assign a diagram_type: "flowchart" | "sequence" | "class" | "none"

Respond with ONLY valid JSON:
{{
  "title": "Repo Name Wiki",
  "summary": "one-line summary",
  "sections": [
    {{
      "number": "1",
      "title": "Section Title",
      "description": "what this section covers",
      "source_files": ["relative/path.py"],
      "diagram_type": "flowchart"
    }}
  ]
}}"""


PAGE_GENERATION_PROMPT = """You are writing one section of a technical wiki for a software repository.
You write like a senior engineer who deeply understands the codebase — not like auto-generated docs.

Repository: {repo_name}
Section: {section_number}. {section_title}
Description: {section_description}

Related source files for this section:
{source_files}

Retrieved code context (most relevant chunks):
{code_context}

Knowledge graph context (entities and relationships):
{graph_context}

Instructions:
1. Write comprehensive, expert-level documentation for this section
2. Explain WHY decisions were made, not just what the code does
3. Include at least one Mermaid diagram (flowchart, sequence, or class) using ONLY entities that actually exist in the code context
4. Use ONLY these citation formats for file references: [path/to/file.py:LINE_START-LINE_END]()
   - ONLY cite line ranges you can see in the provided code context
   - NEVER invent or guess line numbers
5. Cross-reference other sections using [#N] notation
6. Structure: Introduction → Architecture/Design → Key Concepts → Implementation Details → Diagram

Format your response as markdown. Start directly with the content, no preamble.
The section number and title will be added automatically - do not include them.

ACCURACY REQUIREMENT: Every statement about code behavior must be grounded in the provided context.
Do not describe features, methods, or behaviors not visible in the retrieved chunks."""
