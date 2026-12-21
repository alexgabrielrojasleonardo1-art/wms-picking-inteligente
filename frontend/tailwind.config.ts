import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        wms: {
          navy: {
            950: "#0F1E29",
            900: "#172B3A",
            800: "#1D384B",
            700: "#24475B",
            600: "#315B73",
          },
          amber: {
            500: "#E99A35",
            600: "#D18322",
            50: "#FDF5E8",
            200: "#F4D6A8",
          },
          canvas: "#F5F6F3",
          surface: "#FFFFFF",
          subtle: "#EEF0EC",
          border: "#DCE2E5",
          borderStrong: "#C3CDD2",
          ink: {
            900: "#202B33",
            700: "#42525D",
            500: "#71808A",
            400: "#94A1AA",
          },
          estado: {
            ok: "#1F7A4D",
            okBg: "#EAF5EF",
            okBorder: "#B9DFCA",
            warn: "#9A610C",
            warnBg: "#FDF6E7",
            warnBorder: "#F0D296",
            error: "#B9382C",
            errorBg: "#FDECEC",
            errorBorder: "#F3C0BA",
          },
        },
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', "system-ui", "-apple-system", "sans-serif"],
        mono: ['"IBM Plex Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        sm: "2px",
        DEFAULT: "4px",
        md: "6px",
        lg: "8px",
      },
    },
  },
  plugins: [],
};

export default config;
