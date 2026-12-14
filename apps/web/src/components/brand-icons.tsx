import React from "react";

export type KnowingFoodIconProps = React.SVGProps<SVGSVGElement> & {
  size?: number;
};

/** Knowing.Food — Master Emblem (Tri-Facet Vault) */
export function FoundationEmblem({ size = 34, style, ...props }: KnowingFoodIconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
      style={{ flex: "none", ...style }}
      {...props}
    >
      <polygon
        points="32,7 53.65,19.5 53.65,44.5 32,57 10.35,44.5 10.35,19.5"
        stroke="currentColor"
        strokeWidth="3.2"
        strokeLinejoin="miter"
      />
      <path
        d="M32 32 L10.35 19.5 M32 32 L53.65 19.5 M32 32 L32 57"
        stroke="currentColor"
        strokeWidth="3.2"
        strokeLinecap="square"
        strokeLinejoin="miter"
      />
      <polygon
        points="32,13.75 41.96,19.5 32,25.25 22.04,19.5"
        stroke="var(--leaf, #2c7a4b)"
        strokeWidth="3.2"
        strokeLinejoin="miter"
      />
      <polygon
        points="16.2,29.62 26.15,35.38 26.15,46.88 16.2,41.12"
        stroke="var(--saffron, #f0ac18)"
        strokeWidth="3.2"
        strokeLinejoin="miter"
      />
      <polygon
        points="47.8,29.62 37.85,35.38 37.85,46.88 47.8,41.12"
        stroke="var(--steel, #2f6690)"
        strokeWidth="3.2"
        strokeLinejoin="miter"
      />
    </svg>
  );
}

type Division = "food" | "recipes" | "kitchens" | "physics";

const marks: Record<Division, React.ReactNode> = {
  physics: <><path d="M25 9h14m-11 0v16L13 49a5 5 0 0 0 4 7h30a5 5 0 0 0 4-7L36 25V9" /><path d="M21 39h22l8 13H13Z" fill="var(--steel, #2f6690)" /></>,
  food: (
    <>
      <path d="M32 19c-6 0-8 5-10 11-2 5-8 8-8 15 0 8 7 12 18 12s18-4 18-12c0-7-6-10-8-15-2-6-4-11-10-11Z" fill="var(--leaf, #2c7a4b)" />
      <path d="M32 19c0-6 2-10 7-13" />
    </>
  ),
  recipes: (
    <>
      <path d="M32 10v43m-11 0h22M10 17h44M16 18 8 37h16L16 18Zm32 0-8 19h16l-8-19Z" />
      <path d="M8 37h16c-1 9-15 9-16 0Zm32 0h16c-1 9-15 9-16 0Z" fill="var(--gold, #c98a00)" />
    </>
  ),
  kitchens: (
    <>
      <path d="M13 28h38v16a8 8 0 0 1-8 8H21a8 8 0 0 1-8-8Z" fill="var(--steel, #2f6690)" />
      <path d="M6 33h7m38 0h7M10 24h44M28 18h8m-6-7c-2-3 2-5 0-8" />
    </>
  ),
};

export function DivisionIcon({ id, size = 32, style, ...props }: KnowingFoodIconProps & { id: Division }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" stroke="currentColor"
      strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"
      style={{ flex: "none", ...style }} {...props}>
      {marks[id]}
    </svg>
  );
}
