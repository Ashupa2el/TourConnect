import "./globals.css";

export const metadata = {
  title: "India Tourism Explorer | Discover · Plan · Experience",
  description: "Discover Indian destinations, explore attractions with explainable ML recommendations, and plan your next journey."
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
