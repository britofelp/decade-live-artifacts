-- Every table, in the order a run needs them. Each module creates its own section (util.schema).

-- [raw] What the bank sent, and when it was asked. ingest/sync.py
CREATE TABLE IF NOT EXISTS raw_responses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cut TEXT NOT NULL,
  sync_run INTEGER NOT NULL,
  endpoint TEXT NOT NULL,
  resource TEXT NOT NULL,
  params TEXT NOT NULL,
  fetched_seq INTEGER NOT NULL,
  http_status INTEGER NOT NULL,
  sha256 TEXT NOT NULL,
  body BLOB NOT NULL
);
CREATE TRIGGER IF NOT EXISTS raw_no_update BEFORE UPDATE ON raw_responses
  BEGIN SELECT RAISE(ABORT, 'raw_responses is append-only'); END;
CREATE TRIGGER IF NOT EXISTS raw_no_delete BEFORE DELETE ON raw_responses
  BEGIN SELECT RAISE(ABORT, 'raw_responses is append-only'); END;
CREATE TABLE IF NOT EXISTS sync_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cut TEXT NOT NULL,
  sync_run INTEGER NOT NULL,
  endpoint TEXT NOT NULL,
  resource TEXT NOT NULL,
  window_from TEXT,
  window_to TEXT,
  calls INTEGER NOT NULL,
  pages INTEGER NOT NULL,
  cap INTEGER,
  used_in_month INTEGER,
  status TEXT NOT NULL
);

-- [ledger] Made again from the raw replies on every run. ingest/ledger.py
DROP TABLE IF EXISTS ledger_entries;
DROP TABLE IF EXISTS ledger_links;
CREATE TABLE ledger_entries (
  key TEXT PRIMARY KEY, kind TEXT, label TEXT, date TEXT, month TEXT, direction TEXT, cents INTEGER,
  status TEXT, role TEXT, counted INTEGER, first_seen TEXT, matured INTEGER, replaced_by_id INTEGER,
  tx_type TEXT, descriptor TEXT, cp_id TEXT, cp_person TEXT, mcc TEXT, fx_check TEXT,
  raw_id INTEGER, bought TEXT
);
CREATE TABLE ledger_links (
  kind TEXT, from_key TEXT, to_key TEXT, day_gap INTEGER, cents_gap INTEGER
);

-- [decisions] Who decided what. Nothing here is ever changed or removed. decide/decisions.py adds the columns that came later
CREATE TABLE IF NOT EXISTS llm_calls (
  id INTEGER PRIMARY KEY AUTOINCREMENT, cut TEXT NOT NULL, tier TEXT NOT NULL, model_id TEXT NOT NULL,
  fields_sent TEXT NOT NULL, items INTEGER NOT NULL, prompt TEXT NOT NULL, reply TEXT NOT NULL, ok INTEGER NOT NULL,
  error TEXT NOT NULL, tokens_in INTEGER NOT NULL, tokens_out INTEGER NOT NULL, cost_usd REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS corrections (
  id INTEGER PRIMARY KEY AUTOINCREMENT, cut TEXT NOT NULL, kind TEXT NOT NULL, params TEXT NOT NULL, text TEXT
);
CREATE TABLE IF NOT EXISTS decisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, label TEXT NOT NULL, confidence TEXT NOT NULL,
  reason TEXT NOT NULL, evidence TEXT NOT NULL, source TEXT NOT NULL, cut TEXT NOT NULL,
  supersedes INTEGER UNIQUE, llm_call INTEGER, correction INTEGER
);
CREATE INDEX IF NOT EXISTS decisions_key ON decisions (key, id);
CREATE TABLE IF NOT EXISTS pseudonyms (
  id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, ref TEXT NOT NULL UNIQUE, n INTEGER NOT NULL, cut TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS decisions_chain BEFORE INSERT ON decisions
  WHEN NEW.supersedes IS NOT (SELECT MAX(id) FROM decisions WHERE key = NEW.key)
  BEGIN SELECT RAISE(ABORT, 'a key already decided changes only through a superseding record'); END;
CREATE TRIGGER IF NOT EXISTS decisions_user_wins BEFORE INSERT ON decisions
  WHEN NEW.source <> 'user' AND (SELECT source FROM decisions WHERE id = NEW.supersedes) = 'user'
  BEGIN SELECT RAISE(ABORT, 'only the user may supersede a user decision'); END;
CREATE TRIGGER IF NOT EXISTS llm_calls_no_update BEFORE UPDATE ON llm_calls BEGIN SELECT RAISE(ABORT, 'llm_calls is append-only'); END;
CREATE TRIGGER IF NOT EXISTS llm_calls_no_delete BEFORE DELETE ON llm_calls BEGIN SELECT RAISE(ABORT, 'llm_calls is append-only'); END;
CREATE TRIGGER IF NOT EXISTS corrections_no_update BEFORE UPDATE ON corrections BEGIN SELECT RAISE(ABORT, 'corrections is append-only'); END;
CREATE TRIGGER IF NOT EXISTS corrections_no_delete BEFORE DELETE ON corrections BEGIN SELECT RAISE(ABORT, 'corrections is append-only'); END;
CREATE TRIGGER IF NOT EXISTS decisions_no_update BEFORE UPDATE ON decisions BEGIN SELECT RAISE(ABORT, 'decisions is append-only'); END;
CREATE TRIGGER IF NOT EXISTS decisions_no_delete BEFORE DELETE ON decisions BEGIN SELECT RAISE(ABORT, 'decisions is append-only'); END;
CREATE TRIGGER IF NOT EXISTS pseudonyms_no_update BEFORE UPDATE ON pseudonyms BEGIN SELECT RAISE(ABORT, 'pseudonyms is append-only'); END;
CREATE TRIGGER IF NOT EXISTS pseudonyms_no_delete BEFORE DELETE ON pseudonyms BEGIN SELECT RAISE(ABORT, 'pseudonyms is append-only'); END;

-- [paragraphs] Report paragraphs, with the numbers they were written from. analyse/report.py
CREATE TABLE IF NOT EXISTS prose_cache (key TEXT PRIMARY KEY, section TEXT NOT NULL, model TEXT NOT NULL,
  prompt_version TEXT NOT NULL, facts TEXT NOT NULL, text TEXT NOT NULL, source TEXT NOT NULL, calls INTEGER NOT NULL,
  tokens_in INTEGER NOT NULL, tokens_out INTEGER NOT NULL, cost_usd REAL NOT NULL);
CREATE TRIGGER IF NOT EXISTS prose_cache_no_update BEFORE UPDATE ON prose_cache BEGIN SELECT RAISE(ABORT, 'prose_cache is append-only'); END;
CREATE TRIGGER IF NOT EXISTS prose_cache_no_delete BEFORE DELETE ON prose_cache BEGIN SELECT RAISE(ABORT, 'prose_cache is append-only'); END;

-- [proposals] Requests waiting for a yes or no. decide/corrections.py
CREATE TABLE IF NOT EXISTS correction_proposals (id INTEGER PRIMARY KEY, cut TEXT, text TEXT, proposal TEXT, args TEXT, status TEXT, llm_call INTEGER);

-- [chat] The conversation, in the page's copy only. chat/conversation.py
CREATE TABLE IF NOT EXISTS chat_messages (id INTEGER PRIMARY KEY, cut TEXT NOT NULL, who TEXT NOT NULL, body TEXT NOT NULL, raw TEXT, shown TEXT, proposal INTEGER, suggested INTEGER);

-- [reuse] Questions already read and answers already worded, in the page's copy only, and how often they were used again. chat/reuse.py
CREATE TABLE IF NOT EXISTS readings (id INTEGER PRIMARY KEY, cut TEXT NOT NULL, key TEXT NOT NULL, month TEXT NOT NULL, reply TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS wordings (id INTEGER PRIMARY KEY, cut TEXT NOT NULL, key TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reused (id INTEGER PRIMARY KEY, cut TEXT NOT NULL, kind TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS readings_no_update BEFORE UPDATE ON readings BEGIN SELECT RAISE(ABORT, 'readings is append-only'); END;
CREATE TRIGGER IF NOT EXISTS readings_no_delete BEFORE DELETE ON readings BEGIN SELECT RAISE(ABORT, 'readings is append-only'); END;
CREATE TRIGGER IF NOT EXISTS wordings_no_update BEFORE UPDATE ON wordings BEGIN SELECT RAISE(ABORT, 'wordings is append-only'); END;
CREATE TRIGGER IF NOT EXISTS wordings_no_delete BEFORE DELETE ON wordings BEGIN SELECT RAISE(ABORT, 'wordings is append-only'); END;
CREATE TRIGGER IF NOT EXISTS reused_no_update BEFORE UPDATE ON reused BEGIN SELECT RAISE(ABORT, 'reused is append-only'); END;
CREATE TRIGGER IF NOT EXISTS reused_no_delete BEFORE DELETE ON reused BEGIN SELECT RAISE(ABORT, 'reused is append-only'); END;
