import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#070b14",
          900: "#0b1220",
          800: "#111827",
          700: "#1f2937",
        },
        allow: { DEFAULT: "#059669", soft: "#d1fae5" },
        edit: { DEFAULT: "#d97706", soft: "#fef3c7" },
        flag: { DEFAULT: "#ea580c", soft: "#ffedd5" },
        block: { DEFAULT: "#dc2626", soft: "#fee2e2" },
      },
      boxShadow: {
        card: "0 1px 2px rgba(15,23,42,0.06), 0 8px 24px rgba(15,23,42,0.04)",
      },
    },
  },
  plugins: [],
};

export default config;
