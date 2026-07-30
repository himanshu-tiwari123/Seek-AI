import { NavLink } from "react-router-dom";

const links = [
  { to: "/", label: "Home", end: true },
  { to: "/upload", label: "Upload" },
  { to: "/library", label: "Library" },
  { to: "/search", label: "Search" },
];

export function Navbar() {
  return (
    <header className="border-b border-line/70 bg-paper/70 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-6 px-5 py-4">
        <NavLink to="/" className="group flex items-baseline gap-2">
          <span className="font-display text-2xl font-extrabold tracking-tight text-ink transition group-hover:text-teal-deep">
            SeekAI
          </span>
          <span className="hidden text-sm text-ink-soft sm:inline">semantic video search</span>
        </NavLink>
        <nav className="flex items-center gap-1 sm:gap-2">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) =>
                [
                  "rounded-md px-3 py-1.5 text-sm font-medium transition",
                  isActive
                    ? "bg-ink text-paper"
                    : "text-ink-soft hover:bg-paper-2 hover:text-ink",
                ].join(" ")
              }
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}
