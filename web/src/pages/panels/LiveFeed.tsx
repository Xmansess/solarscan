import { useEffect, useRef, useState } from "react";
import { PanelProps } from "../PlantDetail";

interface FeedEvent {
  event: string;
  data: Record<string, unknown>;
  t: number;
}

const EVENT_COLORS: Record<string, string> = {
  scan: "text-emerald-600",
  anomaly: "text-red-600",
  signoff: "text-brand",
  progress: "text-slate-400",
};

export default function LiveFeed({ plantId }: PanelProps) {
  const [events, setEvents] = useState<FeedEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/api/plants/${plantId}/live`);
    wsRef.current = ws;
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (m) => {
      try {
        const d = JSON.parse(m.data);
        setEvents((prev) => [{ event: d.event, data: d.data, t: Date.now() }, ...prev].slice(0, 50));
      } catch {
        /* ignore */
      }
    };
    return () => ws.close();
  }, [plantId]);

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 text-sm">
        <span
          className={`inline-block w-2.5 h-2.5 rounded-full ${
            connected ? "bg-emerald-500" : "bg-slate-300"
          }`}
        />
        {connected ? "Connected — live" : "Disconnected"}
        <span className="text-slate-400">· latest {events.length} of 50</span>
      </div>
      <div className="bg-white rounded-lg shadow-sm divide-y divide-slate-100 max-h-[28rem] overflow-y-auto">
        {events.length === 0 ? (
          <p className="px-3 py-4 text-slate-400 text-sm">
            Waiting for events… scan a panel or sign off to see the feed update.
          </p>
        ) : (
          events.map((e, i) => (
            <div key={i} className="px-3 py-2 text-sm flex gap-3">
              <span className={`font-medium w-20 shrink-0 ${EVENT_COLORS[e.event] ?? ""}`}>
                {e.event}
              </span>
              <span className="font-mono text-xs text-slate-500 truncate">
                {JSON.stringify(e.data)}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
