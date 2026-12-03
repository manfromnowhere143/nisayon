import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { InstrumentStore } from "../src/state/store";
import { Products } from "../src/research/Products";
import { FloatingFilm, seekTime } from "../src/research/FloatingFilm";
import {
  hasLabSelection,
  hasLabRoute,
  readResearchRoute,
  researchHash,
} from "../src/research/navigation";
let root: Root, host: HTMLDivElement;
beforeEach(() => {
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
  vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue();
});
afterEach(async () => {
  await act(async () => root.unmount());
  host.remove();
  vi.restoreAllMocks();
});
it("separates available product actions from readable future products", async () => {
  await act(async () => root.render(<Products navigate={vi.fn()} />));
  expect(host.querySelectorAll("article")).toHaveLength(5);
  expect(host.querySelector('[data-product="skills"]')?.textContent).toContain("Planned");
  expect(host.textContent).not.toContain("↗");
  expect(
    host.querySelectorAll(
      '[data-availability="future"] a,[data-availability="future"] button,[data-availability="future"] [tabindex]',
    ),
  ).toHaveLength(0);
  expect(host.querySelectorAll(".product-experiences a")).toHaveLength(3);
  expect(host.textContent).toContain("Hardware concept");
  expect(host.textContent).toContain("General-purpose physical intelligence");
});
it("opens the Engine evidence view without leaving Products and uses the exact case link", async () => {
  const navigate = vi.fn();
  await act(async () => root.render(<Products navigate={navigate} />));
  const dialog = host.querySelector("dialog")!;
  dialog.showModal = vi.fn(() => dialog.setAttribute("open", ""));
  dialog.close = vi.fn(() => {
    dialog.removeAttribute("open");
    dialog.dispatchEvent(new Event("close"));
  });
  const open = host.querySelector<HTMLButtonElement>('[aria-label="Explore Nisayon Engine"]')!;
  await act(async () => open.click());
  expect(dialog.open).toBe(true);
  expect(dialog.textContent).toContain("not hardware validation");
  expect(dialog.querySelector('a[href="/sdk/"]')).not.toBeNull();
  await act(async () => dialog.querySelector<HTMLButtonElement>('[aria-label="Close Engine details"]')!.click());
  expect(dialog.open).toBe(false);
  expect(document.activeElement).toBe(open);
  await act(async () => open.click());
  await act(async () => dialog.querySelector<HTMLAnchorElement>('a[href="#view=research&case=transfer"]')!.click());
  expect(navigate).toHaveBeenCalledOnce();
  expect(navigate).toHaveBeenCalledWith("research", "transfer");
});
it("keeps product deep links and identifies actual evidence selectors", () => {
  const r = readResearchRoute("#view=products", false);
  expect(r.issue).toBeNull();
  expect(readResearchRoute(researchHash(r), false).surface).toBe("products");
  expect(hasLabSelection("?utm_source=linkedin")).toBe(false);
  expect(hasLabSelection("?evidence=fixtures/ui/d01/evidence.json")).toBe(true);
  expect(readResearchRoute("", false).surface).toBe("home");
  expect(readResearchRoute("", true).surface).toBe("lab");
});
it("does not fetch media on Home mount and retains poster through metadata", async () => {
  const source = vi.fn(async () => ({
    mp4: "https://stream.mux.com/fixture/highest.mp4",
  }));
  await act(async () => root.render(<FloatingFilm source={source} />));
  expect(source).not.toHaveBeenCalled();
  const v = host.querySelector("video")!;
  expect(v.autoplay).toBe(false);
  await act(async () =>
    host.querySelector<HTMLButtonElement>('[aria-label="Play film"]')!.click(),
  );
  expect(source).toHaveBeenCalledOnce();
  await act(async () => v.dispatchEvent(new Event("loadedmetadata")));
  expect(
    host.querySelector("[data-frame-ready]")?.getAttribute("data-frame-ready"),
  ).toBe("false");
});
it("reveals only after a decoded video frame and cancels frame work on unmount", async () => {
  let callback: VideoFrameRequestCallback | undefined;
  const cancel = vi.fn();
  Object.defineProperty(
    HTMLVideoElement.prototype,
    "requestVideoFrameCallback",
    {
      configurable: true,
      value: (f: VideoFrameRequestCallback) => {
        callback = f;
        return 7;
      },
    },
  );
  Object.defineProperty(
    HTMLVideoElement.prototype,
    "cancelVideoFrameCallback",
    { configurable: true, value: cancel },
  );
  try {
    await act(async () =>
      root.render(
        <FloatingFilm
          source={async () => ({
            mp4: "https://stream.mux.com/fixture/highest.mp4",
          })}
        />,
      ),
    );
    await act(async () =>
      host
        .querySelector<HTMLButtonElement>('[aria-label="Play film"]')!
        .click(),
    );
    expect(
      host
        .querySelector("[data-frame-ready]")
        ?.getAttribute("data-frame-ready"),
    ).toBe("false");
    await act(async () => callback!(0, {} as VideoFrameCallbackMetadata));
    expect(
      host
        .querySelector("[data-frame-ready]")
        ?.getAttribute("data-frame-ready"),
    ).toBe("true");
    const video = host.querySelector("video")!;
    await act(async () => video.dispatchEvent(new Event("ended")));
    await act(async () =>
      host.querySelector<HTMLButtonElement>('[aria-label="Play film"]')!.click(),
    );
    expect(cancel).not.toHaveBeenCalled();
    await act(async () => root.render(null));
    expect(cancel).toHaveBeenCalledWith(7);
  } finally {
    delete (HTMLVideoElement.prototype as Partial<HTMLVideoElement>)
      .requestVideoFrameCallback;
    delete (HTMLVideoElement.prototype as Partial<HTMLVideoElement>)
      .cancelVideoFrameCallback;
  }
});
it("keeps rejected play, load error and retry actionable", async () => {
  const source = vi
    .fn()
    .mockRejectedValueOnce(Error("network"))
    .mockResolvedValue({ mp4: "https://stream.mux.com/fixture/highest.mp4" });
  await act(async () => root.render(<FloatingFilm source={source} />));
  await act(async () =>
    host.querySelector<HTMLButtonElement>('[aria-label="Play film"]')!.click(),
  );
  expect(host.querySelector('[role="alert"]')).not.toBeNull();
  vi.mocked(HTMLMediaElement.prototype.play).mockRejectedValueOnce(
    Error("NotAllowedError"),
  );
  await act(async () =>
    host.querySelector<HTMLButtonElement>(".floating-error button")!.click(),
  );
  expect(source).toHaveBeenCalledTimes(2);
  expect(host.textContent).toContain("Press play to retry");
  expect(host.querySelector('[aria-label="Play film"]')).not.toBeNull();
});
it("does not play a delayed source after a cancelled request or navigation", async () => {
  let resolve!: (v: { mp4: string }) => void;
  const source = () =>
    new Promise<{ mp4: string }>((r) => {
      resolve = r;
    });
  await act(async () => root.render(<FloatingFilm source={source} />));
  await act(async () =>
    host.querySelector<HTMLButtonElement>('[aria-label="Play film"]')!.click(),
  );
  await act(async () =>
    host.querySelector<HTMLButtonElement>('[aria-label="Pause film"]')!.click(),
  );
  await act(async () =>
    resolve({ mp4: "https://stream.mux.com/fixture/highest.mp4" }),
  );
  expect(HTMLMediaElement.prototype.play).not.toHaveBeenCalled();
});
it("bounds seeks without accepting unknown or infinite duration", () => {
  expect(seekTime(-10, 84.5)).toBe(0);
  expect(seekTime(100, 84.5)).toBe(84.25);
  expect(seekTime(10, Infinity)).toBe(0);
});
it.each(["", "?utm_source=linkedin", "?text=125"])(
  "starts a plain Lab entry in Hall (%s)",
  (search) => {
    history.replaceState(null, "", "/" + search);
    const store = new InstrumentStore();
    expect(store.getState().sceneFocus).toBe("lab");
    store.dispose();
    history.replaceState(null, "", "/");
  },
);
it.each([
  "?evidence=dev-fixture/evidence.json",
  "?part=panda_link0",
  "?i=4",
  "?study=contact",
])("opens Hall without discarding an evidence selector (%s)", (search) => {
  history.replaceState(null, "", "/" + search);
  const store = new InstrumentStore();
  expect(store.getState().sceneFocus).toBe("lab");
  expect(hasLabSelection(search)).toBe(true);
  store.dispose();
  history.replaceState(null, "", "/");
});

it("retains a keyboard-style range change before the later media timeupdate", async () => {
  await act(async () =>
    root.render(
      <FloatingFilm
        source={async () => ({
          mp4: "https://stream.mux.com/fixture/highest.mp4",
        })}
      />,
    ),
  );
  const video = host.querySelector("video")!;
  Object.defineProperty(video, "duration", { value: 84.5, configurable: true });
  await act(async () => video.dispatchEvent(new Event("loadedmetadata")));
  const range = host.querySelector<HTMLInputElement>('input[type="range"]')!;
  await act(async () => {
    Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype,
      "value",
    )!.set!.call(range, "80");
    range.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(video.currentTime).toBe(80);
  expect(Number(range.value)).toBe(80);
  await act(async () =>
    range.dispatchEvent(new Event("change", { bubbles: true })),
  );
  expect(video.currentTime).toBe(80);
});
it("preserves legacy diagnostic destinations without treating tracking as a Lab link",()=>{
 for(const query of ["?diag=1","?text=125"]){expect(hasLabRoute(query)).toBe(true);expect(hasLabSelection(query)).toBe(false);}
 expect(hasLabRoute("?utm_source=linkedin")).toBe(false);
});
