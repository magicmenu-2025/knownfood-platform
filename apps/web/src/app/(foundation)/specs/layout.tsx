import "./specs.css";
export default function SpecsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <div className="specs editorial-wrap">{children}</div>;
}
