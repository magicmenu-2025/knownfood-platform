import { cache, type ReactNode } from "react";
import { connection } from "next/server";
import {
  dehydrate,
  HydrationBoundary,
  QueryClient,
} from "@tanstack/react-query";
import { kitchenUrl, demoMode } from "./server";
import type { Dag, Page } from "../types/api";
import { SITE_ORIGIN } from "./site";
export const workspaceDemo = cache(async () => {
  // The same standalone image can serve live traffic or explicit demo tests.
  await connection();
  return demoMode();
});
const read = cache(async (path: string) => {
  const response = await fetch(kitchenUrl(path), {
    next: { revalidate: 60 },
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw Error("Public record unavailable");
  return response.json();
});
export async function PublicPage({
  paths = [],
  catalog = false,
  children,
}: {
  paths?: string[];
  catalog?: boolean;
  children: ReactNode;
}) {
  if (await workspaceDemo()) return children;
  const client = new QueryClient();
  await Promise.all([
    ...paths.map((path) =>
      client.prefetchQuery({
        queryKey: ["read", false, path],
        queryFn: () => read(path),
      }),
    ),
    ...(catalog
      ? [
          client.prefetchQuery({
            queryKey: ["catalog", false, "min_trust_tier=0"],
            queryFn: async () => {
              const items: Dag[] = [];
              for (let offset = 0; ; offset += 100) {
                const page: Page<Dag> = await read(
                  "dags?min_trust_tier=0&limit=100&offset=" + offset,
                );
                items.push(...page.items);
                if (page.items.length < page.limit) return items;
              }
            },
          }),
        ]
      : []),
  ]);
  return (
    <HydrationBoundary state={dehydrate(client)}>{children}</HydrationBoundary>
  );
}
export async function articleMetadata(section: "dags" | "diets", slug: string) {
  let title = slug.replaceAll("-", " ");
  if (!(await workspaceDemo())) {
    try {
      title = (await read(section + "/" + encodeURIComponent(slug))).title;
    } catch {
      /* The article displays the API response. */
    }
  }
  return {
    title,
    alternates: {
      canonical:
        SITE_ORIGIN + "/" + section + "/" + encodeURIComponent(slug),
    },
  };
}
