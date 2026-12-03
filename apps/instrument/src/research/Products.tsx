import { useLayoutEffect, useRef } from "react";
import type { ResearchRoute } from "./navigation";
import { PRODUCTS, EXPERIENCES } from "./productCatalog";
import { BrandMark } from "../ui/BrandMark";
import { ProductArtwork } from "./ProductArtwork";
import "../styles/products.css";

function DetailIcon({ close = false }: { close?: boolean }) {
  return <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <path d={close ? "m5 5 10 10M15 5 5 15" : "M10 4v12M4 10h12"} stroke="currentColor" strokeWidth="1.35" strokeLinecap="round" />
  </svg>;
}

export function Products({ navigate }: { navigate: (surface: ResearchRoute["surface"], caseId?: ResearchRoute["caseId"]) => void }) {
  const heading = useRef<HTMLHeadingElement>(null);
  const detail = useRef<HTMLDialogElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  useLayoutEffect(() => { heading.current?.focus({ preventScroll: true }); }, []);
  const openDetail = () => detail.current?.showModal();
  const closeDetail = () => detail.current?.close();

  return (
    <main className="products-page" aria-labelledby="products-title">
      <a className="product-home-mark" href="/" aria-label="Nisayon home" onClick={event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
        event.preventDefault();
        navigate("home");
      }}><BrandMark size={23} /></a>
      <div className="products-showroom">
        <header className="products-heading">
          <span className="products-eyebrow">Nisayon</span>
          <h1 id="products-title" ref={heading} tabIndex={-1}>Products</h1>
          <p>Intelligence for the physical world. Tools to test it.</p>
        </header>
        <div className="product-index">
          {PRODUCTS.map(product => (
            <article className="product-entry" key={product.id} data-product={product.id} data-availability={product.action ? "preview" : "future"}
              onPointerMove={product.action ? event => {
                if (event.pointerType !== "mouse") return;
                const rect = event.currentTarget.getBoundingClientRect();
                event.currentTarget.style.setProperty("--card-x", `${event.clientX - rect.left}px`);
                event.currentTarget.style.setProperty("--card-y", `${event.clientY - rect.top}px`);
              } : undefined}>
              <ProductArtwork id={product.id} />
              <div className="product-copy">
                <span className="product-status">{product.status}</span>
                <h2>{product.name}</h2>
                <p>{product.description}</p>
              </div>
              {product.action ? <button ref={opener} className="product-open" type="button" aria-label="Explore Nisayon Engine" aria-haspopup="dialog" onClick={openDetail}>
                <span className="product-open-label">Explore Engine</span>
                <span className="product-open-icon"><DetailIcon /></span>
              </button> : null}
            </article>
          ))}
        </div>
        <footer className="product-experiences" aria-label="Nisayon experiences">
          <span>Explore the work</span>
          {EXPERIENCES.map(item => <a key={item.surface} href={`#view=${item.surface}`} aria-label={`${item.name} ${item.description}`} onClick={event => {
            if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
            event.preventDefault(); navigate(item.surface);
          }}>{item.name}</a>)}
        </footer>
      </div>

      <dialog ref={detail} className="product-detail" aria-labelledby="engine-title"
        onClose={() => opener.current?.focus({ preventScroll: true })}
        onClick={event => { if (event.target === event.currentTarget) closeDetail(); }}>
        <div className="product-detail-inner">
          <button type="button" className="product-close" autoFocus aria-label="Close Engine details" onClick={closeDetail}><DetailIcon close /></button>
          <ProductArtwork id="engine" />
          <div className="product-detail-copy">
            <span className="product-status">Developer preview · local execution</span>
            <h2 id="engine-title">Nisayon Engine</h2>
            <p className="product-detail-lead">Test a robot software change. Share the evidence.</p>
            <p>In a cube-lift simulation, the same frozen policy went from 0/10 to 9/10 completions after correcting how three inputs were interpreted. No retraining. This is a simulation result, not hardware validation or deployment approval.</p>
            <div className="product-detail-actions">
              <a className="product-action-primary" href="/sdk/">Get the SDK</a>
              <a href="#view=research&case=transfer" onClick={event => {
                if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
                event.preventDefault(); closeDetail(); navigate("research", "transfer");
              }}>Inspect the experiment</a>
            </div>
          </div>
        </div>
      </dialog>
    </main>
  );
}
