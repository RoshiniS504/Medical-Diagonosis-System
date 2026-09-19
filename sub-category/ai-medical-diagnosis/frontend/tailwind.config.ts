import type { Config } from "tailwindcss";

const config: Config = {
  // "media": every `dark:` utility across the app follows the OS's
  // prefers-color-scheme, same as the CSS custom-property tokens in
  // globals.css already do. There is no theme toggle/provider that ever
  // adds a `.dark` class anywhere, so the previous "class" strategy meant
  // every `dark:` utility in the codebase was dead CSS — this switch is
  // what actually makes them take effect, not a stylistic preference.
  darkMode: "media",
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: "hsl(var(--primary))",
        muted: "hsl(var(--muted))",
        border: "hsl(var(--border))",
        risk: {
          low: "hsl(var(--risk-low))",
          moderate: "hsl(var(--risk-moderate))",
          high: "hsl(var(--risk-high))",
          uncertain: "hsl(var(--risk-uncertain))",
        },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "-apple-system", "Segoe UI", "sans-serif"],
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "var(--radius-md)",
        xl: "var(--radius-lg)",
      },
      boxShadow: {
        soft: "var(--shadow-sm)",
        "soft-md": "var(--shadow-md)",
      },
      transitionTimingFunction: {
        "out-soft": "var(--ease-out)",
      },
      transitionDuration: {
        fast: "150ms",
      },
    },
  },
  plugins: [],
};

export default config;
