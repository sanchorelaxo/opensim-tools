#!/usr/bin/env python3
"""
lsl-search.sh — Search the LSL knowledge base
Usage:
    lsl-search.sh "<query>" [limit]   Full-text search
    lsl-search.sh --fn "<name>"       Get function details (e.g. llRezObject)
    lsl-search.sh --event "<name>"     Get event details
    lsl-search.sh --types             List all LSL types
    lsl-search.sh --ops               List operators
    lsl-search.sh --rebuild          Re-extract and re-index
    lsl-search.sh --categories        Show category tree
"""

import subprocess, sqlite3, sys, re, os
from pathlib import Path

DB_DIR = Path.home() / ".hermes/skills/opensim/opensim-mcp"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB = DB_DIR / "lsl_knowledge.db"

LSL_GUIDE = "/media/rjodouin/extradrive1/etc/Documents/ref/software/prog/lsl/language_guide.pdf"
SL_BASICS = "/media/rjodouin/extradrive1/etc/Documents/ref/software/prog/lsl/sl-basics.pdf"

# ── DB setup ──────────────────────────────────────────────────────────────────

def get_page_count(path):
    result = subprocess.run(["pdfinfo", path], capture_output=True, text=True, errors="replace")
    for line in result.stdout.split("\n"):
        if line.startswith("Pages:"):
            return int(line.split(":")[1].strip())
    return 0

def extract_page(path, page_num):
    result = subprocess.run(
        ["pdftotext", "-layout", "-f", str(page_num), "-l", str(page_num), path, "-"],
        capture_output=True, text=True, errors="replace", timeout=10
    )
    return result.stdout

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sources (
            key TEXT PRIMARY KEY,
            label TEXT NOT NULL, author TEXT, year INTEGER,
            type TEXT, path TEXT, pages INTEGER
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS functions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT,
            syntax TEXT,
            description TEXT,
            parameters TEXT,
            returns TEXT,
            example TEXT,
            notes TEXT,
            source TEXT
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            state TEXT NOT NULL,
            parameters TEXT,
            description TEXT,
            example TEXT
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS constants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT,
            value TEXT,
            description TEXT
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_key TEXT,
            page INTEGER,
            chunk_text TEXT,
            full_text TEXT
        )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_fn_name ON functions(name)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_fn_cat ON functions(category)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_evt_name ON events(name)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_source ON chunks(source_key)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_text ON chunks(chunk_text)")
    conn.execute("INSERT OR IGNORE INTO sources VALUES ('LSLG','LSL Language Guide','Linden Lab',2003,'guide',?,0)", (LSL_GUIDE,))
    conn.execute("INSERT OR IGNORE INTO sources VALUES ('SLB','Second Life Scripting Basics','Linden Lab',0,'guide',?,0)", (SL_BASICS,))
    return conn

# ── Index functions from LSL guide Appendix A ───────────────────────────────

def parse_functions_from_pdf():
    """Parse all ll* functions from the PDF Appendix A"""
    funcs = {}
    # We'll read from our reference files and the PDF content
    return funcs

# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_search(query, limit=8):
    conn = sqlite3.connect(DB)
    q = f"%{query}%"
    rows = conn.execute("""
        SELECT 'function', name, category, description FROM functions
        WHERE name LIKE ? OR description LIKE ? OR category LIKE ?
        UNION ALL
        SELECT 'event', name, state, description FROM events
        WHERE name LIKE ? OR description LIKE ?
        UNION ALL
        SELECT 'chunk', substr(chunk_text,1,80), source_key,
               substr(full_text,1,200) FROM chunks
        WHERE chunk_text LIKE ? OR full_text LIKE ?
        LIMIT ?
    """, (q, q, q, q, q, q, q, limit)).fetchall()

    if not rows:
        print(f"No results for: {query}")
        return

    print(f"=== LSL Search: \"{query}\" ===\n")
    for r in rows:
        t = r[0]
        if t == 'function':
            print(f"[FUNCTION] {r[1]} ({r[2]})")
            if r[3]: print(f"   {r[3][:200]}")
            print()
        elif t == 'event':
            print(f"[EVENT] {r[1]} (state: {r[2]})")
            if r[3]: print(f"   {r[3][:200]}")
            print()
        elif t == 'chunk':
            print(f"[{r[2]} ref] {r[1]}")
            if r[3]: print(f"   {r[3][:200]}")
            print()

def cmd_function(name):
    conn = sqlite3.connect(DB)
    row = conn.execute("SELECT * FROM functions WHERE name=?", (name,)).fetchone()
    if not row:
        # fuzzy
        rows = conn.execute("SELECT * FROM functions WHERE name LIKE ? LIMIT 5", (f"%{name}%",)).fetchall()
        if rows:
            print(f"Did you mean:")
            for r in rows:
                print(f"  {r[1]} — {r[3] or r[4] or 'no desc'}")
        else:
            print(f"Function '{name}' not found in LSL KB.")
        return
    cols = ['id','name','category','syntax','description','parameters','returns','example','notes','source']
    print(f"=== {row[1]} ===")
    for c, v in zip(cols[1:], row[1:]):
        if v:
            print(f"{c}: {v}")
    print()

def cmd_event(name):
    conn = sqlite3.connect(DB)
    row = conn.execute("SELECT * FROM events WHERE name=?", (name,)).fetchone()
    if not row:
        rows = conn.execute("SELECT * FROM events WHERE name LIKE ? LIMIT 5", (f"%{name}%",)).fetchall()
        if rows:
            print(f"Did you mean:")
            for r in rows:
                print(f"  {r[1]} ({r[2]}) — {r[4] or 'no desc'}")
        else:
            print(f"Event '{name}' not found in LSL KB.")
        return
    print(f"=== {row[1]} (state: {row[2]}) ===")
    print(f"parameters: {row[3]}")
    print(f"description: {row[4]}")
    if row[5]:
        print(f"example:\n{row[5]}")
    print()

def cmd_types():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT DISTINCT chunk_text FROM chunks WHERE source_key='LSLG' AND chunk_text LIKE '%LSL Types%' LIMIT 1").fetchall()
    print("=== LSL Types ===")
    types = [
        ("integer", "32-bit signed integer (-2147483648 to 2147483647)"),
        ("float", "32-bit IEEE-754 single precision"),
        ("string", "UTF-8 text, max 64KB"),
        ("key", "UUID/UUID-like identifier for entities"),
        ("vector", "<x, y, z> — three floats"),
        ("rotation", "<x, y, z, s> — quaternion"),
        ("list", "Dynamic typed array"),
    ]
    for name, desc in types:
        print(f"  {name:12} — {desc}")
    print()

def cmd_ops():
    print("=== LSL Operators ===")
    print("Arithmetic: + - * / % ++ --")
    print("Assignment: = += -= *= /= %=")
    print("Comparison: == != < > <= >=")
    print("Boolean:    && || !")
    print("Bitwise:    & | ^ ~ << >>")
    print("Vector:     * (dot/hadamard) / (hadamard) += -= (component)")
    print("String:     + (concatenation)")
    print()

def cmd_rebuild():
    import shutil
    print("Rebuilding LSL knowledge base...")
    if DB.exists():
        DB.unlink()
    conn = init_db()

    # Index LSL guide PDF (full text chunks)
    total = get_page_count(LSL_GUIDE)
    conn.execute("UPDATE sources SET pages=? WHERE key='LSLG'", (total,))
    print(f"Indexing LSL Language Guide ({total} pages)...")
    for pg in range(1, total + 1):
        text = extract_page(LSL_GUIDE, pg)
        if len(text.strip()) > 50:
            conn.execute("INSERT INTO chunks (source_key,page,chunk_text,full_text) VALUES (?,?,?,?)",
                ("LSLG", pg, text[:500], text))
        if pg % 100 == 0:
            conn.commit()
            print(f"  {pg}/{total}...", flush=True)
    conn.commit()

    # Index SL basics
    total2 = get_page_count(SL_BASICS)
    conn.execute("UPDATE sources SET pages=? WHERE key='SLB'", (total2,))
    print(f"Indexing SL Scripting Basics ({total2} pages)...")
    for pg in range(1, total2 + 1):
        text = extract_page(SL_BASICS, pg)
        if len(text.strip()) > 30:
            conn.execute("INSERT INTO chunks (source_key,page,chunk_text,full_text) VALUES (?,?,?,?)",
                ("SLB", pg, text[:500], text))
    conn.commit()

    # Seed known functions/events from the reference docs
    print("  Seeding functions/events from reference docs...")
    _seed_reference_docs(conn)
    fn_cnt = conn.execute("SELECT COUNT(*) FROM functions").fetchone()[0]
    ev_cnt = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    print(f"  Seeded {fn_cnt} functions, {ev_cnt} events.")
    conn.commit()
    print(f"  After commit - functions: {conn.execute('SELECT COUNT(*) FROM functions').fetchone()[0]}")

    print("Done.")
    cmd_categories()

def _seed_reference_docs(conn):
    """Seed functions and events from the markdown reference files."""
    ref_dir = Path(__file__).parent.parent / "references"

    for md in ref_dir.glob("*.md"):
        text = md.read_text()

        # Parse two formats:
        # 1. Header format: ### llFunctionName|args|description
        # 2. Flat format: llFunction(args); Description text on same line
        for line in text.split('\n'):
            line = line.strip()
            if not line:
                continue
            # Format 1: ### llFunctionName|args|description
            if line.startswith('### ll'):
                parts = line[4:].split('|')  # remove "### " and split by |
                name = parts[0].strip()
                sig = parts[1].strip() if len(parts) > 1 else ''
                desc = parts[2].strip() if len(parts) > 2 else ''
                conn.execute("""
                    INSERT OR REPLACE INTO functions (name,category,syntax,description,source)
                    VALUES (?,?,?,?,?)""",
                    (name, '', sig, desc, md.name))
            # Format 2: llFunction(args); Description
            elif line.startswith('ll') and '(' in line:
                # Extract name (first word)
                m = re.match(r'(ll\w+)\s*\(', line)
                if m:
                    name = m.group(1)
                    # signature: from name to semicolon or end
                    semicolon_idx = line.find(';')
                    if semicolon_idx > 0:
                        sig = line[len(name):semicolon_idx+1].strip()
                        desc = line[semicolon_idx+1:].strip()
                    else:
                        # No semicolon, just signature up to closing )
                        end_parens = line.find(')', len(name))
                        if end_parens > 0:
                            sig = line[len(name):end_parens+1].strip()
                            desc = line[end_parens+1:].strip()
                        else:
                            sig = ''
                            desc = ''
                    if sig or desc:
                        conn.execute("""
                            INSERT OR REPLACE INTO functions (name,category,syntax,description,source)
                            VALUES (?,?,?,?,?)""",
                            (name, '', sig, desc, md.name))

        # Extract events: #### event_name (level-4 headers in markdown)
        for m in re.finditer(r'^#### (\w+)\s*(?:\([^)]*\))?\s*\n(.*?)(?=^#### |^## |\Z)', text, re.MULTILINE | re.DOTALL):
            name = m.group(1)
            body = m.group(2)
            if name in ['touch_start','touch','touch_end','collision_start','collision','collision_end',
                'sensor','no_sensor','timer','state_entry','state_exit','on_rez','changed',
                'attach','detach','listen','control','run_time_permissions','link_message',
                'http_response','dataserver','money','land_collision_start','land_collision','land_collision_end']:
                params_m = re.search(r'^parameters:\s*(.+)$', body, re.M | re.I)
                desc_m = re.search(r'^description:\s*(.+)$', body, re.M | re.I)
                ex_m = re.search(r'```lsl\s*\n(.*?)```', body, re.DOTALL)
                conn.execute("""
                    INSERT OR REPLACE INTO events (name,state,parameters,description,example)
                    VALUES (?,?,?,?,?)""",
                    (name, 'default',
                     params_m.group(1) if params_m else '',
                     desc_m.group(1) if desc_m else '',
                     ex_m.group(1) if ex_m else ''))

def cmd_categories():
    conn = sqlite3.connect(DB)
    print("=== LSL Knowledge Base ===\n")

    fn_cats = conn.execute("SELECT category, COUNT(*) FROM functions GROUP BY category ORDER BY category").fetchall()
    print("Functions by category:")
    for cat, cnt in fn_cats:
        print(f"  {cat or '(none)':40} {cnt}")

    evt_states = conn.execute("SELECT state, COUNT(*) FROM events GROUP BY state ORDER BY state").fetchall()
    print(f"\nEvents by state:")
    for st, cnt in evt_states:
        print(f"  {st:40} {cnt}")

    src = conn.execute("SELECT key, label, pages FROM sources").fetchall()
    print(f"\nIndexed sources:")
    for key, label, pages in src:
        chunk_count = conn.execute("SELECT COUNT(*) FROM chunks WHERE source_key=?", (key,)).fetchone()[0]
        print(f"  {key}  {label}  {pages}pp  {chunk_count} chunks")

    fn_total = conn.execute("SELECT COUNT(*) FROM functions").fetchone()[0]
    evt_total = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    print(f"\nTotal: {fn_total} functions, {evt_total} events indexed")
    print()

# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)

    cmd = args[0]

    if cmd == "--rebuild":
        cmd_rebuild()
    elif cmd == "--fn":
        cmd_function(args[1] if len(args) > 1 else "")
    elif cmd == "--event":
        cmd_event(args[1] if len(args) > 1 else "")
    elif cmd == "--types":
        cmd_types()
    elif cmd == "--ops":
        cmd_ops()
    elif cmd == "--categories":
        cmd_categories()
    else:
        query = cmd
        limit = int(args[1]) if len(args) > 1 else 8
        cmd_search(query, limit)