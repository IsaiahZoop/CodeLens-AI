import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  ArrowLeftRight,
  BookOpen,
  Boxes,
  Braces,
  ChartNoAxesColumn,
  Check,
  ChevronDown,
  CircleHelp,
  CodeXml,
  FileCode2,
  GitBranch,
  GitCompareArrows,
  Layers3,
  LoaderCircle,
  LockKeyhole,
  Play,
  Repeat2,
  ScanLine,
  ShieldCheck,
  TriangleAlert,
  X,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "@fontsource/jetbrains-mono/latin-400.css";
import { Editor } from "./editor";
import { samples } from "./examples";
import report from "../experiments.json";
import "./style.css";

type Metrics = Record<string, number>;
type Result = {
  metrics: Metrics[];
  error?: string;
  restart?: boolean;
  experimental_preference?: string;
  ranking_margin: number;
};
type Draft = { index: number; pair: string[]; saved?: string; result?: Result };
const initial = (index: number) => ({
  index,
  pair: [samples[index].a, samples[index].b],
});
const pretty = (k: string) =>
  (
    ({
      Eq: "Equal (==)",
      NotEq: "Not equal (!=)",
      Lt: "Less than (<)",
      LtE: "Less than or equal (<=)",
      Gt: "Greater than (>)",
      GtE: "Greater than or equal (>=)",
      Is: "Identity (is)",
      IsNot: "Identity (is not)",
      In: "Membership (in)",
      NotIn: "Membership (not in)",
      nodes: "AST nodes",
      nesting: "Max nesting depth",
      bool_links: "Boolean links",
      guards: "Guard clauses",
      handlers: "Exception handlers",
      complexity: "Cyclomatic complexity",
    }) as MetricsText
  )[k] || k[0].toUpperCase() + k.slice(1);
type MetricsText = Record<string, string>;
const nav = ["Analyze", "Compare", "Model report"];
const pages = ["analyze", "compare", "report"];
const page = () => Math.max(0, pages.indexOf(location.hash.slice(1)));
function Gauge({ value }: { value: number }) {
  return (
    <div className="gauge">
      <svg viewBox="0 0 120 120" aria-hidden="true">
        {Array.from({ length: 40 }, (_, i) => (
          <line
            key={i}
            x1="60"
            y1="5"
            x2="60"
            y2="16"
            transform={"rotate(" + i * 9 + " 60 60)"}
            stroke={i < Math.min(40, value * 2) ? "#6554ef" : "#e5e7f3"}
            strokeWidth="4.6"
            strokeLinecap="round"
          />
        ))}
      </svg>
      <b>{value}</b>
    </div>
  );
}
function Details({ r }: { r: Result }) {
  const [a, b] = r.metrics;
  const [only, setOnly] = useState(false);
  const keys = Object.keys(a);
  const changed = keys.filter((k) => b && b[k] !== a[k]);
  return (
    <>
      <div className="filterbar">
        <span>
          {b
            ? changed.length + " of " + keys.length + " changed"
            : keys.length + " structural measurements"}
        </span>
        {b && (
          <label>
            <input
              type="checkbox"
              checked={only}
              onChange={(e) => setOnly(e.target.checked)}
            />
            Changed only
          </label>
        )}
      </div>
      <div
        key={String(only)}
        tabIndex={0}
        role="region"
        aria-label="Scrollable measurements"
        className="measurements"
      >
        <table aria-label="Function metrics">
          <thead>
            <tr>
              <th scope="col">Measurement</th>
              <th scope="col">{b ? "A" : "Value"}</th>
              {b && (
                <>
                  <th scope="col">B</th>
                  <th scope="col">B − A</th>
                </>
              )}
            </tr>
          </thead>
          <tbody>
            {(only ? changed : keys).map((k) => {
              const diff = b ? b[k] - a[k] : 0;
              return (
                <tr key={k} className={diff ? "diff" : ""}>
                  <th scope="row">{pretty(k)}</th>
                  <td>{a[k]}</td>
                  {b && (
                    <>
                      <td>{b[k]}</td>
                      <td>
                        {diff > 0 ? "+" : ""}
                        {diff}
                      </td>
                    </>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
        {only && !changed.length && (
          <p className="nochanges">All 26 measurements match.</p>
        )}
      </div>
    </>
  );
}
function Results({ r, more }: { r: Result; more: () => void }) {
  const [a, b] = r.metrics;
  if (b) {
    const tie = r.experimental_preference === "tie";
    return (
      <section className="panel comparison">
        <div>
          <strong className="eyebrow">Gradient boosting · Experimental</strong>
          <h2>
            {tie
              ? "No preference"
              : "Model favors revision " + r.experimental_preference}
          </h2>
          <p>
            Ranking margin <b>{r.ranking_margin.toFixed(3)}</b>.{" "}
            {tie
              ? "The scores are tied."
              : Math.abs(r.ranking_margin) < 0.05
                ? "The preference is very weak."
                : "The model ranks this version closer to past repairs."}{" "}
            This does not establish correctness.
          </p>
        </div>
        <div>
          {["nodes", "complexity", "guards"].map((k) => (
            <div className="row" key={k}>
              {pretty(k)}
              <b>
                {a[k]} <ArrowRight /> {b[k]}
              </b>
            </div>
          ))}
        </div>
        <button className="link" onClick={more}>
          Compare all 26 metrics <ArrowRight />
        </button>
      </section>
    );
  }
  const n = a.complexity;
  return (
    <section className="panel results">
      <div className="panelhead">
        <Activity />
        <h2>Analysis results</h2>
        <span className="ok">
          <Check /> Complete
        </span>
      </div>
      <div className="summary">
        <Gauge value={n} />
        <div>
          <h3>Cyclomatic complexity</h3>
          <span className={n <= 5 ? "low" : "moderate"}>
            {n <= 5 ? "Low" : n <= 10 ? "Moderate" : "High"} complexity
          </span>
          <p>
            {n <= 5
              ? "Few independent paths through this function."
              : "Review branches and test each decision path."}
          </p>
        </div>
      </div>
      <div className="structure">
        <h3>Code structure</h3>
        {(
          [
            ["statements", FileCode2],
            ["parameters", Braces],
            ["conditions", GitBranch],
            ["loops", Repeat2],
            ["nesting", Layers3],
            ["nodes", Boxes],
          ] as const
        ).map(([k, Icon]) => (
          <div className="row" key={k}>
            <Icon />
            {pretty(k)}
            <b>{a[k]}</b>
          </div>
        ))}
      </div>
      <button className="link" onClick={more}>
        View all 26 metrics <ArrowRight />
      </button>
    </section>
  );
}
function Report() {
  const d = report.development,
    e = report.external;
  return (
    <>
      <div className="heading">
        <div>
          <h1>Model report</h1>
          <p>
            How well does the model identify the recorded repair in a pair of
            Python functions?
          </p>
        </div>
      </div>
      <div className="report">
        <section className="panel">
          <h2>Repair ranking accuracy</h2>
          <p>2,983 comparisons · 24 projects · Five project-held-out folds</p>
          {(["boost", "forest", "size", "v1"] as const).map((k, i) => (
            <div className="bar" key={k}>
              <div>
                {
                  [
                    "Gradient boosting",
                    "Random forest",
                    "Larger syntax tree",
                    "Logistic regression",
                  ][i]
                }
                <b>{(100 * d[k].score).toFixed(2)}%</b>
              </div>
              <div>
                <i style={{ width: d[k].score * 100 + "%" }} />
              </div>
            </div>
          ))}
          <p>
            Each tie earns half a point. Gradient boosting beat the larger-tree
            rule across all five development folds.
          </p>
        </section>
        <section className="panel">
          <h2>What the results mean</h2>
          <p>
            The model compares 73 changes in code structure. A positive margin
            favors B, a negative margin favors A. A margin near zero is a weak
            preference.
          </p>
          <h3>Where it struggles</h3>
          <p>
            When repairs removed structure, boosting earned just 73 points on
            740 pairs. A preference is no substitute for tests.
          </p>
          <h3>Independent check</h3>
          <p>
            On 40 QuixBugs examples, boosting scored{" "}
            {(e.boost.score * 100).toFixed(2)}% versus 70% for the size rule.
            The entire improvement came from one tie.
          </p>
          <a
            href="https://github.com/dessertlab/PyResBugs"
            target="_blank"
            rel="noreferrer"
          >
            PyResBugs dataset ↗
          </a>
          　
          <a
            href="https://github.com/jkoppel/QuixBugs"
            target="_blank"
            rel="noreferrer"
          >
            QuixBugs ↗
          </a>
        </section>
      </div>
    </>
  );
}
function App() {
  const [mode, setMode] = useState(page),
    [drafts, setDrafts] = useState<Draft[]>([initial(0), initial(2)]);
  const [busy, loading] = useState(false),
    [modal, open] = useState(""),
    [menu, toggle] = useState(false);
  const engine = useRef<Worker | null>(null),
    dialog = useRef<HTMLDialogElement>(null),
    popup = useRef<HTMLDivElement>(null);
  const idx = mode === 1 ? 1 : 0,
    d = drafts[idx],
    sample = samples[d.index],
    cmp = mode === 1;
  const key = (v: string[]) => JSON.stringify(v.slice(0, idx + 1));
  const changed = d.saved !== key(d.pair);
  const output = useRef<HTMLDivElement>(null);
  const lines = d.pair.map((t) => t.split("\n"));
  let prefix = 0,
    suffix = 0;
  if (cmp) {
    const limit = Math.min(lines[0].length, lines[1].length);
    while (prefix < limit && lines[0][prefix] === lines[1][prefix]) prefix++;
    while (
      suffix < limit - prefix &&
      lines[0].at(-suffix - 1) === lines[1].at(-suffix - 1)
    )
      suffix++;
  }
  const update = (patch: Partial<Draft>) =>
    setDrafts((prev) =>
      prev.map((x, i) => (i === idx ? { ...x, ...patch } : x)),
    );
  function run(pair = d.pair) {
    if (busy) return;
    const saved = key(pair);
    const fail = (error: string) => {
      engine.current?.terminate();
      engine.current = null;
      loading(false);
      update({ saved, result: { error } as Result });
    };
    if (pair.slice(0, idx + 1).some((v) => !v.trim() || v.length > 32000))
      return fail(
        "Enter one Python function per editor, up to 32,000 characters.",
      );
    loading(true);
    const fresh = !engine.current;
    const w = (engine.current ??= new Worker("./worker.js"));
    const timer = setTimeout(
      () => fail("Analysis timed out. Try a shorter function or run again."),
      fresh ? 30000 : 5000,
    );
    w.onmessage = ({ data }) => {
      clearTimeout(timer);
      if (data.restart) return fail(data.error);
      update({ saved, result: data });
      loading(false);
    };
    w.onerror = () => {
      clearTimeout(timer);
      fail("Analyzer unavailable. Refresh the page to try again.");
    };
    w.postMessage(pair.slice(0, idx + 1));
  }
  useEffect(() => {
    const hash = () => {
      setMode(page());
      toggle(false);
      open("");
      window.scrollTo(0, 0);
    };
    const close = (e: MouseEvent) => {
      if (!popup.current?.contains(e.target as Node)) toggle(false);
    };
    window.addEventListener("hashchange", hash);
    document.addEventListener("click", close);
    return () => {
      engine.current?.terminate();
      window.removeEventListener("hashchange", hash);
      document.removeEventListener("click", close);
    };
  }, []);
  useEffect(() => {
    if (mode < 2 && !busy && !d.saved) run();
  }, [mode, busy]);
  useEffect(() => {
    if (modal) {
      dialog.current?.showModal();
      dialog.current?.querySelector<HTMLElement>(".measurements")?.focus();
    } else dialog.current?.close();
  }, [modal]);
  useEffect(() => {
    function keys(e: KeyboardEvent) {
      if (e.key === "Escape") toggle(false);
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && mode < 2 && !modal) {
        e.preventDefault();
        e.stopPropagation();
        run();
      }
    }
    document.addEventListener("keydown", keys, true);
    return () => document.removeEventListener("keydown", keys, true);
  });
  const edit = (i: number, v: string) =>
    update({ pair: d.pair.map((s, j) => (j === i ? v : s)) });
  return (
    <>
      <header>
        <div className="shell top">
          <a className="brand" href="#analyze">
            <span>
              <CodeXml />
            </span>
            CodeLens<em>AI</em>
          </a>
          <nav>
            {[ScanLine, GitCompareArrows, ChartNoAxesColumn].map((Icon, i) => (
              <a
                key={i}
                aria-current={mode === i ? "page" : undefined}
                className={mode === i ? "active" : ""}
                href={"#" + pages[i]}
              >
                <Icon />
                {nav[i]}
              </a>
            ))}
          </nav>
          <div className="tools">
            <span>
              <i />
              Local runtime
            </span>
            <button
              title="How to use CodeLens"
              aria-label="Help"
              onClick={() => open("Help")}
            >
              <CircleHelp />
            </button>
          </div>
        </div>
      </header>
      <main className="shell">
        {mode === 2 ? (
          <Report />
        ) : (
          <>
            <div className="heading">
              <div>
                <h1>{cmp ? "Compare revisions" : "Analyze function"}</h1>
                <p>
                  {cmp
                    ? "Compare two Python functions with the same name."
                    : "Paste a Python function or try an example to explore its structure."}
                </p>
              </div>
              <div className="actions">
                <div ref={popup}>
                  <button
                    className="secondary"
                    aria-expanded={menu}
                    onClick={() => toggle(!menu)}
                  >
                    <BookOpen />
                    Load example
                    <ChevronDown />
                  </button>
                  {menu && (
                    <div className="menu">
                      {samples.map((s, i) => (
                        <button
                          key={i}
                          disabled={busy}
                          onClick={() => {
                            const v = initial(i);
                            update(v);
                            toggle(false);
                            run(v.pair);
                          }}
                        >
                          {s.name}
                          {i === d.index && <Check />}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
                {cmp && (
                  <button
                    className="secondary swap"
                    title="Swap revisions"
                    aria-label="Swap revisions"
                    disabled={busy}
                    onClick={() => {
                      const pair = [...d.pair].reverse();
                      update({ pair });
                      run(pair);
                    }}
                  >
                    <ArrowLeftRight />
                  </button>
                )}
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => run()}
                >
                  {busy ? (
                    <LoaderCircle className="spin" />
                  ) : (
                    <Play fill="currentColor" />
                  )}
                  {busy ? "Analyzing…" : cmp ? "Compare" : "Analyze code"}
                  <kbd>Ctrl ↵</kbd>
                </button>
              </div>
            </div>
            {!changed && !busy && d.result && (
              <button
                className="jump"
                onClick={() =>
                  output.current?.scrollIntoView({ block: "center" })
                }
              >
                <Activity />
                {d.result.error
                  ? "Check your code"
                  : cmp
                    ? d.result.experimental_preference === "tie"
                      ? "No preference"
                      : "Model favors revision " +
                        d.result.experimental_preference
                    : "Cyclomatic complexity · " +
                      d.result.metrics[0].complexity}
                <ChevronDown />
              </button>
            )}
            <div className={cmp ? "workspace compare" : "workspace"}>
              {d.pair.slice(0, idx + 1).map((v, i) => (
                <Editor
                  highlight={cmp ? [prefix, lines[i].length - suffix] : [0, 0]}
                  key={mode + "-" + i}
                  label={cmp ? "Revision " + "AB"[i] : "Python function"}
                  name={
                    cmp
                      ? "Revision " + "AB"[i]
                      : (v === sample.a ? sample.file : "function") + ".py"
                  }
                  value={v}
                  onChange={(s) => edit(i, s)}
                  reset={() => edit(i, i ? sample.b : sample.a)}
                />
              ))}
              <div ref={output} className="output" aria-live="polite">
                {busy || changed || d.result?.error || !d.result ? (
                  <section className="panel empty">
                    {busy ? (
                      <LoaderCircle className="spin" />
                    ) : changed ? (
                      <CodeXml />
                    ) : (
                      <TriangleAlert />
                    )}
                    <h2>
                      {busy
                        ? "Analyzing locally…"
                        : changed
                          ? "Code changed"
                          : "Check your code"}
                    </h2>
                    <p>
                      {busy
                        ? "Preparing the Python analyzer in this browser."
                        : changed
                          ? "Run " +
                            (cmp ? "Compare" : "Analyze code") +
                            " to refresh the results."
                          : d.result?.error}
                    </p>
                  </section>
                ) : (
                  <Results r={d.result} more={() => open("All metrics")} />
                )}
              </div>
            </div>
          </>
        )}
        <footer>
          <a href="./notices.txt" target="_blank" rel="noreferrer">
            Third-party notices ↗
          </a>
          <span>
            <LockKeyhole />
            Your code stays in this browser.
          </span>
          <span>
            <ShieldCheck />
            Static analysis · Code is never executed
          </span>
        </footer>
      </main>
      <dialog
        aria-labelledby="dialog-title"
        ref={dialog}
        onCancel={() => open("")}
        onClick={(e) => {
          if (e.target === dialog.current) open("");
        }}
      >
        <div className="modal">
          <div className="panelhead">
            <h2 id="dialog-title">{modal}</h2>
            <button aria-label="Close" onClick={() => open("")}>
              <X />
            </button>
          </div>
          {modal === "Help" ? (
            <>
              <h3>Analyze a function</h3>
              <p>
                Paste one complete Python function. Use Ctrl + Enter or the main
                button. The complexity estimate starts at one and adds branches
                and Boolean decisions. The ring fills at 20. Low means 1–5,
                moderate 6–10 and high 11 or above.
              </p>
              <h3>Compare revisions</h3>
              <p>
                Use two functions with the same name. The model favors code
                resembling past repairs. Use the swap button to check the
                reverse order.
              </p>
              <h3>Editor controls</h3>
              <p>
                Reset restores the selected sample. Loading an example replaces
                edits in this mode. Press Escape then Tab to leave the editor.
                Refreshing clears edits.
              </p>
            </>
          ) : (
            modal && d.result?.metrics && <Details r={d.result} />
          )}
        </div>
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
