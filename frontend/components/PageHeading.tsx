import type { ReactNode } from "react";

export function PageHeading({ eyebrow, title, description, meta, actions }: {
  eyebrow?: string;
  title: string;
  description?: string;
  meta?: ReactNode;
  actions?: ReactNode;
}) {
  return <header className="pageHeading">
    <div className="pageHeadingCopy">
      {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
      <h1>{title}</h1>
      {description ? <p className="pageHeadingDescription">{description}</p> : null}
      {meta}
    </div>
    {actions ? <div className="pageHeadingActions">{actions}</div> : null}
  </header>;
}
