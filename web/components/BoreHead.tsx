/** Every inner page opens like a borehole log: a wide title, the readings for what lies below, and a depth rule. */
export function BoreHead({
  title,
  lede,
  readings,
  children,
}: {
  title: React.ReactNode;
  lede?: React.ReactNode;
  readings?: [string, React.ReactNode][];
  children?: React.ReactNode;
}) {
  return (
    <header className="bore-head">
      <h1 className="page-title">{title}</h1>
      {readings && readings.length > 0 && (
        <dl className="bore-readings">
          {readings.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <div className="depth-rule" aria-hidden />
      {(lede || children) && (
        <div className="bore-foot">
          {lede && <p className="bore-lede">{lede}</p>}
          {children && <div className="bore-actions">{children}</div>}
        </div>
      )}
    </header>
  );
}
