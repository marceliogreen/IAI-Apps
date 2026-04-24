import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ivory: "#F2EFE6",
        ink: "#1C2B2E",
        slate: "#2D3E42",
        teal: "#0F5C63",
        tealSoft: "#D9E6E4",
        gold: "#C49A3E",
        goldSoft: "#EEE3CA",
        stone: "#8A847A",
        line: "#C9C3B4",
      },
      fontFamily: {
        serif: ["Georgia", "serif"],
        sans: ["Arial", "system-ui", "sans-serif"],
        mono: ["Courier New", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
