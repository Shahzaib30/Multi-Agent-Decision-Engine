// The debate floor: one column per option, one row per round. Agents stand under the option they
// back, so a change of mind is visible as a move to another column.
import type { CSSProperties } from "react";
import type { Progress } from "@/lib/useDecision";
import type { Argument } from "@/types";

export function Floor({ progress }: { progress: Progress }) {
  const { options, debate, ballots, tally } = progress;
  const columns = options.length ? options : [...new Set(debate.map((a) => a.position))];
  const rounds = [...new Set(debate.map((a) => a.round))].sort((a, b) => a - b);
  const topScore = Math.max(...Object.values(tally?.scores ?? {}), 1);
  const at = (option: string) => (option === tally?.winner ? "cell won" : "cell");

  return (
    <div className="floor" style={{ "--options": columns.length } as CSSProperties}>
      <div className="row heads">
        {columns.map((option) => (
          <h3 key={option} className={at(option)}>{option}</h3>
        ))}
      </div>

      {rounds.map((round) => (
        <div className="row" key={round}>
          <p className="round">{round > 2 ? "Tiebreak round" : `Round ${round}`}</p>
          {columns.map((option) => {
            const here = debate.filter((a) => a.round === round && a.position === option);
            return (
              <div key={option} className={here.length ? at(option) : `${at(option)} empty`}>
                {here.length > 0 && <p className="option-name">{option}</p>}
                {here.map((a) => <Speech key={a.agent_type} speech={a} movedFrom={previous(debate, a)} />)}
              </div>
            );
          })}
        </div>
      ))}

      {ballots.length > 0 && (
        <div className="row">
          <p className="round">Vote</p>
          {columns.map((option) => {
            const first = ballots.filter((b) => b.ranked_options[0] === option);
            return (
              <div key={option} className={at(option)}>
                <p className="option-name">{option}</p>
                {tally && (
                  <div className="bar">
                    <span style={{ width: `${((tally.scores[option] ?? 0) / topScore) * 100}%` }} />
                    <b>{(tally.scores[option] ?? 0).toFixed(1)} points</b>
                  </div>
                )}
                {first.map((b) => (
                  <p key={b.agent_type} className="ballot">
                    <Agent type={b.agent_type} /> first choice, {Math.round(b.confidence * 100)}% sure
                  </p>
                ))}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function previous(debate: Argument[], a: Argument): string | null {
  if (a.stance === "challenge") return null;   // an assigned argument is not a change of mind
  const before = debate
    .filter((b) => b.agent_type === a.agent_type && b.round < a.round && b.stance !== "challenge")
    .at(-1);
  return before && before.position !== a.position ? before.position : null;
}

function Speech({ speech, movedFrom }: { speech: Argument; movedFrom: string | null }) {
  return (
    <article className="speech">
      <p>
        <Agent type={speech.agent_type} />
        {movedFrom && <span className="moved">changed from “{movedFrom}”</span>}
        {speech.stance === "challenge" && (
          <span className="moved">asked to argue the other side, because everyone agreed</span>
        )}
      </p>
      {speech.acknowledged_opposing_point && (
        <p className="concession">Accepts: {speech.acknowledged_opposing_point}</p>
      )}
      <p>{speech.argument}</p>
    </article>
  );
}

export function Agent({ type }: { type: string }) {
  return <span className={`agent ${type}`}>{type[0].toUpperCase() + type.slice(1)}</span>;
}
