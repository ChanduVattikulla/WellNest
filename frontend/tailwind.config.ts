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
      },
    },
  },
  plugins: [],
};

export default config;
