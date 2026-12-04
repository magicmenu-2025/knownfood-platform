import React from "react";

export type KnowingFoodIconProps = React.SVGProps<SVGSVGElement> & {
  size?: number;
  /** Hides fine calibration ticks for crisp rendering at <= 22px UI sizes */
  compact?: boolean;
};

/** Knowing Food Foundation — Master Emblem (Tri-Facet Vault) */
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

/** Division 1 — Knowing Food (Botanical Pear Cross-Section) */
export function KnowingFoodIcon({ size = 32, compact, style, ...props }: KnowingFoodIconProps) {
  const showDetail = compact !== undefined ? !compact : size >= 24;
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
      {showDetail && (
        <g stroke="currentColor" strokeWidth="1.15" opacity="0.68">
          <line x1="11" y1="38.5" x2="53" y2="38.5" strokeDasharray="3 2.5" />
          <line x1="17" y1="21.5" x2="47" y2="21.5" strokeDasharray="3 2.5" />
          <line x1="20" y1="15" x2="20" y2="55" strokeDasharray="3 2.5" />
          <line x1="44" y1="15" x2="44" y2="55" strokeDasharray="3 2.5" />
          <path d="M11 38.5h5 M12.5 36.3v2.2 M14.5 37v1.5 M48 38.5h5 M49.5 37v1.5 M51.5 36.3v2.2" />
          <line x1="32" y1="54.5" x2="32" y2="59" />
        </g>
      )}
      <path
        d="M29.8 20.6 C26.6 20.9 25 24 24.4 27.6 C23.6 31.8 18.8 34.8 18.8 42.4 C18.8 48.2 22.8 52.2 28.4 52.2 C29.4 52.2 29.8 51.6 29.8 50.6 V47.8 C26.3 46.8 24.6 43.8 25.4 39.8 C26.1 36.4 28.1 34 29.8 32.4 Z"
        fill="var(--leaf, #2c7a4b)"
      />
      <path
        d="M34.2 20.6 C37.4 20.9 39 24 39.6 27.6 C40.4 31.8 45.2 34.8 45.2 42.4 C45.2 48.2 41.2 52.2 35.6 52.2 C34.6 52.2 34.2 51.6 34.2 50.6 V47.8 C37.7 46.8 39.4 43.8 38.6 39.8 C37.9 36.4 35.9 34 34.2 32.4 Z"
        fill="var(--leaf, #2c7a4b)"
      />
      <path
        d="M32 17.5 C26.5 17.5 24.3 21.5 23.2 26.8 C22.1 31.8 16 34.6 16 42.8 C16 50.2 21.6 55 28.6 55 C30.4 55 31.4 54.4 32 53.5 C32.6 54.4 33.6 55 35.4 55 C42.4 55 48 50.2 48 42.8 C48 34.6 41.9 31.8 40.8 26.8 C39.7 21.5 37.5 17.5 32 17.5 Z"
        stroke="currentColor"
        strokeWidth="2.6"
        strokeLinejoin="round"
      />
      <line x1="32" y1="17.5" x2="32" y2="53.5" stroke="currentColor" strokeWidth="2.1" />
      <path
        d="M32 31.8 C28.2 34.8 25.8 38.4 26.4 42.6 C26.9 45.8 29.2 48 32 48.6 C34.8 48 37.1 45.8 37.6 42.6 C38.2 38.4 35.8 34.8 32 31.8 Z"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinejoin="round"
      />
      <path
        d="M29.6 39.2 C28.2 40.5 28 42.4 29.2 43.2 C30.1 43.8 30.6 42.5 30.4 40.8 C30.3 39.9 30 39.4 29.6 39.2 Z"
        fill="currentColor"
      />
      <path
        d="M34.4 39.2 C35.8 40.5 36 42.4 34.8 43.2 C33.9 43.8 33.4 42.5 33.6 40.8 C33.7 39.9 34 39.4 34.4 39.2 Z"
        fill="currentColor"
      />
      <path d="M32 17.5 C32 13.5 30.4 10.6 28 9" stroke="currentColor" strokeWidth="2.8" strokeLinecap="square" />
      <path
        d="M33.2 14.2 C33.5 9.2 37.6 6.2 44.5 6.4 C43.8 12.6 39.6 15.8 33.2 14.2 Z"
        fill="var(--leaf, #2c7a4b)"
        stroke="currentColor"
        strokeWidth="2.4"
        strokeLinejoin="miter"
      />
      <line x1="34.5" y1="13.2" x2="41.5" y2="8.8" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

/** Division 2 — Knowing Recipes (Culinary Balance Scale) */
export function KnowingRecipesIcon({ size = 32, compact, style, ...props }: KnowingFoodIconProps) {
  const showDetail = compact !== undefined ? !compact : size >= 24;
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
      {showDetail && (
        <g stroke="currentColor" strokeWidth="1.25" opacity="0.72">
          <path d="M25.5 24.5h2.5 M26.5 27.5h1.5 M25.5 30.5h2.5 M26.5 33.5h1.5 M25.5 36.5h2.5 M26.5 39.5h1.5" />
          <path d="M36 24.5h2.5 M36 27.5h1.5 M36 30.5h2.5 M36 33.5h1.5 M36 36.5h2.5 M36 39.5h1.5" />
        </g>
      )}
      <path d="M26.6 13.5 H11 V16.7 H26.6 M37.4 13.5 H53 V16.7 H37.4" stroke="currentColor" strokeWidth="2.3" strokeLinejoin="miter" />
      <rect x="30.2" y="20.7" width="3.6" height="25.3" stroke="currentColor" strokeWidth="2.2" />
      <path d="M25 46 H39 V49.5 H43 V55.5 H21 V49.5 H25 Z" stroke="currentColor" strokeWidth="2.4" strokeLinejoin="miter" />
      {showDetail && (
        <path
          d="M24 55.5v-2.6 M27 55.5v-3.6 M30 55.5v-2.6 M32 55.5v-3.8 M34 55.5v-2.6 M37 55.5v-3.6 M40 55.5v-2.6"
          stroke="currentColor"
          strokeWidth="1.25"
        />
      )}
      <circle cx="32" cy="15.1" r="5.6" stroke="currentColor" strokeWidth="2.5" />
      <line x1="32" y1="15.1" x2="32" y2="11.4" stroke="currentColor" strokeWidth="2" strokeLinecap="square" />
      <circle cx="32" cy="15.1" r="1.4" fill="currentColor" />
      <path d="M16 16.7 V29 M13.2 21.5 H18.8 M13.2 21.5 V29 M18.8 21.5 V29" stroke="currentColor" strokeWidth="2.1" strokeLinecap="square" />
      <rect x="14.2" y="29" width="4.2" height="4.2" fill="var(--saffron, #f0ac18)" stroke="currentColor" strokeWidth="2" />
      <rect x="11.6" y="33.2" width="4.8" height="6.8" fill="var(--saffron, #f0ac18)" stroke="currentColor" strokeWidth="2" />
      <rect x="16.4" y="35.4" width="4.4" height="4.6" fill="var(--gold, #c98a00)" stroke="currentColor" strokeWidth="2" />
      <path d="M8.5 40 H23.5 L21.6 43 H10.4 Z" stroke="currentColor" strokeWidth="2.3" strokeLinejoin="miter" />
      <path d="M48 16.7 V29 M45.2 21.5 H50.8 M45.2 21.5 V29 M50.8 21.5 V29" stroke="currentColor" strokeWidth="2.1" strokeLinecap="square" />
      <rect x="45.6" y="29" width="4.2" height="4.2" fill="var(--saffron, #f0ac18)" stroke="currentColor" strokeWidth="2" />
      <rect x="43.2" y="35.4" width="4.4" height="4.6" fill="var(--saffron, #f0ac18)" stroke="currentColor" strokeWidth="2" />
      <rect x="47.6" y="33.2" width="4.8" height="6.8" fill="var(--gold, #c98a00)" stroke="currentColor" strokeWidth="2" />
      <path d="M40.5 40 H55.5 L53.6 43 H42.4 Z" stroke="currentColor" strokeWidth="2.3" strokeLinejoin="miter" />
    </svg>
  );
}

/** Division 3 — Knowing Kitchens (Commercial Steam-Jacketed Kettle) */
export function KnowingKitchensIcon({ size = 32, style, ...props }: KnowingFoodIconProps) {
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
      <path d="M25.5 18.5 C24 15.8 27 13.8 25.5 11" stroke="currentColor" strokeWidth="2.4" strokeLinecap="square" />
      <path d="M32 17.5 C30.5 14.5 33.5 12.2 32 9.2" stroke="currentColor" strokeWidth="2.4" strokeLinecap="square" />
      <path d="M38.5 18.5 C37 15.8 40 13.8 38.5 11" stroke="currentColor" strokeWidth="2.4" strokeLinecap="square" />
      <path
        d="M40.2 29 C40.2 38.4 36.4 44.2 30.8 44.2 C27.2 44.2 24.4 42.3 22.8 39.6 C24.6 44.5 28 47.4 32 47.4 C38.5 47.4 42.9 40.6 42.9 29 Z"
        fill="var(--steel, #2f6690)"
      />
      <path d="M13.5 43.2 H18.2 V52.5 H11 V47 Z" fill="var(--steel, #2f6690)" />
      <path d="M45.8 43.2 H50.5 L53 47 V52.5 H45.8 Z" fill="var(--steel, #2f6690)" />
      <rect x="32" y="48.5" width="4.8" height="4" fill="var(--steel, #2f6690)" />
      <path d="M29.2 21.8 H34.8 M32 21.8 V24.2" stroke="currentColor" strokeWidth="2.5" strokeLinecap="square" />
      <path d="M21.5 28.2 C22.4 24.6 26.2 24 32 24 C37.8 24 41.6 24.6 42.5 28.2" stroke="currentColor" strokeWidth="2.5" strokeLinejoin="miter" />
      <line x1="18.5" y1="28.2" x2="45.5" y2="28.2" stroke="currentColor" strokeWidth="2.6" strokeLinecap="square" />
      <path d="M20.5 28.2 C20.5 41.2 25.2 48.2 32 48.2 C38.8 48.2 43.5 41.2 43.5 28.2" stroke="currentColor" strokeWidth="2.6" strokeLinejoin="round" />
      <path d="M27.2 48.2 V52.5 M36.8 48.2 V52.5 M25.5 52.5 H38.5" stroke="currentColor" strokeWidth="2.5" strokeLinecap="square" />
      <path d="M14.2 31.8 H18.2 V52.5 H11 V47 L14.2 43.2 Z" stroke="currentColor" strokeWidth="2.5" strokeLinejoin="miter" />
      <line x1="18.2" y1="35.2" x2="21.2" y2="35.2" stroke="currentColor" strokeWidth="2.5" />
      <line x1="11.2" y1="34.5" x2="14.2" y2="34.5" stroke="currentColor" strokeWidth="2.5" />
      <path d="M45.8 31.8 H49.8 V43.2 L53 47 V52.5 H45.8 Z" stroke="currentColor" strokeWidth="2.5" strokeLinejoin="miter" />
      <line x1="42.8" y1="35.2" x2="45.8" y2="35.2" stroke="currentColor" strokeWidth="2.5" />
      <path d="M49.8 34.5 H54.2 V41.2 H57" stroke="currentColor" strokeWidth="2.5" strokeLinecap="square" strokeLinejoin="miter" />
    </svg>
  );
}

export function DivisionIcon({ id, ...props }: KnowingFoodIconProps & { id: "food" | "recipes" | "kitchens" }) {
  if (id === "food") return <KnowingFoodIcon {...props} />;
  if (id === "recipes") return <KnowingRecipesIcon {...props} />;
  return <KnowingKitchensIcon {...props} />;
}
