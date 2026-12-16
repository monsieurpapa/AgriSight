import React from 'react';
import { Link } from 'react-router-dom';

// Shared layout for the Privacy and Terms pages, which are public routes with no
// app shell: readable line length and spacing without relying on the Tailwind
// typography plugin (not installed).
export const LegalPage = ({ title, updated, children }) => (
  <div className="min-h-screen bg-background px-4 py-10 sm:px-6 lg:px-8">
    <div className="mx-auto max-w-6xl">
      <Link to="/landing" className="font-display text-2xl font-light tracking-tight text-foreground">
        AgriSight
      </Link>
      <article className="mt-10 max-w-prose space-y-6 pb-12 text-foreground">
        <header>
          <h1 className="text-3xl">{title}</h1>
          <p className="mt-2 text-sm text-muted-foreground">Last updated {updated}</p>
        </header>
        {children}
      </article>
    </div>
  </div>
);

export const Section = ({ title, children }) => (
  <section className="space-y-2">
    <h2 className="text-xl">{title}</h2>
    <div className="space-y-2 leading-7 text-muted-foreground [&_strong]:text-foreground [&_a]:text-foreground [&_a]:underline [&_li]:ml-5 [&_li]:list-disc">
      {children}
    </div>
  </section>
);
