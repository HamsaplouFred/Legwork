import Link from "next/link";

export default function NotFound() {
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-semibold">Not found</h1>
      <p className="text-muted">We don&apos;t track that page or project.</p>
      <Link href="/">Back to Discover</Link>
    </div>
  );
}
