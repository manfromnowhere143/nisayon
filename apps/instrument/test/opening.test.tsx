import { act, StrictMode } from "react";
import { createRoot, type Root } from "react-dom/client";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { FloatingFilm } from "../src/research/FloatingFilm";
import { Opening } from "../src/research/Opening";
import { Experience } from "../src/research/Experience";
import evidence from "../src/research/opening-evidence.json";
import { inspectBundle } from "../src/qualification/bundle";
import { preview } from "../src/qualification/RecordExplorer";
import { object } from "../src/qualification/json";
import { PUBLIC_DIR } from "./fixture";

let host: HTMLDivElement, root: Root;
const navigate = vi.fn(), inspectExample = vi.fn(), catalogLoader = vi.fn();
beforeEach(() => {
  history.replaceState(null, "", "/");
  localStorage.clear();
  host = document.createElement("div"); document.body.append(host); root = createRoot(host);
  vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
  vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue();
  vi.spyOn(HTMLMediaElement.prototype, "canPlayType").mockReturnValue("probably");
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ hls: "https://stream.mux.com/test.m3u8?token=test", mp4: "https://stream.mux.com/test/highest.mp4?token=test" }))));
  vi.stubGlobal("crypto", { subtle: { digest: async (_algorithm: string, bytes: Uint8Array) => new Uint8Array(createHash("sha256").update(new Uint8Array(bytes)).digest()).buffer } });
});
afterEach(async () => {
  await act(async () => root.unmount()); host.remove();
  vi.unstubAllGlobals(); vi.restoreAllMocks(); vi.clearAllMocks();
});
async function mount() {
  await act(async () => root.render(<StrictMode><Opening navigate={navigate} inspectExample={inspectExample} /></StrictMode>));
}

it("opens a permanent home without requesting a catalog, film or hidden lab", async () => {
  await act(async () => root.render(<StrictMode><Experience catalogLoader={catalogLoader} /></StrictMode>));
  expect(host.querySelector(".home-page h1")?.textContent).toBe("Nisayon");
  expect(catalogLoader).not.toHaveBeenCalled();
  expect(host.querySelector(".app,video[src],source")).toBeNull();
  expect(host.querySelector(".research-workspace")?.hasAttribute("inert")).toBe(true);
  expect(host.querySelector(".floating-poster")?.getAttribute("fetchpriority")).toBe("high");
  expect(host.querySelector(".instrument-navigation")).not.toBeNull();
  expect(fetch).not.toHaveBeenCalled();
});

it("keeps navigation and deliberate playback accessible when the cover fails", async () => {
  await mount();
  await act(async () => host.querySelector("img")!.dispatchEvent(new Event("error")));
  const links = [...host.querySelectorAll<HTMLAnchorElement>(".home-links a")];
  expect(links.map(a=>a.textContent)).toEqual(["Products","Laboratory","Ricci"]);
  await act(async () => links[1]!.click());
  expect(navigate).toHaveBeenCalledWith("lab");
  expect(host.querySelectorAll('[aria-label="Play film"]')).toHaveLength(1);
  expect(host.querySelector(".floating-picture button")).toBeNull();
});

it("uses a single inline media element without adding a modal or a history entry", async () => {
  await mount();
  const push=vi.spyOn(history,"pushState");
  await act(async () => host.querySelector<HTMLButtonElement>('[aria-label="Play film"]')!.click());
  expect(host.querySelectorAll("video")).toHaveLength(1);
  const video=host.querySelector("video")!;
  expect(video.autoplay).toBe(false); expect(video.loop).toBe(false); expect(video.playsInline).toBe(true);
  expect(video.preload).toBe("none"); expect(host.querySelector("dialog")).toBeNull();
  expect(push).not.toHaveBeenCalled();
});

it("returns to the poster at natural end and replays from zero with the lower control", async () => {
  const source = vi.fn(async () => ({ mp4: "/film.mp4" }));
  await act(async () => root.render(<FloatingFilm source={source} />));
  const video = host.querySelector("video")!;
  const picture = host.querySelector(".floating-picture")!;
  const play = () => host.querySelector<HTMLButtonElement>('.film-transport [aria-label="Play film"]')!;
  const requestFrame = vi.fn((_callback: VideoFrameRequestCallback) => 1);
  Object.defineProperty(video, "requestVideoFrameCallback", { value: requestFrame });
  const present = () => requestFrame.mock.calls.at(-1)![0](0, {} as VideoFrameCallbackMetadata);
  expect(picture.getAttribute("data-frame-ready")).toBe("false");
  expect(picture.querySelector("button")).toBeNull();
  await act(async () => play().click());
  await act(async () => present());
  expect(picture.getAttribute("data-frame-ready")).toBe("true");
  await act(async () => {
    Object.defineProperty(video, "duration", { value: 84.5 });
    video.dispatchEvent(new Event("durationchange"));
    video.currentTime = 84.5;
    video.dispatchEvent(new Event("ended"));
    video.dispatchEvent(new Event("timeupdate"));
  });
  expect(picture.getAttribute("data-frame-ready")).toBe("false");
  expect(host.querySelector<HTMLInputElement>('[aria-label="Film position"]')!.value).toBe("0");
  expect(picture.querySelector('[role="status"]')?.textContent).toBe("");
  await act(async () => play().click());
  expect(video.currentTime).toBe(0);
  expect(source).toHaveBeenCalledTimes(1);
  expect(picture.getAttribute("data-frame-ready")).toBe("false");
  await act(async () => present());
  expect(picture.getAttribute("data-frame-ready")).toBe("true");
});

it("binds the opening example to the exact retained public package", async () => {
  const bytes = readFileSync(join(PUBLIC_DIR, "examples/qualification/rejected.nisayon.zip"));
  expect(createHash("sha256").update(bytes).digest("hex")).toBe(evidence.package_sha256);
  const bundle = await inspectBundle(new Uint8Array(bytes).buffer, "rejected.nisayon.zip");
  expect(bundle.assessment.software_decision).toBe(evidence.software_decision);
  expect(bundle.assessment.execution_validity).toBe(evidence.execution_validity);
  expect(bundle.comparisons).toHaveLength(evidence.comparisons.length);
  for (let i = 0; i < bundle.comparisons.length; i++) {
    const difference = object(bundle.comparisons[i]!.candidate_difference);
    const displayed = evidence.comparisons[i]!.candidate_difference;
    expect(difference.path).toBe(displayed.path);
    expect(Number(preview(difference.reference!))).toBe(displayed.reference);
    expect(Number(preview(difference.candidate!))).toBe(displayed.candidate);
  }
});
