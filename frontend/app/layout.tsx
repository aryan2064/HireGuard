import "@fontsource-variable/manrope/index.css";

import Navigation from "./navigation";
import "./globals.css";
export const metadata = {
  title: "HireGuard",
  description: "Recruitment fraud investigation workspace",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{if(localStorage.getItem('hireguard.theme')==='dark')document.documentElement.dataset.theme='dark'}catch{}",
          }}
        />
      </head>
      <body>
        <Navigation />
        {children}
      </body>
    </html>
  );
}
