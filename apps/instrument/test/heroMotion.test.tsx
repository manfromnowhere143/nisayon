import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
// The retired motion hook and shared assets remain available to historical surfaces.
// Home must never import them or preload their media.
it("removes background hero video from Home and its HTML preload path",()=>{
 const opening=readFileSync("src/research/Opening.tsx","utf8");
 const html=readFileSync("index.html","utf8");
 expect(opening).not.toMatch(/useHeroMotion|HERO_MEDIA|opening-motion/);
 expect(html).not.toMatch(/hall-(?:1600|960)|Qqp4Ub85/);
 expect(opening).toContain("FloatingFilm");
});


it("uses the native vector mark and live type for the end-title layout", () => {
  const opening = readFileSync("src/research/Opening.tsx", "utf8");
  expect(opening).toContain('BrandMark className="home-end-mark"');
  expect(opening).toContain("<span>Nisayon</span>");
  expect(opening).not.toContain("FilmEndTitle");
  expect(opening).toContain("Intelligence for the physical world.");
  expect(opening).not.toContain("What survives a change?");
});
