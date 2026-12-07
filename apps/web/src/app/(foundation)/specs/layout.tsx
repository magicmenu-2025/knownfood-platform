import "./specs.css";
export default function SpecsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <div className="specs editorial-wrap">{children}<nav aria-label="Commercial specifications" className="page-actions"><a href="/developers">Get commercial API access →</a><a href="/brands">Map your SKUs to KFS specifications →</a></nav></div>;
}
