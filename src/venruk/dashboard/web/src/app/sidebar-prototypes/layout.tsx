import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Sidebar prototypes — Venruk",
  description: "Temporary isolated sidebar UX prototypes",
};

export default function SidebarPrototypesLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return children;
}
