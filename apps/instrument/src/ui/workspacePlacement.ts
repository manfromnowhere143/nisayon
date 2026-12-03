interface Viewport { left: number; top: number; width: number; height: number }
interface Insets { left: number; right: number; top: number; bottom: number }

const RAIL_TARGET = 44;
const RAIL_GAP = 5;
const CORNER_GAP = 8;

/** Open the floating icon group just left of its trigger, outside the logo area. */
export function workspaceRailLayout(
  anchor: Pick<DOMRect, "top" | "left" | "right" | "bottom">,
  viewport: Viewport,
  insets: Insets,
  slots: number,
  headerEnd = 0,
) {
  const { left, top, width, maxHeight } = workspacePlacement(anchor, viewport, insets, viewport.width, 0, "rail");
  const themeWidth = 48;
  const themeLeft = Math.min(left + Math.max(0, width - themeWidth), Math.max(left, anchor.right - themeWidth));
  const logoBoundary = Math.max(left + 52, headerEnd + CORNER_GAP);
  const rightBoundary = Math.min(themeLeft, anchor.left) - CORNER_GAP;
  const railRoom = Math.max(0, rightBoundary - logoBoundary);
  // Under extreme visual zoom the corner triggers can leave the visible area.
  // In that case favor one reachable column instead of shrinking the targets.
  const tight = Math.max(1, Math.floor(railRoom / RAIL_TARGET));
  const spaced = Math.max(1, Math.floor((railRoom + RAIL_GAP) / (RAIL_TARGET + RAIL_GAP)));
  const capacity = Math.min(slots, tight);
  const columns = Math.max(1, Math.ceil(slots / Math.ceil(slots / capacity)));
  const gap = columns > spaced ? 0 : RAIL_GAP;
  const railWidth = columns * RAIL_TARGET + (columns - 1) * gap;
  const railLeft = Math.max(left, Math.min(rightBoundary - railWidth, left + width - railWidth));
  return { left, top, width, maxHeight, railWidth, railOffset: railLeft - left, themeOffset: themeLeft - left, gap };
}

/** Fit the actual visible area, including a keyboard, zoom and display cutouts.
 * A low camera invoker opens upward. */
export function workspacePlacement(
  anchor: Pick<DOMRect, "top" | "right" | "bottom">,
  viewport: Viewport,
  insets: Insets,
  requestedWidth: number,
  contentHeight: number,
  placement: "rail" | "auto" | "above" | "above-center" = "auto",
) {
  const leftEdge = viewport.left + Math.max(12, insets.left);
  const rightEdge = viewport.left + viewport.width - Math.max(12, insets.right);
  const topEdge = viewport.top + Math.max(12, insets.top);
  const bottomEdge = viewport.top + viewport.height - Math.max(12, insets.bottom);
  const width = Math.max(0, Math.min(requestedWidth, rightEdge - leftEdge));
  const requestedLeft = placement === "above-center" ? viewport.left + (viewport.width - width) / 2 : anchor.right - width;
  const left = Math.max(leftEdge, Math.min(requestedLeft, rightEdge - width));
  if (placement === "rail") {
    const top = Math.max(topEdge, Math.min(anchor.top, bottomEdge - 48));
    return { left, top, width, maxHeight: Math.max(0, bottomEdge - top) };
  }
  const below = Math.max(0, bottomEdge - Math.max(anchor.bottom + 6, topEdge));
  const above = Math.max(0, Math.min(anchor.top - 6, bottomEdge) - topEdge);
  const upward = placement.startsWith("above") ? above >= 44 || above >= below : contentHeight > below && above > below;
  const maxHeight = upward ? above : below;
  const height = Math.min(contentHeight, maxHeight);
  const top = Math.max(topEdge, Math.min(upward ? anchor.top - 6 - height : anchor.bottom + 6, bottomEdge - height));
  return { left, top, width, maxHeight };
}
