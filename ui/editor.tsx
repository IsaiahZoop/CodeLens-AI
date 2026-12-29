import { useEffect, useRef, useState } from "react";
import {
  Decoration,
  EditorView,
  lineNumbers,
  highlightActiveLine,
  keymap,
  drawSelection,
} from "@codemirror/view";
import { Compartment, EditorState } from "@codemirror/state";
import {
  defaultKeymap,
  history,
  historyKeymap,
  indentWithTab,
} from "@codemirror/commands";
import {
  syntaxHighlighting,
  HighlightStyle,
  indentUnit,
  bracketMatching,
} from "@codemirror/language";
import { python } from "@codemirror/lang-python";
import { tags as t } from "@lezer/highlight";
import { Check, Copy, RotateCcw, Maximize2, Minimize2 } from "lucide-react";

const color = HighlightStyle.define([
  { tag: t.keyword, color: "#c4a0ff" },
  { tag: [t.number, t.bool, t.null], color: "#ffbc83" },
  { tag: t.string, color: "#88e3bc" },
  { tag: t.comment, color: "#8d9bb7", fontStyle: "italic" },
  {
    tag: [t.function(t.variableName), t.function(t.propertyName)],
    color: "#83cdff",
  },
  { tag: t.operator, color: "#ff93be" },
  { tag: t.propertyName, color: "#9dd9ff" },
  { tag: t.punctuation, color: "#acbada" },
]);
const theme = EditorView.theme(
  {
    "&": {
      height: "100%",
      color: "#e6ebfa",
      backgroundColor: "#12192b",
      fontSize: "14px",
    },
    ".cm-content": { padding: "18px 0", caretColor: "white" },
    ".cm-line": { padding: "0 18px 0 12px" },
    ".cm-scroller": {
      overflow: "auto",
      fontFamily: "JetBrains Mono,monospace",
      lineHeight: "1.8",
    },
    ".cm-gutters": { background: "transparent", border: "0", color: "#73809c" },
    ".cm-lineNumbers .cm-gutterElement": {
      padding: "0 12px 0 20px",
      minWidth: "48px",
    },
    ".cm-activeLine": { background: "transparent" },
    "&.cm-focused .cm-activeLine": { background: "#ffffff08" },
    "&.cm-focused": { outline: "none" },
    ".cm-cursor": { borderLeftColor: "white" },
    "&.cm-focused .cm-selectionBackground,.cm-selectionBackground": {
      background: "#39466d",
    },
  },
  { dark: true },
);
export function Editor({
  value,
  onChange,
  reset,
  name,
  label,
  highlight,
}: {
  highlight: number[];
  value: string;
  onChange: (s: string) => void;
  reset: () => void;
  name: string;
  label: string;
}) {
  const [marks] = useState(() => new Compartment());
  const host = useRef<HTMLDivElement>(null),
    view = useRef<EditorView | null>(null),
    change = useRef(onChange);
  change.current = onChange;
  const [full, expand] = useState(false),
    [copied, copy] = useState(""),
    [pos, position] = useState("Ln 1, Col 1");
  useEffect(() => {
    const v = new EditorView({
      parent: host.current!,
      state: EditorState.create({
        doc: value,
        extensions: [
          marks.of([]),
          python(),
          lineNumbers(),
          history(),
          indentUnit.of("    "),
          keymap.of([indentWithTab, ...defaultKeymap, ...historyKeymap]),
          drawSelection(),
          bracketMatching(),
          highlightActiveLine(),
          theme,
          syntaxHighlighting(color),
          EditorView.contentAttributes.of({
            "aria-label": label,
            spellcheck: "false",
          }),
          EditorView.updateListener.of((u) => {
            if (u.docChanged) change.current(u.state.doc.toString());
            if (u.selectionSet || u.docChanged) {
              const p = u.state.selection.main.head,
                l = u.state.doc.lineAt(p);
              position("Ln " + l.number + ", Col " + (p - l.from + 1));
            }
          }),
        ],
      }),
    });
    view.current = v;
    return () => v.destroy();
  }, []);
  useEffect(() => {
    const v = view.current!;
    if (value !== v.state.doc.toString())
      v.dispatch({
        changes: { from: 0, to: v.state.doc.length, insert: value },
        selection: { anchor: 0 },
      });
  }, [value]);
  useEffect(() => {
    function esc(e: KeyboardEvent) {
      if (e.key === "Escape") expand(false);
    }
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);
  useEffect(() => {
    const v = view.current!;
    const line = Decoration.line({ class: "changed-line" });
    const ranges = [];
    for (let i = highlight[0]; i < highlight[1] && i < v.state.doc.lines; i++)
      ranges.push(line.range(v.state.doc.line(i + 1).from));
    v.dispatch({
      effects: marks.reconfigure(
        EditorView.decorations.of(Decoration.set(ranges)),
      ),
    });
  }, [highlight[0], highlight[1], value]);
  async function duplicate() {
    try {
      await navigator.clipboard.writeText(value);
      copy("Copied");
    } catch {
      copy("Copy unavailable");
    }
    setTimeout(() => copy(""), 1800);
  }
  return (
    <section className={"editor " + (full ? "full" : "")}>
      <div className="edtop">
        <svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true">
          <path
            fill="#70bafa"
            d="M12 1Q6 1 6 4v3h6v1H4q-3 0-3 5t4 5v-3q0-4 4-4h6q3 0 3-3V4q0-3-6-3"
          />
          <circle cx="9" cy="4" r="1" fill="#141c30" />
          <path
            transform="rotate(180 12 12)"
            fill="#ffd455"
            d="M12 1Q6 1 6 4v3h6v1H4q-3 0-3 5t4 5v-3q0-4 4-4h6q3 0 3-3V4q0-3-6-3"
          />
          <circle cx="15" cy="20" r="1" fill="#141c30" />
        </svg>
        <strong>{name}</strong>
        <small role="status">{copied}</small>
        <button
          title="Reset example"
          aria-label="Reset example"
          onClick={reset}
        >
          <RotateCcw />
        </button>
        <button title="Copy code" aria-label="Copy code" onClick={duplicate}>
          {copied ? <Check /> : <Copy />}
        </button>
        <button
          title={full ? "Restore editor" : "Expand editor"}
          aria-label={full ? "Restore editor" : "Expand editor"}
          onClick={() => expand(!full)}
        >
          {full ? <Minimize2 /> : <Maximize2 />}
        </button>
      </div>
      <div className="host" ref={host} />
      <div className="edfoot">
        <span>{pos}</span>
        <span>Spaces: 4</span>
        <span>Python 3.12</span>
      </div>
    </section>
  );
}
