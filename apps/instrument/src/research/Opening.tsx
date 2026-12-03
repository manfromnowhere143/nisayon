import { useLayoutEffect, useRef } from "react";
import { BrandMark } from "../ui/BrandMark";
import { InstrumentSymbol } from "../ui/InstrumentSymbol";
import { FloatingFilm } from "./FloatingFilm";
import { HOME_LINKS } from "./productCatalog";
import type { ResearchRoute } from "./navigation";
export function Opening({
  navigate,
}: {
  navigate: (surface: ResearchRoute["surface"]) => void;
  inspectExample?: () => void;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  useLayoutEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);
  return (
    <main className="home-page" aria-labelledby="opening-title">
      <a
        className="home-skip"
        href="#opening-title"
        onClick={(e) => {
          e.preventDefault();
          heading.current?.focus();
        }}
      >
        Skip to content
      </a>
      <div className="home-intro">
        <header className="home-brand">
          <h1 id="opening-title" ref={heading} tabIndex={-1}>
            <BrandMark className="home-end-mark" size={96} />
            <span>Nisayon</span>
          </h1>
          <p className="home-company">Intelligence for the physical world.</p>
        </header>
        <nav className="home-links" aria-label="Explore Nisayon">
          {HOME_LINKS.map((link) => (
            <a
              key={link.surface}
              href={`#view=${link.surface}`}
              aria-label={link.description}
              onClick={(e) => {
                e.preventDefault();
                navigate(link.surface);
              }}
              data-priority={link.surface === "products"}
            >
              <InstrumentSymbol name={link.symbol} />
              <span>{link.name}</span>
            </a>
          ))}
        </nav>
      </div>
      <FloatingFilm />
    </main>
  );
}
