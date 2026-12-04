import type { Config } from "tailwindcss";
export default {
  content: ["./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "var(--paper)",
        surface: "var(--surface)",
        wash: "var(--wash)",
        ink: "var(--ink)",
        mute: "var(--muted)",
        line: "var(--line)",
        spruce: "var(--primary)",
        saffron: "var(--saffron)",
        leaf: "var(--leaf)",
        gold: "var(--gold)",
        steel: "var(--steel)",
        flag: "var(--flag)",
        band: "var(--band)",
        bandink: "var(--band-ink)",
        bandmute: "var(--band-muted)",
        bandline: "var(--band-line)",
        div: "var(--div)",
      },
      fontFamily: {
        display: "var(--font-display)",
        body: "var(--font-body)",
        mono: "var(--font-mono)",
      },
    },
  },
} satisfies Config;
