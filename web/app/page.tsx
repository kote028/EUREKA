"use client";
import { useEffect, useRef, useState } from "react";
import cytoscape from "cytoscape";
const api = process.env.NEXT_PUBLIC_API || "http://127.0.0.1:8000";
type Paper = {
  id: string;
  title: string;
  url: string;
  year: number;
  authors: string[];
  citations: number;
  source?: string;
};
type Gap = {
  method: string;
  task: string;
  evidence: string[][];
  confidence: number;
  signals: Record<string, number | null>;
  warning: string;
};
type Workspace = {
  archive?: { papers: number; citations: number; source: string };
  role: string;
  version: string;
  papers: Paper[];
  edges: string[][];
  topics: Record<string, number>;
  centrality: Record<string, number>;
  nodes: number;
  relations: number;
  abstracts: number;
  gaps: Gap[];
  experiments: any[];
  conflicts: any[];
  encoder: string;
  trials: any[];
  pilot_cora: any;
  execution_enabled: boolean;
};
const tabs = [
  "Atlas",
  "Library",
  "Research gaps",
  "Hypothesis lab",
  "Conflicts",
  "Experiments",
  "Ontology",
  "Archive",
];
const fmt = (n: number) => n.toLocaleString("en-US");
function MapView({
  w,
  focus,
  select,
  citations,
}: {
  w: Workspace;
  focus: string;
  select: (x: string) => void;
  citations: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const ids = new Set(w.papers.map((p) => p.id));
    const links = w.edges.filter(([a, b, r]) =>
      citations ? r === "CITES" : r === "MENTIONS" && w.topics[b],
    );
    const neighbors = (node: string) =>
      links
        .filter(([a, b]) => a === node || b === node)
        .map(([a, b]) => (a === node ? b : a));
    const first = neighbors(focus).slice(0, 22);
    const nodes = Array.from(
      new Set([
        focus,
        ...first,
        ...first.flatMap((n) => neighbors(n).slice(0, 5)),
      ]),
    ).slice(0, 75);
    const cy = cytoscape({
      container: ref.current,
      elements: [
        ...nodes.map((id) => {
          const p = w.papers.find((x) => x.id === id);
          return {
            data: {
              id,
              label: p ? (id === focus ? p.title.slice(0, 32) + "…" : "") : id,
              diam: id === focus ? 38 : ids.has(id) ? 13 : 23,
              color:
                id === focus ? "#fb7048" : ids.has(id) ? "#396de8" : "#158372",
            },
          };
        }),
        ...links
          .filter(([a, b]) => nodes.includes(a) && nodes.includes(b))
          .map(([source, target]) => ({ data: { source, target } })),
      ],
      style: [
        {
          selector: "node",
          style: {
            width: "data(diam)",
            height: "data(diam)",
            "background-color": "data(color)",
            label: "data(label)",
            "font-size": 12,
            "font-weight": 600,
            "text-margin-y": -6,
            "text-background-color": "#fafbf8",
            "text-background-opacity": 0.95,
            "text-background-padding": "3px",
            color: "#184437",
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.3,
            "line-color": "#b8c8d9",
            "target-arrow-color": "#b8c8d9",
            "target-arrow-shape": citations ? "triangle" : "none",
            "curve-style": "bezier",
            opacity: 0.85,
          },
        },
      ],
      layout: {
        name: "cose",
        animate: false,
        padding: 40,
        nodeRepulsion: () => 15000,
        idealEdgeLength: () => 75,
      },
      maxZoom: 3,
      minZoom: 0.15,
    });
    cy.on("tap", "node", (e) => select(e.target.id()));
    return () => {
      cy.destroy();
    };
  }, [w, focus, citations]);
  return <div className="map" ref={ref} />;
}
export default function Page() {
  const [key, setKey] = useState(""),
    [w, set] = useState<Workspace>(),
    [tab, T] = useState(0),
    [query, Q] = useState(""),
    [hits, H] = useState<string[] | null>(null),
    [focus, F] = useState("attention"),
    [cite, C] = useState(false),
    [run, R] = useState<any>(),
    [error, E] = useState(""),
    [schema, S] = useState<any>(),
    [name, N] = useState(""),
    [parent, P] = useState("Algorithm"),
    [preview, V] = useState(""),
    [mode, M] = useState("hybrid"),
    [trial, J] = useState(""),
    [reviews, setReviews] = useState<Record<string, any>>({}),
    [verification, setVerification] = useState<any>(),
    [details, setDetails] = useState<any>(),
    [progress, setProgress] = useState(""),
    [busy, B] = useState(false);
  async function call(path: string, body?: unknown) {
    E("");
    const res = await fetch(api + path, {
      headers: {
        Authorization: "Bearer " + key,
        "Content-Type": "application/json",
      },
      method: body === undefined ? "GET" : "POST",
      body: JSON.stringify(body),
    });
    if (!res.ok)
      throw Error(
        res.status === 401
          ? "Check the workspace key."
          : res.status === 403
            ? "An editor key is required."
            : (await res.text()).slice(0, 200),
      );
    return path.endsWith("/report") ? res.text() : res.json();
  }
  async function act(fn: () => Promise<void>) {
    B(true);
    try {
      await fn();
    } catch (e) {
      E(String(e));
    } finally {
      B(false);
    }
  }
  async function refresh() {
    const d = await call("/workspace");
    S(await call("/ontology"));
    setReviews(await call("/reviews"));
    set(d);
  }
  if (!w)
    return (
      <>
        <header className="welcome">
          <strong>
            <i>✳</i> Eureka
          </strong>
          <a href="https://github.com/kote028/EUREKA">GitHub ↗</a>
        </header>
        <main className="login">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act(refresh);
            }}
          >
            <h1>
              Find your next
              <br />
              <em>question.</em>
            </h1>
            <p>Explore the literature, follow citations and test an idea.</p>
            <div className="entry">
              <input
                autoFocus
                aria-label="Workspace key"
                placeholder="Workspace key"
                type="password"
                value={key}
                onChange={(e) => setKey(e.target.value.trim())}
              />
              <button disabled={busy}>
                {busy ? "Opening…" : "Open workspace →"}
              </button>
            </div>
            {error && <p role="alert">{error}</p>}
            <p className="guest">
              No key?{" "}
              <a href="https://kote028.github.io/EUREKA/">
                Explore the public atlas ↗
              </a>
            </p>
          </form>
          <div className="collection">
            {[
              "Neural networks",
              "Forecasting",
              "Graph learning",
              "Recommendation",
            ].map((topic, i) => (
              <a
                href={
                  "https://kote028.github.io/EUREKA/?q=" +
                  encodeURIComponent(topic)
                }
                key={topic}
              >
                <img src={"/art/" + i + ".svg"} alt="" />
                {topic} ↗
              </a>
            ))}
          </div>
        </main>
      </>
    );
  const paper = w.papers.find((p) => p.id === focus);
  const list = hits
    ? hits.map((id) => w.papers.find((p) => p.id === id)!)
    : w.papers;
  const topics = Object.entries(w.topics).sort((a, b) => b[1] - a[1]);
  const card = (p: Paper, index = 0) => (
    <article key={p.id}>
      {tab === 1 && (
        <button
          className="illustration"
          aria-label={"View graph for " + p.title}
          onClick={() => {
            F(p.id);
            C(false);
            T(0);
          }}
        >
          <img alt="" src={"/art/" + (index % 8) + ".svg"} />
        </button>
      )}
      <small>
        {p.year}　·　
        {p.source === "arxiv" || !p.source
          ? "Citation count unavailable"
          : fmt(p.citations) + " source citations"}
      </small>
      <button
        className="title"
        onClick={() => {
          F(p.id);
          T(0);
        }}
      >
        {p.title}
      </button>
      <p>{p.authors.slice(0, 3).join(" · ")}</p>
      <a href={p.url} target="_blank" rel="noreferrer">
        Source ↗
      </a>
    </article>
  );
  const post = async (i: number) => {
    const r = await call("/jobs?candidate=" + i, {});
    localStorage.setItem("thread", r.thread);
    T(3);
    R(null);
    try {
      for (let step = 0; step < 120; step++) {
        const state = await call("/runs/" + r.thread);
        if (state.job?.startsWith("failed")) throw Error(state.job);
        if (state.job === "ready") {
          R(state);
          return;
        }
        setProgress(state.job + " · " + (state.history || []).join(" → "));
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
      throw Error(
        "Run is taking longer than expected. Use Restore run to check it.",
      );
    } finally {
      setProgress("");
    }
  };
  function save(data: string, file: string) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([data]));
    a.download = file;
    a.click();
    URL.revokeObjectURL(a.href);
  }
  return (
    <>
      <header>
        <strong>
          <i>✳</i> Eureka
        </strong>
        <span>Research intelligence</span>
        <label className="ml-auto">
          ●　{w.role}　/　{w.version.slice(0, 7)}
        </label>
        <button className="plain" onClick={() => location.reload()}>
          Lock
        </button>
      </header>
      <main>
        <nav>
          {tabs.slice(0, w.archive ? 8 : 7).map((t, i) => (
            <button
              key={t}
              className={tab === i ? "active" : ""}
              onClick={() => T(i)}
            >
              {t}
            </button>
          ))}
        </nav>
        {tab === 7 && w.archive ? (
          <Archive info={w.archive} call={call} />
        ) : (
          <section className="hero">
            <h1>
              {tab === 0 ? (
                <>
                  Knowledge <em>atlas.</em>
                </>
              ) : (
                tabs[tab]
              )}
            </h1>
            <form
              className="search"
              onSubmit={(e) => {
                e.preventDefault();
                act(async () => {
                  H(
                    query.trim()
                      ? (
                          await call(
                            "/search?q=" +
                              encodeURIComponent(query) +
                              "&mode=" +
                              mode,
                          )
                        ).hits.map((x: any) => x.id)
                      : null,
                  );
                  T(1);
                });
              }}
            >
              <input
                aria-label="Search literature"
                placeholder="Search papers and concepts"
                value={query}
                onChange={(e) => Q(e.target.value)}
              />
              <select
                aria-label="Retrieval method"
                value={mode}
                onChange={(e) => M(e.target.value)}
              >
                {["hybrid", "bm25", "vector", "fusion"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
              <button>Search</button>
            </form>
            {tab === 0 && (
              <div className="shortcuts">
                {[
                  "attention",
                  "forecasting",
                  "classification",
                  "recommendation",
                  "pre-training",
                ]
                  .filter((topic) => w.topics[topic])
                  .map((topic) => (
                    <button
                      key={topic}
                      aria-pressed={focus === topic && !cite}
                      onClick={() => {
                        F(topic);
                        C(false);
                      }}
                    >
                      {topic}
                    </button>
                  ))}
              </div>
            )}
          </section>
        )}
        {busy && <p role="status">{progress || "Working…"}</p>}
        {error && <p role="alert">{error}</p>}
        {tab === 0 && (
          <>
            <div className="stats">
              {[
                [w.papers.length, "Papers"],
                [w.nodes, "Entities"],
                [w.relations, "Relationships"],
                [
                  w.edges.filter((e) => e[2] === "CITES").length,
                  "Internal citations",
                ],
              ].map(([n, t]) => (
                <div key={t}>
                  <small>{t}</small>
                  <b>{fmt(+n)}</b>
                </div>
              ))}
            </div>
            <div className="columns">
              <section className="panel">
                <div className="toolbar">
                  <button
                    className={!cite ? "" : "plain"}
                    onClick={() => C(false)}
                  >
                    Concepts
                  </button>
                  <button
                    className={cite ? "" : "plain"}
                    onClick={() => {
                      C(true);
                      if (!paper)
                        F(
                          w.papers
                            .slice()
                            .sort(
                              (a, b) => w.centrality[b.id] - w.centrality[a.id],
                            )[0].id,
                        );
                    }}
                  >
                    Citations
                  </button>
                  <small className="ml-auto">Two hops · up to 75 nodes</small>
                </div>
                <MapView w={w} focus={focus} select={F} citations={cite} />
                <footer>
                  🟠 Focus　　 🔵 Paper　　 🟢 Concept　 ·　 Select a node to
                  explore
                </footer>
              </section>
              <aside className="panel">
                <small>Selected {paper ? "paper" : "concept"}</small>
                {paper ? (
                  <>
                    {card(paper)}
                    <button
                      className="plain"
                      onClick={() =>
                        act(async () =>
                          setDetails(
                            await call(
                              "/papers/" + encodeURIComponent(paper.id),
                            ),
                          ),
                        )
                      }
                    >
                      Inspect evidence
                    </button>
                    {details?.paper.id === paper.id && (
                      <>
                        <p>
                          {details.paper.source} · retrieved{" "}
                          {details.paper.fetched.slice(0, 10)}
                        </p>
                        {details.relations
                          .filter((r: any) => r.relation === "MENTIONS")
                          .map((r: any) => (
                            <article key={r.target}>
                              <b>{r.target}</b>
                              <p>“{r.evidence}”</p>
                              <small>
                                {r.extractor || r.status} ·{" "}
                                {r.confidence.toFixed(2)}
                              </small>
                            </article>
                          ))}
                      </>
                    )}
                    <p>PageRank {w.centrality[focus].toFixed(5)}</p>
                    <div>
                      {w.edges
                        .filter(([a, b, r]) => a === focus && r === "MENTIONS")
                        .map(([, b]) => (
                          <button
                            className="chip"
                            key={b}
                            onClick={() => {
                              C(false);
                              F(b);
                            }}
                          >
                            {b}
                          </button>
                        ))}
                    </div>
                  </>
                ) : (
                  <>
                    <h2>{focus}</h2>
                    <p>{w.topics[focus] || 0} papers mention this concept</p>
                    {w.papers
                      .filter((p) =>
                        w.edges.some(([a, b]) => a === p.id && b === focus),
                      )
                      .slice(0, 6)
                      .map(card)}
                  </>
                )}
              </aside>
            </div>
            <section className="panel mt-5">
              <small>Concept frequency</small>
              <div>
                {topics.slice(0, 18).map(([x, n]) => (
                  <button
                    key={x}
                    className="chip"
                    onClick={() => {
                      F(x);
                      C(false);
                    }}
                  >
                    {x} · {n}
                  </button>
                ))}
              </div>
            </section>
          </>
        )}
        {tab === 1 && (
          <>
            <p>
              {list.length} papers · {w.encoder} vectors · {w.abstracts}{" "}
              abstracts　
              <button
                className="plain"
                onClick={() => {
                  Q("");
                  H(null);
                }}
              >
                Show all
              </button>
            </p>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {list.map(card)}
            </div>
          </>
        )}
        {tab === 2 && (
          <div className="grid md:grid-cols-2 gap-4">
            {w.gaps.map((g, i) => (
              <article key={i}>
                <img
                  className="gapArt"
                  alt=""
                  src={"/art/" + ((i + 2) % 8) + ".svg"}
                />
                <small>
                  Candidate {i + 1} · Support heuristic{" "}
                  {Math.round(g.confidence * 100)}%
                </small>
                <h2>
                  {g.method} × {g.task}
                </h2>
                <p>{g.warning}</p>
                <div>
                  {Object.entries(g.signals).map(
                    ([x, n]) =>
                      n != null && (
                        <span className="chip" key={x}>
                          {x.replaceAll("_", " ")} {+n.toFixed(2)}
                        </span>
                      ),
                  )}
                </div>
                <details>
                  <summary>Background papers</summary>
                  {g.evidence
                    .flat()
                    .map((id) => card(w.papers.find((p) => p.id === id)!))}
                </details>
                <button disabled={busy} onClick={() => act(() => post(i))}>
                  Prepare proposal →
                </button>
              </article>
            ))}
          </div>
        )}
        {tab === 3 &&
          (!run ? (
            <article>
              <p>
                Choose a candidate to start a review or restore the last local
                run.
              </p>
              <button onClick={() => T(2)}>Browse gaps</button>{" "}
              <button
                className="plain"
                onClick={() =>
                  act(async () => {
                    const id = localStorage.getItem("thread");
                    if (!id) throw Error("No saved run");
                    const result = await call("/runs/" + id);
                    if (!result.proposal || !result.plan)
                      throw Error(result.job || "Incomplete run");
                    R(result);
                  })
                }
              >
                Restore run
              </button>
            </article>
          ) : (
            <div className="columns">
              <article>
                <small>{run.proposal.status}</small>
                <h2>{run.proposal.question}</h2>
                <p>{run.proposal.hypothesis}</p>
                <p>{run.proposal.rationale}</p>
                <p>{run.critique.join(" ")}</p>
                <p>Conflicts · {run.proposal.conflicts}</p>
                <pre>{JSON.stringify(run.proposal.scores, null, 2)}</pre>
                <details open>
                  <summary>Experimental plan</summary>
                  <pre>{JSON.stringify(run.plan, null, 2)}</pre>
                </details>
                <details key={run.thread}>
                  <summary>
                    Independent review ·{" "}
                    {Object.keys(reviews[run.thread] || {}).length} recorded
                  </summary>
                  <p>
                    Rate each dimension from 1 (weak) to 5 (strong). Use a
                    reviewer code. Reusing it updates your assessment.
                  </p>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const data = new FormData(e.currentTarget);
                      act(async () => {
                        await call(
                          "/runs/" + run.thread + "/reviews",
                          Object.fromEntries(data),
                        );
                        await refresh();
                      });
                    }}
                  >
                    <input
                      name="reviewer"
                      required
                      minLength={2}
                      placeholder="Reviewer code"
                    />
                    {["novelty", "evidence", "testability"].map((field) => (
                      <label
                        className="block my-2 capitalize text-slate-700"
                        key={field}
                      >
                        {field}{" "}
                        <select required name={field} defaultValue="">
                          <option value="" disabled>
                            Rate
                          </option>
                          {[1, 2, 3, 4, 5].map((n) => (
                            <option key={n}>{n}</option>
                          ))}
                        </select>
                      </label>
                    ))}
                    <textarea
                      name="rationale"
                      placeholder="Evidence and rationale"
                      required
                      minLength={10}
                    />
                    <button disabled={busy}>Save assessment</button>
                  </form>
                </details>
                {run.pending ? (
                  <>
                    <button
                      disabled={busy}
                      onClick={() =>
                        act(async () =>
                          R(
                            await call(
                              "/runs/" + run.thread + "?approve=true",
                              {},
                            ),
                          ),
                        )
                      }
                    >
                      Approve report
                    </button>{" "}
                    <button
                      className="plain"
                      onClick={() =>
                        act(async () =>
                          R(
                            await call(
                              "/runs/" + run.thread + "?approve=false",
                              {},
                            ),
                          ),
                        )
                      }
                    >
                      Decline
                    </button>
                  </>
                ) : run.report ? (
                  <>
                    <button
                      onClick={() =>
                        act(async () =>
                          save(
                            await call("/runs/" + run.thread + "/report"),
                            "eureka.txt",
                          ),
                        )
                      }
                    >
                      Export report
                    </button>
                    <button
                      className="plain"
                      onClick={() =>
                        save(JSON.stringify(run.plan, null, 2), "plan.json")
                      }
                    >
                      Save plan
                    </button>
                    {run.plan.execution === "cora-v1" &&
                      w.execution_enabled && (
                        <details>
                          <summary>Run the isolated Cora experiment</summary>
                          <p>
                            Allow three paired CPU training runs on the fixed
                            dataset. Network access is disabled. The report
                            approval is separate.
                          </p>
                          <button
                            disabled={busy}
                            onClick={() =>
                              act(async () => {
                                await call(
                                  "/runs/" +
                                    run.thread +
                                    "/execute?approve_execution=true",
                                  {},
                                );
                                await refresh();
                                T(5);
                              })
                            }
                          >
                            Approve and run experiment
                          </button>
                        </details>
                      )}
                    <details>
                      <summary>Record paired measurements</summary>
                      <textarea
                        placeholder="Enter baseline and variant JSON objects indexed by seed"
                        value={trial}
                        onChange={(e) => J(e.target.value)}
                      />
                      <button
                        onClick={() =>
                          act(async () => {
                            await call(
                              "/runs/" + run.thread + "/results",
                              JSON.parse(trial),
                            );
                            await refresh();
                            T(5);
                          })
                        }
                      >
                        Record results
                      </button>
                    </details>
                  </>
                ) : (
                  <p>Declined</p>
                )}
              </article>
              <aside className="panel">
                <small>Agent execution</small>
                {(run.searches || []).map((x: any, i: number) => (
                  <p key={i}>
                    {x.mode} · {x.query} · {x.hits} results
                  </p>
                ))}
                {(run.findings || []).map((x: any, i: number) => (
                  <blockquote key={i}>
                    {x.excerpt} <a href={x.url}>Source ↗</a> ·{" "}
                    {x.entailment?.label || "Unverified"}
                  </blockquote>
                ))}
                {run.history.map((x: string) => (
                  <p key={x}>✓　{x}</p>
                ))}
                {run.pending && <b>Awaiting human approval</b>}
                <p>Background citations · title checks only</p>
                {run.papers.map((p: any) =>
                  card(
                    w.papers.find((x) => x.id === p.id) || {
                      ...p,
                      authors: [],
                      citations: 0,
                    },
                  ),
                )}
              </aside>
            </div>
          ))}
        {tab === 4 && (
          <article>
            <h2>Verify a citation</h2>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                setVerification(null);
                act(async () => {
                  setVerification(
                    await call(
                      "/verify?hypothesis=" +
                        encodeURIComponent(String(data.get("claim"))),
                      {
                        paper: data.get("paper"),
                        excerpt: data.get("excerpt"),
                        method: "",
                        baseline: "",
                        metric: "",
                        dataset: "",
                        protocol: "",
                        direction: "unknown",
                      },
                    ),
                  );
                });
              }}
            >
              <select name="paper" aria-label="Source paper" className="w-full">
                {w.papers.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
              <textarea
                required
                name="excerpt"
                minLength={5}
                placeholder="Exact excerpt from the indexed source"
              />
              <textarea
                required
                name="claim"
                maxLength={1000}
                placeholder="Claim to check against the excerpt"
              />
              <button disabled={busy}>Verify citation</button>
            </form>
            {verification && (
              <>
                <p>
                  {verification.status} ·{" "}
                  {verification.entailment?.label || "Entailment unknown"}
                </p>
                {verification.url && <a href={verification.url}>Source ↗</a>}
                <p>Model predictions require human review.</p>
              </>
            )}
            <h2>{w.conflicts.length} comparison pairs</h2>
            <p>
              {w.abstracts} indexed abstracts. Screening requires explicit
              method, baseline, metric, dataset and protocol. Missing evidence
              cannot establish agreement.
            </p>
            {w.conflicts.map((x, i) => (
              <div key={i}>
                <h3>{x.status}</h3>
                {[x.a, x.b].map((c) => (
                  <p key={c.paper + c.excerpt}>
                    {c.excerpt}{" "}
                    <a href={w.papers.find((p) => p.id === c.paper)?.url}>
                      {c.paper} ↗
                    </a>
                  </p>
                ))}
              </div>
            ))}
          </article>
        )}
        {tab === 5 && (
          <article className="overflow-auto">
            <h2>Temporal link prediction</h2>
            <p>
              Frozen pilot · trained through 2020 · validation 2021 · test
              2022–24
            </p>
            <table>
              <thead>
                <tr>
                  {[
                    "Model",
                    "Seed",
                    "Test positives",
                    "MRR",
                    "Hits@10",
                    "AUROC",
                    "AP",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {w.experiments.map((x, i) => (
                  <tr key={i}>
                    <td>{x.model}</td>
                    <td>{x.seed}</td>
                    <td>{x.test.n}</td>
                    {["MRR", "Hits10", "AUROC", "AP"].map((m) => (
                      <td key={m}>{x.test[m].toFixed(3)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <h2>Cora node classification</h2>
            <p>
              Isolated integration run · three seeds ·{" "}
              {(100 * w.pilot_cora.delta).toFixed(2)} percentage points mean
              change · MLflow {w.pilot_cora.mlflow_status}
            </p>
            <table>
              <thead>
                <tr>
                  <th>Seed</th>
                  <th>GCN accuracy</th>
                  <th>GAT accuracy</th>
                </tr>
              </thead>
              <tbody>
                {w.pilot_cora.protocol.seeds.map((n: number) => (
                  <tr key={n}>
                    <td>{n}</td>
                    <td>{w.pilot_cora.measurements.baseline[n].toFixed(3)}</td>
                    <td>{w.pilot_cora.measurements.variant[n].toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h2>Research reviews</h2>
            {Object.keys(reviews).length === 0 && (
              <p>No human ratings submitted.</p>
            )}
            {Object.entries(reviews).map(([id, ratings]) => (
              <details key={id}>
                <summary>{(Object.values(ratings)[0] as any).question}</summary>
                {Object.values(ratings).map((r: any) => (
                  <p key={r.reviewer}>
                    {r.reviewer} · Novelty {r.novelty}/5 · Evidence {r.evidence}
                    /5 · Testability {r.testability}/5
                    <br />
                    {r.rationale}
                  </p>
                ))}
              </details>
            ))}
            <h2>Submitted measurements</h2>
            {w.trials.map((x, i) => (
              <pre key={i}>{JSON.stringify(x, null, 2)}</pre>
            ))}
          </article>
        )}
        {tab === 6 && schema && (
          <article>
            <h2>Class hierarchy</h2>
            <p>
              Extend the workspace schema. Check the proposed Turtle before
              approval.
            </p>
            <input
              placeholder="ClassName"
              value={name}
              onChange={(e) => {
                N(e.target.value);
                V("");
              }}
            />
            <select
              value={parent}
              onChange={(e) => {
                P(e.target.value);
                V("");
              }}
            >
              {schema.classes.map((c: string) => (
                <option key={c}>{c}</option>
              ))}
            </select>
            <button
              onClick={() =>
                act(async () => {
                  const r = await call("/ontology?approve=" + !!preview, {
                    name,
                    parent,
                  });
                  if (preview) {
                    V("");
                    N("");
                    await refresh();
                  } else V(r.ttl);
                })
              }
            >
              {preview ? "Approve extension" : "Preview"}
            </button>
            <pre>{preview || schema.ttl}</pre>
          </article>
        )}
      </main>
    </>
  );
}

type RecordTitle = {
  id: number;
  title: string;
  year: number;
  incoming: number;
  outgoing: number;
};
function Archive({
  info,
  call,
}: {
  info: NonNullable<Workspace["archive"]>;
  call: (path: string) => Promise<any>;
}) {
  const [term, setTerm] = useState(""),
    [query, search] = useState(""),
    [offset, page] = useState(0);
  const [selected, select] = useState<{
    paper: RecordTitle;
    direction: string;
  }>();
  const [data, show] = useState<{ items: RecordTitle[]; more: boolean }>();
  const [error, fail] = useState(false);
  useEffect(() => {
    let live = true;
    show(undefined);
    fail(false);
    const params = new URLSearchParams({ q: query, offset: String(offset) });
    if (selected) {
      params.set("paper", String(selected.paper.id));
      params.set("direction", selected.direction);
    }
    call("/archive?" + params)
      .then((result) => {
        if (live) show(result);
      })
      .catch(() => {
        if (live) fail(true);
      });
    return () => {
      live = false;
    };
  }, [query, offset, selected]);
  function follow(paper?: RecordTitle, direction = "references") {
    select(paper ? { paper, direction } : undefined);
    page(0);
    search("");
    setTerm("");
  }
  return (
    <>
      <section className="hero">
        <h1>
          Citation <em>archive.</em>
        </h1>
        <p>
          {fmt(info.papers)} titles · {fmt(info.citations)} citations within
          this sample · <a href={info.source}>Stanford OGB / MAG</a> · ODC-BY
        </p>
        <form
          className="search"
          onSubmit={(e) => {
            e.preventDefault();
            search(term);
            page(0);
          }}
        >
          <input
            aria-label="Search archive"
            maxLength={160}
            placeholder={
              selected ? "Filter these titles" : "Search titles with BM25"
            }
            value={term}
            onChange={(e) => setTerm(e.target.value)}
          />
          <button>Search</button>
        </form>
        {selected && (
          <div>
            <p>
              {selected.direction === "references"
                ? "References of"
                : "Papers citing"}{" "}
              <b>{selected.paper.title}</b>
            </p>
            <button onClick={() => follow()}>All titles</button>
          </div>
        )}
      </section>
      {error ? (
        <p role="alert">Archive unavailable. Try again later.</p>
      ) : !data ? (
        <p role="status">Searching…</p>
      ) : (
        <>
          <div className="toolbar mb-4">
            <button disabled={!offset} onClick={() => page(offset - 20)}>
              Previous
            </button>
            Page {offset / 20 + 1}
            <button disabled={!data.more} onClick={() => page(offset + 20)}>
              Next
            </button>
          </div>
          {!data.items.length && <p>No matching titles.</p>}
          <div className="grid md:grid-cols-2 gap-4">
            {data.items.map((p) => (
              <article key={p.id}>
                <small>
                  {p.year} · MAG {p.id}
                </small>
                <h2>{p.title}</h2>
                <button
                  className="chip"
                  disabled={!p.outgoing}
                  onClick={() => follow(p)}
                >
                  {p.outgoing} references
                </button>
                <button
                  className="chip"
                  disabled={!p.incoming}
                  onClick={() => follow(p, "citations")}
                >
                  {p.incoming} citing papers
                </button>
              </article>
            ))}
          </div>
        </>
      )}
    </>
  );
}
