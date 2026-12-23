import type { Source } from "@/types";

const RELIABILITY = { high: "Strong source", medium: "Fair source", low: "Weak source" } as const;

// Text with citations such as [3] or [1, 4]. Each number links to its entry in the source list.
export function Cited({ text, sources }: { text: string; sources: Source[] }) {
  const listed = new Set(sources.map((s) => s.number));
  return (
    <>
      {text.split(/(\[\d+(?:,\s*\d+)*\])/).map((part, i, parts) => {
        // Plain text. The space before a citation goes, so the number sits against its word
        if (i % 2 === 0) return i < parts.length - 1 ? part.trimEnd() : part;
        const numbers = part.slice(1, -1).split(",").map((n) => Number(n.trim())).filter((n) => listed.has(n));
        if (numbers.length === 0) return null;
        return (
          <sup key={i} className="cite">
            {numbers.map((n) => (
              <a key={n} href={`#source-${n}`} aria-label={`Source ${n}`}>{n}</a>
            ))}
          </sup>
        );
      })}
    </>
  );
}

export function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;
  return (
    <div className="sources">
      <h3>Sources</h3>
      <ol>
        {sources.map((s) => (
          <li key={s.number} id={`source-${s.number}`} value={s.number}>
            <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>
            <span className="host"> {new URL(s.url).hostname.replace(/^www\./, "")}</span>
            {s.reliability && (
              <span className={`grade ${s.reliability}`}>
                {RELIABILITY[s.reliability]}{s.why ? `: ${s.why.replace(/\.$/, "").toLowerCase()}` : ""}
              </span>
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}

// The sources worth listing: those the research used, and any the given texts cite.
export function usedSources(sources: Source[] | null, texts: string[]): Source[] {
  const cited = new Set(texts.join(" ").match(/\d+(?=[\d,\s]*\])/g)?.map(Number));
  return (sources ?? []).filter((s) => s.reliability || cited.has(s.number));
}
