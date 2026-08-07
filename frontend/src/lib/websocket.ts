// WebSocket client — connects to /ws/{trace_id} for real-time agent events
import type { BusEvent } from "@/types";

type EventCallback = (event: BusEvent) => void;

export function connectDecisionStream(
  traceId: string,
  onEvent: EventCallback,
  onClose?: () => void,
): WebSocket {
  const WS_URL = process.env.NEXT_PUBLIC_WS_URL;
  const ws = new WebSocket(`${WS_URL}/api/v1/ws/${traceId}`);

  ws.onmessage = (msg) => {
    try {
      const event: BusEvent = JSON.parse(msg.data);
      onEvent(event);
    } catch {
      console.error("Failed to parse WS message", msg.data);
    }
  };

  ws.onclose = () => onClose?.();
  ws.onerror = (e) => console.error("WebSocket error", e);

  return ws;
}
