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
  useSyncExternalStore,
  type ReactNode,
} from "react";
import {
  ArrowUpRight,
  BookOpen,
  Check,
  FlaskConical,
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
import { FoundationEmblem, DivisionIcon } from "./brand-icons";
import { LIBRARIES } from "./libraries";
import { SITE_NAME, SITE_TAGLINE, STATUS_LINE } from "@/lib/site";

function subscribeToKitchenMode(notify: () => void) {
  window.addEventListener("storage", notify);
  window.addEventListener("kitchen-mode-change", notify);
  return () => {
    window.removeEventListener("storage", notify);
    window.removeEventListener("kitchen-mode-change", notify);
  };
}
function readKitchenMode(): "home" | "commercial" {
  return localStorage.getItem("kitchen_mode") === "commercial" ? "commercial" : "home";
}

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
  const kitchenMode = useSyncExternalStore(subscribeToKitchenMode, readKitchenMode, () => "home" as const);
  const pathname = usePathname();
  const isWorkspace = /^(?:\/plating|\/pairing|\/developers|\/recipes|\/dags|\/diets|\/ops|\/reserve)(?:\/|$)/.test(pathname);
  useEffect(() => {
    const dark = localStorage.getItem("lk-theme");
    if (dark) document.documentElement.dataset.theme = dark;
  }, []);
  const isActive = (url: string) => pathname.startsWith(url) ||
    (url === "/food" && /^\/(?:search|product)(?:\/|$)/.test(pathname)) ||
    (url === "/recipes" && pathname.startsWith("/dags")) ||
    (url === "/kitchens" && /^\/(?:ops|reserve|diets)(?:\/|$)/.test(pathname));
  return (
    <QueryClientProvider client={client}>
      <Context.Provider value={{ demo, apiKey: key, kitchenMode }}>
        <header className="site-header">
          <div className="editorial-wrap header-row">
            <Link className="brand-lockup" href="/" aria-label={`${SITE_NAME} home`}>
              <FoundationEmblem /><strong>{SITE_NAME}</strong>
            </Link>
            <nav className={menu ? "site-nav expanded" : "site-nav"} aria-label="Main navigation" id="foundation-navigation">
              {LIBRARIES.map(({ id, name, question, cls }) => (
                <Link key={id} href={`/${id}`} className={cls} aria-label={name}
                  aria-current={pathname === `/${id}` ? "page" : isActive(`/${id}`) ? "location" : undefined}
                  onClick={() => setMenu(false)}>
                  <DivisionIcon id={id} size={22} /><span>{name}<small>{question}</small></span>
                </Link>
              ))}
              {[["/specs", "Specifications"], ["/myths","Myths"], ["/about", "About"], ["/developers", "Developers"]].map(([url, label]) => (
                <Link key={url} href={url} aria-current={isActive(url) ? "page" : undefined} onClick={() => setMenu(false)}>{label}</Link>
              ))}
              <Link className="btn mobile-join" href="/developers#food-access" onClick={() => setMenu(false)}>Get an API key</Link>
            </nav>
            <div className="header-tools">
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
              <Link className="btn join" href="/developers#food-access">Get an API key</Link>
              <button
                className="menu-control"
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
        {isWorkspace && <div className="editorial-wrap"><label>Kitchen mode <select value={kitchenMode} onChange={e=>{
          const value=e.target.value==="commercial"?"commercial":"home";
          localStorage.setItem("kitchen_mode", value);
          window.dispatchEvent(new Event("kitchen-mode-change"));
        }}><option value="home">Home Kitchen</option><option value="commercial">Commercial / Clinical Kitchen</option></select></label></div>}
        <main id="content">{children}</main>
        <footer className="band site-footer">
          <div className="editorial-wrap">
            <p className="t-quote max-w-[22ch]">{SITE_NAME} exists to help humanity better understand food and cooking.</p>
            <div className="mt-12 grid gap-10 border-t border-bandline pt-8 sm:grid-cols-2 lg:grid-cols-4">
              <div className="flex flex-col gap-3"><p className="eyebrow">Libraries</p>
                {LIBRARIES.map(l => <Link key={l.id} href={`/${l.id}`} className={`${l.cls} flex items-center gap-2`}><DivisionIcon id={l.id} size={20} />{l.name}</Link>)}
              </div>
              <div className="flex flex-col gap-3"><p className="eyebrow">Company</p>
                <Link href="/about">About</Link>
                <Link href="/specs">Specifications</Link>
                <Link href="/legal/data-rights">Data rights</Link>
                <Link href="/transparency">Trust and transparency</Link>
                <Link href="/plating">Plating</Link><Link href="/pairing">Pairing</Link><Link href="/references">References</Link><Link href="/developers">Developers and pricing</Link>
                <Link href="/brands">For brands</Link>
                <Link href="/contribute">Contribute</Link>
              </div>
              <div className="flex flex-col gap-3"><p className="eyebrow">Kitchen tools</p>
                <Link href="/diets">Diet protocols</Link><Link href="/ops/twins/kitchen">Kitchen operations</Link>
                <Link href="/reserve/kitchen">Reservations</Link><Link href="/specs">Interchange contracts <ArrowUpRight size={12} className="inline" /></Link>
              </div>
              <div className="flex flex-col gap-3"><p className="eyebrow">Status</p>
                <p className="t-small text-bandmute">{STATUS_LINE}</p>
                <Link href="/transparency#organizational-status">Organizational status</Link>
              </div>
            </div>
            <div className="t-mono mt-10 flex flex-wrap items-center justify-between gap-4 border-t border-bandline pt-6 text-bandmute">
              <span className="flex items-center gap-3"><FoundationEmblem size={28} />{SITE_NAME}</span>
              <span>{SITE_NAME} — {SITE_TAGLINE}</span>
              <span>Data and software retain their respective licenses.</span>
            </div>
          </div>
        </footer>
        {auth && (
          <Modal
            title={demo ? "Demo workspace" : "Workspace access"}
            close={() => setAuth(false)}
          >
            {demo ? (
              <p>
                This workspace replays separately licensed demonstration records. Forks,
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
                  Knowing.Food API key for authorized kitchen operations and
                  contributions.
                </p>
                <label>
                  Knowing.Food API key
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
      data-state={state}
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
