"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  ArrowUpRight,
  BookOpen,
  Check,
  FlaskConical,
  Sprout,
  KeyRound,
  Menu,
  Moon,
  Radio,
  ShieldCheck,
  ShieldQuestion,
  TriangleAlert,
  X,
} from "lucide-react";
import { request, type Session } from "@/lib/api-client";
const Context = createContext<Session>({ demo: false, apiKey: "" });
export const useSession = () => useContext(Context);
export function useResource<T>(path: string, enabled = true) {
  const s = useSession();
  return useQuery({
    queryKey: ["read", s.demo, path],
    queryFn: ({ signal }) => request<T>(s, path, undefined, signal),
    enabled,
    retry: false,
  });
}
export function Modal({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    d?.showModal();
    return () => d?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="dialog-body">
        <div className="section-line">
          <h2>{title}</h2>
          <button aria-label="Close dialog" onClick={close}>
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
export function Shell({
  demo,
  children,
}: {
  demo: boolean;
  children: ReactNode;
}) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { staleTime: 15000, refetchOnWindowFocus: false },
        },
      }),
  );
  const [key, setKey] = useState(""),
    [draft, setDraft] = useState(""),
    [auth, setAuth] = useState(false),
    [menu, setMenu] = useState(false);
  const pathname = usePathname();
  const isWorkspace = /^(?:\/recipes|\/dags|\/diets|\/ops|\/reserve)(?:\/|$)/.test(pathname);
  useEffect(() => {
    const dark = localStorage.getItem("lk-theme");
    if (dark) document.documentElement.dataset.theme = dark;
  }, []);
  const nav = [
    ["/food", "Food"],
    ["/recipes", "Recipes"],
    ["/kitchens", "Kitchens"],
    ["/about", "Our purpose"],
    ["/developers", "Developers"],
  ];
  const isActive = (url: string) => pathname.startsWith(url) ||
    (url === "/food" && /^\/(?:search|product)(?:\/|$)/.test(pathname)) ||
    (url === "/recipes" && pathname.startsWith("/dags")) ||
    (url === "/kitchens" && /^\/(?:ops|reserve|diets)(?:\/|$)/.test(pathname));
  return (
    <QueryClientProvider client={client}>
      <Context.Provider value={{ demo, apiKey: key }}>
        <header className="mast foundation-mast">
          <div className="mast-inner">
            <Link className="brand foundation-brand" href="/" aria-label="Knowing Food home">
              <span className="mark">
                <Sprout size={27} strokeWidth={1.5} />
              </span>
              Knowing Food<span className="foundation-brand-org">.org</span>
            </Link>
            <nav
              className={menu ? "expanded" : ""}
              aria-label="Main navigation"
              id="foundation-navigation"
            >
              {nav.map(([url, label]) => (
                <Link
                  key={url}
                  onClick={() => setMenu(false)}
                  className={isActive(url) ? "current" : ""}
                  aria-current={pathname === url ? "page" : isActive(url) ? "location" : undefined}
                  href={url}
                >
                  {label}
                </Link>
              ))}
            </nav>
            <div className="mast-tools">
              {isWorkspace && <button className="status-pill" onClick={() => setAuth(true)}>
                {demo ? <FlaskConical size={14} /> : <Radio size={14} />}{" "}
                <span>
                  {demo ? (
                    <>
                      Demo<span className="wide-label"> workspace</span>
                    </>
                  ) : key ? (
                    "Connected"
                  ) : (
                    <>
                      Live<span className="wide-label"> commons</span>
                    </>
                  )}
                </span>
              </button>}
              <Link className="foundation-nav-contribute" href="/contribute">Contribute <ArrowUpRight size={15} /></Link>
              <button
                className="icon"
                aria-label="Toggle dark mode"
                onClick={() => {
                  const dark =
                    getComputedStyle(document.documentElement).colorScheme ===
                    "dark";
                  document.documentElement.dataset.theme = dark
                    ? "light"
                    : "dark";
                  localStorage.setItem("lk-theme", dark ? "light" : "dark");
                }}
              >
                <Moon size={17} />
              </button>
              <button
                className="icon mobile-toggle"
                aria-label={menu ? "Close navigation" : "Open navigation"}
                aria-expanded={menu}
                aria-controls="foundation-navigation"
                onClick={() => setMenu(!menu)}
              >
                <Menu size={20} />
              </button>
            </div>
          </div>
        </header>
        <main id="content">{children}</main>
        <footer className="foundation-footer">
          <div className="foundation-container footer-main"><div className="footer-mission"><Link href="/" className="foundation-brand"><Sprout size={27} strokeWidth={1.5} />Knowing Food</Link><p>Food knowledge,<br />for the common good.</p><span>One shared foundation.<br />Food. Recipes. Kitchens.</span></div>
            <div><h2>The commons</h2><Link href="/food">Knowing Food</Link><Link href="/recipes">Knowing Recipes</Link><Link href="/kitchens">Knowing Kitchens</Link><Link href="/search">Food index</Link></div>
            <div><h2>The foundation</h2><Link href="/about">Our purpose</Link><Link href="/transparency">Trust & transparency</Link><Link href="/contribute">Contribute knowledge</Link><Link href="/developers">For developers</Link></div>
            <div><h2>LibreKitchen</h2><Link href="/diets">Diet protocols</Link><Link href="/ops/twins/kitchen">Kitchen operations</Link><Link href="/reserve/kitchen">Reservations</Link><a href="https://spec.librekitchen.org">Interchange contracts <ArrowUpRight size={12} /></a></div>
          </div><div className="foundation-container footer-bottom"><span>© {new Date().getFullYear()} Knowing Food initiative</span><span>Data and software retain their respective licenses.</span><Link href="/transparency#organizational-status">Organizational status <ArrowUpRight size={12} /></Link></div>
        </footer>
        {auth && (
          <Modal
            title={demo ? "Demo workspace" : "Workspace access"}
            close={() => setAuth(false)}
          >
            {demo ? (
              <p>
                This workspace replays seeded LibreKitchen records. Forks,
                ratings and reservation cards are saved in this browser tab.
              </p>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  client.clear();
                  setKey(draft);
                  setDraft("");
                  setAuth(false);
                }}
              >
                <p>
                  Public recipes and protocols are open to everyone. Enter your
                  workspace key for private kitchen operations and
                  contributions.
                </p>
                <label>
                  Workspace API key
                  <input
                    type="password"
                    autoComplete="off"
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                  />
                </label>
                <button className="primary">
                  <KeyRound size={15} />{" "}
                  {draft ? "Connect workspace" : "Clear workspace key"}
                </button>
              </form>
            )}
          </Modal>
        )}
      </Context.Provider>
    </QueryClientProvider>
  );
}
export const tiers = [
  "Unreviewed",
  "Lint verified",
  "Telemetry-proven",
  "Attested",
];
export function TrustTierBadge({
  tier,
  onClick,
}: {
  tier: number;
  onClick?: () => void;
}) {
  const body = (
    <>
      <ShieldCheck size={14} />
      Tier {tier} · {tiers[tier]}
    </>
  );
  return onClick ? (
    <button className="badge trust" onClick={onClick}>
      {body}
    </button>
  ) : (
    <span className="badge trust">{body}</span>
  );
}
export function EvidenceGradeBadge({ grade }: { grade: string }) {
  return (
    <span className="badge">
      <BookOpen size={13} />
      {grade.replaceAll("_", " ")}
    </span>
  );
}
export function Allergen({ name, state }: { name: string; state: string }) {
  const Icon =
    state === "FREE_FROM"
      ? Check
      : state === "UNKNOWN"
        ? ShieldQuestion
        : TriangleAlert;
  return (
    <span
      className={
        "badge " +
        (state === "FREE_FROM"
          ? "safe"
          : state === "UNKNOWN"
            ? "neutral"
            : "warn")
      }
    >
      <Icon size={13} />
      {name.replaceAll("_", " ")} · {state.replaceAll("_", " ")}
    </span>
  );
}
export function ErrorText({ error }: { error: unknown }) {
  return error ? (
    <p role="alert" className="error">
      {error instanceof Error ? error.message : String(error)}
    </p>
  ) : null;
}
export function Crumb({ section, title }: { section: string; title?: string }) {
  return (
    <div className="crumb">
      <Link href="/recipes">Recipes</Link>
      <span>/</span>
      {section}
      {title && (
        <>
          <span>/</span>
          {title}
        </>
      )}
    </div>
  );
}
