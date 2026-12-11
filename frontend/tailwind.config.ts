import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#171827",
        violet: {
          primary: "#6C63FF",
          soft: "#A99BFF",
        },
        surface: {
          soft: "#F5F4FA",
        },
        wn: {
          bg: "var(--wn-bg)",
          surface: "var(--wn-surface)",
          elevated: "var(--wn-surface-elevated)",
          border: "var(--wn-border)",
          text: "var(--wn-text)",
          muted: "var(--wn-text-muted)",
          accent: "var(--wn-accent)",
          "accent-soft": "var(--wn-accent-soft)",
          success: "var(--wn-success)",
          warning: "var(--wn-warning)",
          error: "var(--wn-error)",
        },
      },
      borderRadius: {
        xl: "0.875rem",
        "2xl": "1.125rem",
      },
    },
  },
  plugins: [],
};

export default config;
