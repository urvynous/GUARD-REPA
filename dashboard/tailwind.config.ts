import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F8F9FA",
        surface: "#FFFFFF",
        border: "#E2E8F0",
        ink: "#1C273C",
        secondary: "#596882",
        accent: "#6F42C1",
        "accent-hover": "#5A32A3",
        "accent-tint": "#F3EEFA",
        brightblue: "#007BFF",
        turquoise: "#00CCCC",
        cyanaccent: "#0DCAF0",
        tealaccent: "#17A2B8",
        "warning-bg": "#FFFBEB",
        "warning-border": "#F59E0B",
        "warning-text": "#92400E",
      },
      borderRadius: { DEFAULT: "10px", md: "10px", lg: "10px", xl: "10px" },
      boxShadow: {
        card: "0 1px 3px rgba(28, 39, 60, 0.05)",
        popover: "0 8px 24px rgba(28, 39, 60, 0.12)",
      },
      fontFamily: {
        sans: ["Poppins", "Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
} satisfies Config;
