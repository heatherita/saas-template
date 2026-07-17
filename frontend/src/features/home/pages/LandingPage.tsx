import type { ReactNode } from "react";
import { BRAND_NAME } from "@/shared/lib/env";

export default function LandingPage() {
  return (
    <main className="min-h-[calc(100vh-6rem)] bg-slate-50 px-4 py-8 text-slate-950 sm:px-8 lg:px-12">
      <div className="mx-auto grid max-w-6xl gap-8 lg:grid-cols-[minmax(320px,0.95fr)_minmax(360px,1fr)] lg:items-start">
        <section className="space-y-7">
          <header className="space-y-4">
            <h1
              className="text-center text-4xl font-bold leading-tight text-slate-950 sm:text-5xl lg:text-left"
            >
              {BRAND_NAME}
            </h1>
            <AccentRule />
            <p className="text-center text-lg leading-8 text-slate-700 lg:text-left">
              A practical starter portal for tenant-based products with accounts, roles, admin workflows, uploads, and public sharing hooks already in place.
            </p>
          </header>

          <ContentSection title="Core Workflows">
            <p>
              Sign in, register a domain, invite users, manage tenant membership, and review uploaded media from one application shell.
            </p>
          </ContentSection>

          <ContentSection title="Template Defaults">
            <p>
              Branding, browser storage namespace, database URL, media bucket, CORS origins, and public base URLs are environment-driven so each product can start with clean defaults.
            </p>
          </ContentSection>
        </section>

        <section className="rounded border bg-white p-5 shadow-sm">
          <ContentSection title="What Is Included">
            <ol className="space-y-3">
              <NumberedItem number={1}>Local authentication with MFA and password reset hooks.</NumberedItem>
              <NumberedItem number={2}>Platform admins, domain admins, members, and viewers.</NumberedItem>
              <NumberedItem number={3}>Tenant-scoped media uploads with moderation status.</NumberedItem>
              <NumberedItem number={4}>Public domain metadata and share-preview endpoints.</NumberedItem>
              <NumberedItem number={5}>
                Docker Compose profiles for development and production-style deployments.
              </NumberedItem>
            </ol>
          </ContentSection>
        </section>
      </div>

      <footer className="mx-auto mt-12 max-w-6xl border-t border-slate-200 py-7 text-center text-sm text-slate-600">
        Copyright 2026 {BRAND_NAME}. All rights reserved.
      </footer>
    </main>
  );
}

function AccentRule() {
  return (
    <div className="flex items-center justify-center gap-3 lg:justify-start" aria-hidden="true">
      <span className="h-1 w-24 rounded-full bg-slate-300" />
      <span className="h-3 w-3 rotate-45 rounded-sm bg-emerald-300" />
      <span className="h-1 w-24 rounded-full bg-slate-300" />
    </div>
  );
}

function ContentSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-3">
      <div>
        <h2 className="text-2xl font-semibold text-slate-950">{title}</h2>
        <div className="mt-1 h-1 w-20 rounded-full bg-emerald-300" />
      </div>
      <div className="space-y-4 text-base leading-7 text-slate-950">{children}</div>
    </section>
  );
}

function NumberedItem({ number, children }: { number: number; children: ReactNode }) {
  return (
    <li className="grid grid-cols-[1.75rem_1fr] gap-3 text-base leading-6 text-slate-950">
      <span className="flex h-7 w-7 items-center justify-center rounded-full bg-emerald-100 text-sm font-medium text-emerald-900">
        {number}
      </span>
      <span>{children}</span>
    </li>
  );
}
