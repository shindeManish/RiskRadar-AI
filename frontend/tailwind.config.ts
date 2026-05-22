// Aura-Risk · tailwind.config.ts
import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./dashboard/**/*.{ts,tsx}",
    "./pages/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans:  ["var(--font-dm-sans)", "system-ui", "sans-serif"],
        mono:  ["var(--font-space-mono)", "'Courier New'", "monospace"],
      },
      colors: {
        obsidian: {
          DEFAULT: "#050505",
          2: "#0a0a0f",
          3: "#111118",
          4: "#1a1a24",
          5: "#22222e",
        },
        cyan:    "#00F0FF",
        crimson: "#FF003C",
        amber:   "#FFB800",
        "risk-green": "#00FF88",
      },
      animation: {
        "pulse-ring":  "pulse-ring 2s ease-in-out infinite",
        "fade-in":     "fade-in 0.4s ease both",
        "blink":       "blink 1.2s ease-in-out infinite",
      },
      keyframes: {
        "pulse-ring": {
          "0%, 100%": { transform: "scale(1)",    opacity: "0.4" },
          "50%":       { transform: "scale(1.15)", opacity: "0.8" },
        },
        "fade-in": {
          "from": { opacity: "0", transform: "translateY(6px)" },
          "to":   { opacity: "1", transform: "translateY(0)"   },
        },
        "blink": {
          "0%, 100%": { opacity: "1" },
          "50%":       { opacity: "0.3" },
        },
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.5rem",
      },
      backdropBlur: {
        xl: "24px",
      },
    },
  },
  plugins: [],
};

export default config;
