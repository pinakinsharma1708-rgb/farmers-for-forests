/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: {
          50: "#f1f8f4",
          100: "#dcefe1",
          200: "#b8dec5",
          500: "#2d6a4f",
          600: "#1b4332",
          700: "#163d2b",
        },
      },
    },
  },
  plugins: [],
};
