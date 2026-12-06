import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import QueryProvider from "./providers";
import { ThemeProvider } from "@/vds/themes/ThemeProvider";
import { ToastProvider } from "@/vds/primitives/Toast";
import { WorkspaceAuthProvider } from "@/lib/workspace-auth";
import { DEFAULT_VENRUK_THEME, THEME_STORAGE_KEY, themeDataAttribute } from "@/vds/themes";

const inter = Inter({ subsets: ["latin"] });

const THEME_BOOTSTRAP = `(function(){try{var k=${JSON.stringify(THEME_STORAGE_KEY)};var t=localStorage.getItem(k);var ok=t==="obsidian-glass"||t==="dark"||t==="executive-paper"||t==="executive-hybrid"||t==="editor-gray"||t==="high-contrast"||t==="venruk";if(ok){var r=document.documentElement;r.dataset.theme=t;var light=t==="executive-paper"||t==="executive-hybrid";r.style.colorScheme=light?"light":t==="venruk"?"light dark":"dark"}}catch(e){}})();`;

export const metadata: Metadata = {
  title: "Venruk — Engineering Intelligence Workspace",
  description: "Adaptive Engineering Intelligence Workspace (Face web console)",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-theme={themeDataAttribute(DEFAULT_VENRUK_THEME)} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOTSTRAP }} />
      </head>
      <body className={inter.className}>
        <QueryProvider>
          <WorkspaceAuthProvider>
            <ThemeProvider>
              <ToastProvider>
                <div className="workspace-root">{children}</div>
              </ToastProvider>
            </ThemeProvider>
          </WorkspaceAuthProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
