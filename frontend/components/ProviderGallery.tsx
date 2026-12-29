"use client";

import { useRef, useState } from "react";
import { ProviderImage } from "./ProviderImage";

export type ProviderGalleryImage = { id: string; url: string; description: string; caption?: string | null };

function visibleCaption(image: ProviderGalleryImage) {
  const caption = image.caption || image.description;
  return /^(AI-generated editorial illustration|Fictional demo provider imagery)/i.test(caption.trim()) ? null : caption;
}

export function ProviderGallery({ images }: { images: ProviderGalleryImage[] }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [selected, setSelected] = useState(0);
  const [unavailable, setUnavailable] = useState<Set<string>>(new Set());
  if (!images.length) return null;
  const current = images[selected];

  function move(offset: number) {
    setSelected((index) => (index + offset + images.length) % images.length);
  }

  return (
    <section className="providerGallery" aria-labelledby="provider-gallery-heading">
      <div className="sectionHeading"><p className="eyebrow">Portfolio</p><h2 id="provider-gallery-heading">Explore the gallery</h2></div>
      <div className="providerGalleryGrid">
        {images.map((image, index) => (
          <button key={image.id} className="galleryTile" type="button" disabled={unavailable.has(image.url)} onClick={() => { setSelected(index); dialog.current?.showModal(); }} aria-label={`View image: ${image.description}`}>
            <span className="galleryTileImage"><ProviderImage src={image.url} alt="" sizes="(max-width: 640px) 50vw, 280px" onUnavailable={() => setUnavailable((previous) => new Set(previous).add(image.url))} /></span>
            {visibleCaption(image) ? <span>{visibleCaption(image)}</span> : null}
          </button>
        ))}
      </div>
      <dialog ref={dialog} className="providerLightbox" aria-label="Provider gallery image" onKeyDown={(event) => {
        if (event.key === "ArrowLeft") { event.preventDefault(); move(-1); }
        if (event.key === "ArrowRight") { event.preventDefault(); move(1); }
      }} onClick={(event) => { if (event.target === event.currentTarget) dialog.current?.close(); }}>
        <div className="lightboxContent">
          <div className="lightboxToolbar"><span>Image {selected + 1} of {images.length}</span><button className="secondaryButton" type="button" onClick={() => dialog.current?.close()}>Close</button></div>
          <div className="lightboxImage"><ProviderImage key={current.url} src={current.url} alt={current.description} sizes="90vw" onUnavailable={() => setUnavailable((previous) => new Set(previous).add(current.url))} /></div>
          <div className="lightboxToolbar">{visibleCaption(current) ? <span>{visibleCaption(current)}</span> : null}{images.length > 1 ? <div className="lightboxControls"><button className="secondaryButton" type="button" onClick={() => move(-1)}>Previous</button><button className="secondaryButton" type="button" onClick={() => move(1)}>Next</button></div> : null}</div>
        </div>
      </dialog>
    </section>
  );
}
