/**
 * Read-only SQL access for the web app. Alembic (Python) owns the schema; this file only reads.
 *
 * - DATABASE_URL=sqlite:///<path> (local dev): the SQLite file the collectors write, read with
 *   sql.js (pure WebAssembly, no native build). The file is reloaded when it changes on disk.
 * - DATABASE_URL=postgres://... (production): Neon via the `postgres` driver. On Cloudflare Workers
 *   a connection can't be reused across requests, so each query opens and closes its own.
 *
 * Queries use `?` placeholders; they're rewritten to $1, $2... for Postgres.
 */
import fs from "node:fs";
import path from "node:path";
import type { Database, SqlJsStatic } from "sql.js";

export type Row = Record<string, unknown>;

function databaseUrl(): string {
  return process.env.DATABASE_URL || "sqlite:///../receipts.db";
}

export function isPostgres(): boolean {
  return databaseUrl().startsWith("postgres");
}

// --- SQLite (sql.js) -------------------------------------------------------------------------

let sqlJs: SqlJsStatic | null = null;
// One in-flight or loaded database per file version, shared by concurrent queries.
let cached: { file: string; mtimeMs: number; db: Promise<Database> } | null = null;

export function sqlitePath(url = databaseUrl()): string {
  const raw = url.replace(/^sqlite:\/\//, "");
  // sqlite:////abs/path -> /abs/path ; sqlite:///rel/path -> rel/path (relative to web/)
  const p = raw.startsWith("//") ? raw.slice(1) : raw.replace(/^\//, "");
  // Local dev only: the database file sits outside the app, so keep it out of build tracing.
  return path.isAbsolute(p) ? p : path.resolve(/*turbopackIgnore: true*/ process.cwd(), p);
}

async function sqlJsStatic(): Promise<SqlJsStatic> {
  if (!sqlJs) {
    const init = (await import("sql.js")).default;
    const wasmDir = path.join(/*turbopackIgnore: true*/ process.cwd(), "node_modules", "sql.js", "dist");
    sqlJs = await init({ locateFile: (f: string) => path.join(wasmDir, f) });
  }
  return sqlJs;
}

function sqlite(): Promise<Database> {
  const file = sqlitePath();
  const { mtimeMs } = fs.statSync(file);
  if (cached && cached.file === file && cached.mtimeMs === mtimeMs) return cached.db;
  // The previous version is left for the garbage collector rather than closed, because a query
  // that started before the file changed may still be using it.
  const db = sqlJsStatic().then((SQL) => new SQL.Database(fs.readFileSync(file)));
  cached = { file, mtimeMs, db };
  return db;
}

// --- Postgres ----------------------------------------------------------------------------------

type PgSql = { unsafe: (q: string, params?: unknown[]) => Promise<Row[]>; end: () => Promise<void> };
let pg: PgSql | null = null;

const onWorkers = () => globalThis.navigator?.userAgent === "Cloudflare-Workers";

async function newPgClient(max: number): Promise<PgSql> {
  const postgres = (await import("postgres")).default;
  return postgres(databaseUrl(), { max, idle_timeout: 20, prepare: false }) as unknown as PgSql;
}

// shortcut: one connection per query on Workers; switch to Cloudflare Hyperdrive if Neon connection time shows up in page latency.
async function withPostgres<T>(run: (client: PgSql) => Promise<T>): Promise<T> {
  if (!onWorkers()) {
    pg ??= await newPgClient(5);
    return run(pg);
  }
  const client = await newPgClient(1);
  try {
    return await run(client);
  } finally {
    await client.end();
  }
}

export function toPg(sql: string): string {
  let n = 0;
  return sql.replace(/\?/g, () => "$" + String(++n));
}

// --- public API --------------------------------------------------------------------------------

export async function query<T extends Row = Row>(sql: string, params: unknown[] = []): Promise<T[]> {
  if (isPostgres()) {
    return (await withPostgres((c) => c.unsafe(toPg(sql), params))) as T[];
  }
  const db = await sqlite();
  const stmt = db.prepare(sql);
  try {
    stmt.bind(params as (string | number | null)[]);
    const rows: T[] = [];
    while (stmt.step()) rows.push(stmt.getAsObject() as T);
    return rows;
  } finally {
    stmt.free();
  }
}

/**
 * The one write the site does: a correction request. Postgres in production. Locally the SQLite
 * file is written back in place (fine for one developer; production uses Postgres).
 */
export async function insertCorrection(
  projectId: number | null,
  contact: string,
  message: string,
): Promise<void> {
  const now = new Date().toISOString();
  const sql =
    "INSERT INTO corrections (project_id, requester_contact, message, status, created_at) VALUES (?, ?, ?, 'open', ?)";
  if (isPostgres()) {
    await withPostgres((c) => c.unsafe(toPg(sql), [projectId, contact, message, now]));
    return;
  }
  const file = sqlitePath();
  const SQL = await sqlJsStatic();
  const db = new SQL.Database(fs.readFileSync(file));
  try {
    db.run(sql, [projectId, contact, message, now.replace("T", " ").replace("Z", "")]);
    const tmp = `${file}.tmp-${process.pid}`;
    fs.writeFileSync(tmp, Buffer.from(db.export()));
    fs.renameSync(tmp, file);
  } finally {
    db.close();
  }
}

/** JSON columns: SQLite returns text, Postgres returns parsed values. */
export function json<T>(value: unknown, fallback: T): T {
  if (value === null || value === undefined) return fallback;
  if (typeof value === "string") {
    try {
      return JSON.parse(value) as T;
    } catch {
      return fallback;
    }
  }
  return value as T;
}

/** Booleans: SQLite returns 0/1, Postgres returns true/false. null stays null (Unknown). */
export function bool(value: unknown): boolean | null {
  if (value === null || value === undefined) return null;
  return value === true || value === 1 || value === "1" || value === "t";
}

/** Timestamps are UTC. SQLite stores them without a timezone, so naive strings are read as UTC. */
export function ts(value: unknown): string | null {
  if (value === null || value === undefined || value === "") return null;
  if (value instanceof Date) return value.toISOString();
  const s = String(value).replace(" ", "T");
  const iso = /[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : `${s}Z`;
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}

export function num(value: unknown): number | null {
  if (value === null || value === undefined || value === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}
