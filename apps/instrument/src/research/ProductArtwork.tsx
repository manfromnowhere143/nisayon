import type { Product } from "./productCatalog";

export function ProductArtwork({ id }: { id: Product["id"] }) {
  const source = `/media/products/${id === "ricci" ? "editorial-v2" : "editorial-v1"}/${id}`;
  return <div className={`product-art product-art-${id}`} aria-hidden="true">
    <img
      src={`${source}-640.webp`}
      srcSet={`${source}-640.webp 640w, ${source}-1200.webp 1200w`}
      sizes={id === "engine" ? "(max-width:850px) 100vw, (max-width:1260px) 48vw, 760px" : "(max-width:850px) 50vw, (max-width:1400px) 27vw, 360px"}
      alt=""
      decoding="async"
      width={1200}
      height={800}
    />
  </div>;
}
