/** A template remounts on every navigation, so each page enters with the same short fade and rise. */
export default function Template({ children }: { children: React.ReactNode }) {
  return <div className="page-enter">{children}</div>;
}
