"use client";

import Image from "next/image";
import { useState } from "react";
import { Icon } from "./Icon";

export function ProviderImage({ src, alt, sizes, onUnavailable }: {
  src: string;
  alt: string;
  sizes: string;
  onUnavailable?: () => void;
}) {
  const [failed, setFailed] = useState(false);
  const [small, setSmall] = useState(false);
  if (failed) return <span className="unavailableImage"><Icon name="grid" size={24} />Image unavailable</span>;
  return <Image src={src} alt={alt} fill sizes={sizes} unoptimized className={small ? "providerImageSmall" : undefined} onLoad={(event) => {
    const image = event.currentTarget;
    setSmall(image.naturalWidth < 480 || image.naturalHeight < 270);
  }} onError={() => {
    setFailed(true);
    onUnavailable?.();
  }} />;
}
