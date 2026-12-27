import { useMemo, useState } from "react";
import { ReorderBuffer, UnreadTracker } from "./core/pulse";

const CHANNELS = ["general", "engineering", "random"];

type Msg = { seq: number; sender: string; text: string };

const SEED: Record<string, Msg[]> = {
  general: [
    { seq: 1, sender: "ana", text: "morning all 👋" },
    { seq: 2, sender: "ben", text: "standup in 5" },
    { seq: 3, sender: "cy", text: "on my way" },
  ],
  engineering: [
    { seq: 1, sender: "ben", text: "deploy is green" },
    { seq: 2, sender: "ana", text: "nice, merging the reorder fix" },
  ],
  random: [{ seq: 1, sender: "cy", text: "anyone tried the new coffee place?" }],
};

export function App() {
  const [messages, setMessages] = useState<Record<string, Msg[]>>(SEED);
  const [active, setActive] = useState("general");
  const [reads, setReads] = useState<Record<string, number>>({ general: 3, engineering: 0, random: 0 });
  const [draft, setDraft] = useState("");
  // Out-of-order demo state.
  const [demo, setDemo] = useState<{ buf: ReorderBuffer; log: string[] } | null>(null);

  const tracker = useMemo(() => {
    const ut = new UnreadTracker();
    for (const [ch, seq] of Object.entries(reads)) ut.markRead("me", ch, seq);
    return ut;
  }, [reads]);

  const heads = useMemo(
    () => Object.fromEntries(CHANNELS.map((c) => [c, messages[c].length])),
    [messages],
  );

  function openChannel(ch: string) {
    setActive(ch);
    setReads((r) => ({ ...r, [ch]: messages[ch].length }));
  }

  function send() {
    if (!draft.trim()) return;
    setMessages((m) => {
      const list = m[active];
      const next = [...list, { seq: list.length + 1, sender: "me", text: draft.trim() }];
      return { ...m, [active]: next };
    });
    setReads((r) => ({ ...r, [active]: messages[active].length + 1 }));
    setDraft("");
  }

  function runReorderDemo() {
    // Simulate messages arriving out of order: 3, 1, 4, 2, 2(dup), 5
    const arrivals = [3, 1, 4, 2, 2, 5];
    const buf = new ReorderBuffer(1);
    const log: string[] = [];
    for (const seq of arrivals) {
      const delivered = buf.receive(seq);
      log.push(
        delivered.length
          ? `recv #${seq} → deliver ${delivered.map((d) => `#${d}`).join(", ")}`
          : `recv #${seq} → hold${buf.gap ? " (gap)" : " (dup)"}`,
      );
    }
    setDemo({ buf, log });
  }

  return (
    <div className="app">
      <div className="sidebar">
        <div className="brand"><span className="dot" /> Pulse</div>
        <div className="ch-list">
          {CHANNELS.map((ch) => {
            const unread = tracker.unread("me", ch, heads[ch]);
            return (
              <button
                key={ch}
                className={ch === active ? "ch active" : "ch"}
                onClick={() => openChannel(ch)}
              >
                <span># {ch}</span>
                {unread > 0 && <span className="badge">{unread}</span>}
              </button>
            );
          })}
        </div>
        <div className="total">
          Total unread: <b>{tracker.totalUnread("me", heads)}</b>
        </div>
      </div>

      <div className="main">
        <div className="head"># {active}</div>
        <div className="stream">
          {messages[active].map((m) => (
            <div className="msg" key={m.seq}>
              <span className="avatar" data-u={m.sender}>{m.sender[0].toUpperCase()}</span>
              <div>
                <div className="who">{m.sender} <span className="seq">#{m.seq}</span></div>
                <div className="text">{m.text}</div>
              </div>
            </div>
          ))}
        </div>
        <div className="composer">
          <input
            value={draft}
            placeholder={`Message #${active}`}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
          />
          <button onClick={send}>Send</button>
        </div>

        <div className="demo">
          <div className="demo-head">
            Ordering under out-of-order delivery
            <button onClick={runReorderDemo}>▶ simulate</button>
          </div>
          <p className="demo-note">
            Messages can arrive out of order over different WebSocket paths. The reorder
            buffer holds gaps and drops duplicates, delivering a clean in-order stream.
          </p>
          {demo && (
            <ul className="demo-log">
              {demo.log.map((line, i) => (
                <li key={i}>{line}</li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
