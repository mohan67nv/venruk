import React from "react";

export interface CardProps {
  title?: string;
  subtitle?: string;
  children: React.ReactNode;
  className?: string;
}

export default function Card({ title, subtitle, children, className }: CardProps) {
  return (
    <article className={`vds-card${className ? ` ${className}` : ""}`}>
      {title ? (
        <header className="vds-card__header">
          <h3 className="vds-card__title">{title}</h3>
          {subtitle ? <p className="vds-card__subtitle">{subtitle}</p> : null}
        </header>
      ) : null}
      {children}
    </article>
  );
}
