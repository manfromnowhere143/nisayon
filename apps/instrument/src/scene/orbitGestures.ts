/** One finger orbits; two fingers pinch and (when supplied) pan. A drag,
 * pinch or cancelled gesture cannot activate a part. */
export function bindOrbitGestures(element: HTMLElement, callbacks: {
  orbit: (dx: number, dy: number) => void;
  zoom: (factor: number) => void;
  tap: (event: PointerEvent) => void;
  hover?: (event: PointerEvent) => void;
  pan?: (dx: number, dy: number) => void;
  zoomAt?: (factor: number, x: number, y: number) => void;
  wheelZoom?: boolean;
}, activation: "click" | "pointerup" = "click") {
  type Point = { x: number; y: number; startX: number; startY: number; moved: boolean; pan: boolean };
  const points = new Map<number, Point>();
  let eligible: PointerEvent | null = null;
  const interactive = (target: EventTarget | null) =>
    target instanceof Element && !!target.closest("button, a, input, select, textarea, [contenteditable=true]");
  const pair = () => {
    const [a, b] = points.values();
    return a && b ? {
      x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, distance: Math.hypot(a.x - b.x, a.y - b.y),
    } : null;
  };
  const zoom = (factor: number, x: number, y: number) => {
    if (factor === 1) return;
    if (callbacks.zoomAt) {
      const rect = element.getBoundingClientRect();
      callbacks.zoomAt(factor, x - rect.left - rect.width / 2, y - rect.top - rect.height / 2);
    } else callbacks.zoom(factor);
  };
  const down = (event: PointerEvent) => {
    const pan = !!callbacks.pan && (event.button === 1 || (event.button === 0 && event.shiftKey));
    if ((!pan && event.button !== 0) || interactive(event.target)) return;
    if (pan) event.preventDefault();
    eligible = null;
    points.set(event.pointerId, { x: event.clientX, y: event.clientY, startX: event.clientX, startY: event.clientY, moved: pan, pan });
    element.setPointerCapture(event.pointerId);
    if (points.size > 1) points.forEach(p => { p.moved = true; });
  };
  const move = (event: PointerEvent) => {
    const p = points.get(event.pointerId);
    if (!p) { callbacks.hover?.(event); return; }
    const before = pair();
    const dx = event.clientX - p.x, dy = event.clientY - p.y;
    p.x = event.clientX; p.y = event.clientY;
    const after = pair();
    if (before && after) {
      if (before.distance >= 4 && after.distance >= 4)
        zoom(before.distance / after.distance, before.x, before.y);
      callbacks.pan?.(after.x - before.x, after.y - before.y);
    } else {
      if (Math.hypot(p.x - p.startX, p.y - p.startY) > 6) p.moved = true;
      if (p.moved) {
        if (p.pan) callbacks.pan?.(dx, dy);
        else callbacks.orbit(dx, dy);
        element.style.cursor = "grabbing";
      }
    }
  };
  const up = (event: PointerEvent) => {
    const p = points.get(event.pointerId);
    if (!p) return;
    eligible = points.size === 1 && !p.moved && Math.hypot(event.clientX - p.startX, event.clientY - p.startY) <= 6 ? event : null;
    points.delete(event.pointerId);
    if (element.hasPointerCapture?.(event.pointerId)) element.releasePointerCapture(event.pointerId);
    element.style.cursor = "grab";
    if (activation === "pointerup" && eligible) { callbacks.tap(eligible); eligible = null; }
  };
  const click = () => { const tap = eligible; eligible = null; if (tap) callbacks.tap(tap); };
  const cancel = () => {
    const captured = [...points.keys()];
    points.clear();
    eligible = null;
    for (const id of captured) if (element.hasPointerCapture?.(id)) element.releasePointerCapture(id);
    element.style.cursor = "grab";
  };
  const lost = (event: PointerEvent) => { if (points.has(event.pointerId)) cancel(); };
  const wheel = (event: WheelEvent) => {
    if (interactive(event.target) || (!callbacks.wheelZoom && !event.ctrlKey && !event.metaKey)) return;
    if (!event.deltaY) return;
    event.preventDefault();
    const scale = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? element.clientHeight : 1;
    zoom(Math.exp(Math.max(-240, Math.min(240, event.deltaY * scale)) * .002), event.clientX, event.clientY);
  };
  element.addEventListener("pointerdown", down);
  element.addEventListener("pointermove", move);
  element.addEventListener("pointerup", up);
  element.addEventListener("pointercancel", cancel);
  element.addEventListener("lostpointercapture", lost);
  element.addEventListener("click", click);
  element.addEventListener("wheel", wheel, { passive: false });
  return () => {
    cancel();
    element.removeEventListener("pointerdown", down); element.removeEventListener("pointermove", move);
    element.removeEventListener("pointerup", up); element.removeEventListener("pointercancel", cancel);
    element.removeEventListener("lostpointercapture", lost); element.removeEventListener("click", click);
    element.removeEventListener("wheel", wheel);
  };
}
