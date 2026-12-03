import { Shell } from "@/components/shell";
export default function FoundationLayout({ children }: { children: React.ReactNode }) {
  return <Shell demo={false}>{children}</Shell>;
}
