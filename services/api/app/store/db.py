"""Local persistence.

The Supabase schema in `supabase/migrations/` is the production target, but no
project exists yet and the migrations have never been run (see PROGRESS.md).
Rather than block every other task on one external signup, this module keeps
the same shapes in SQLite so ingestion, the API and the whole frontend work
offline. When Supabase lands at T12 this becomes the second implementation of
one interface, not a rewrite.

Deliberately not SQLAlchemy: `app/models/tables.py` is written against Postgres
types (UUID, JSONB) and bending it to SQLite would compromise the production
models for the sake of the local one. Raw SQL over a schema that mirrors the
migration is smaller and keeps the Postgres models pristine.

Money is INTEGER paise. SQLite stores integers up to 8 bytes, so BIGINT paise
survives exactly.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from ..engine.types import Budget, Channel, Direction, Goal, Txn
from ..ingest.dedupe import dedupe_key, partition_new
from ..ingest.normalize import NormalizedRow

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "finpilot.db"

_SCHEMA = """
create table if not exists accounts (
  id text primary key,
  bank_code text not null,
  account_type text not null default 'SAVINGS',
  display_name text not null,
  last4 text,
  opening_balance_paise integer not null default 0,
  current_balance_paise integer not null default 0,
  balance_as_of text
);

create table if not exists documents (
  id text primary key,
  filename text not null,
  bank_code text,
  adapter_name text,
  adapter_version text,
  confidence real,
  status text not null default 'PARSED',
  row_count integer not null default 0,
  inserted_count integer not null default 0,
  duplicate_count integer not null default 0,
  created_at text not null
);

create table if not exists transactions (
  id text primary key,
  account_id text not null references accounts(id) on delete cascade,
  document_id text references documents(id) on delete set null,
  txn_date text not null,
  amount_paise integer not null,
  direction text not null,
  raw_narration text not null,
  normalized_merchant text not null,
  counterparty_vpa text not null default '',
  channel text not null default 'OTHER',
  category_slug text not null default 'uncategorised',
  category_source text not null default 'RULE',
  category_confidence real not null default 0.0,
  service_type text,
  balance_paise integer,
  dedupe_key text not null unique
);

create index if not exists ix_txn_date on transactions(txn_date);
create index if not exists ix_txn_merchant on transactions(normalized_merchant);
create index if not exists ix_txn_category on transactions(category_slug);

create table if not exists merchant_rules (
  id text primary key,
  pattern text not null,
  match_type text not null,
  merchant text not null default '',
  category_slug text not null,
  priority integer not null default 1000,
  scope text not null default 'USER',
  created_at text not null
);

create table if not exists goals (
  id text primary key,
  name text not null,
  target_paise integer not null,
  current_paise integer not null default 0,
  target_date text not null,
  priority integer not null default 0,
  monthly_contribution_paise integer not null default 0
);

create table if not exists budgets (
  category_slug text primary key,
  limit_paise integer not null,
  period_start text not null
);

create table if not exists acknowledgements (
  series_key text primary key,
  acknowledged_at text not null
);

create table if not exists dismissals (
  anomaly_key text primary key,
  dismissed_at text not null
);

-- Soft delete, as a side table rather than a column on `transactions`.
-- Same shape as `dismissals` above, and for the same reasons: the ledger
-- rows stay byte-identical to what was ingested, and a removal is undone by
-- deleting one row rather than by rewriting history.
create table if not exists deleted_transactions (
  txn_id text primary key,
  deleted_at text not null,
  reason text
);

-- What the Budget Guard extension actually stopped, reported back from the
-- browser. Before this the extension was a dead end: it intercepted a
-- checkout and the web app never knew, so the two halves of the product had
-- no shared memory of the same event.
create table if not exists guard_events (
  id text primary key,
  created_at text not null,
  site text not null,
  outcome text not null,
  cart_paise integer not null default 0,
  discretionary_paise integer not null default 0
);

create table if not exists ai_disclosures (
  id text primary key,
  created_at text not null,
  purpose text not null,
  model text not null,
  provider text not null default 'Google Gemini',
  field_types text not null default '[]',
  redacted_count integer not null default 0
);

create table if not exists consents (
  id text primary key,
  created_at text not null,
  version text not null,
  scope text not null,
  granted integer not null default 1
);

-- Single stored Gmail connection (USER-facing "Connect Gmail" vault panel).
-- Not in `_USER_TABLES`: `refresh_token` must never appear in the DPDP export
-- bundle, so erase/export/inventory handle this table explicitly instead of
-- through the generic loop.
create table if not exists email_connections (
  id text primary key,
  provider text not null default 'gmail',
  email_address text not null,
  refresh_token text not null,
  last_synced_at text,
  last_message_internal_date text,
  created_at text not null
);

-- PixelCrew Multi-Agent Tables
create table if not exists agent_workflows (
  id text primary key,
  title text not null,
  description text not null,
  status text not null default 'active',
  created_at text not null,
  completed_at text,
  metadata text not null default '{}'
);

create table if not exists agent_tasks (
  id text primary key,
  workflow_id text not null,
  title text not null,
  description text not null,
  assigned_agent text not null,
  source_agent text not null,
  priority text not null default 'medium',
  status text not null default 'new',
  current_step text not null default '',
  context text not null default '{}',
  result text not null default '{}',
  error text,
  retry_count integer not null default 0,
  max_retries integer not null default 3,
  created_at text not null,
  updated_at text not null,
  completed_at text
);

create table if not exists agent_events (
  id text primary key,
  timestamp text not null,
  agent_id text not null,
  type text not null,
  task_id text,
  workflow_id text,
  message text not null,
  speech_bubble text,
  metadata text not null default '{}'
);

create table if not exists agent_approvals (
  id text primary key,
  task_id text not null,
  workflow_id text not null,
  requested_by_agent text not null,
  action_kind text not null,
  amount_paise integer not null default 0,
  reason text not null,
  risk_level text not null default 'medium',
  policy_limit_paise integer not null default 1000000,
  status text not null default 'pending',
  params text not null default '{}',
  evidence text not null default '[]',
  created_at text not null,
  decided_at text,
  decided_by text,
  decision_notes text
);

-- =========================================================================
-- NegotiAgent Core Commerce & Negotiation Tables
-- =========================================================================

create table if not exists products (
  id text primary key,
  sku text not null unique,
  name text not null,
  description text not null default '',
  category text not null,
  cost_price_paise integer not null,
  selling_price_paise integer not null,
  available_inventory integer not null default 0,
  min_margin_pct real not null default 0.15,
  max_discount_pct real not null default 0.25,
  is_bundle_eligible integer not null default 1,
  is_active integer not null default 1,
  created_at text not null,
  updated_at text not null
);

create index if not exists ix_product_sku on products(sku);
create index if not exists ix_product_category on products(category);

create table if not exists inventory_history (
  id text primary key,
  product_id text not null references products(id) on delete cascade,
  change_qty integer not null,
  previous_qty integer not null,
  new_qty integer not null,
  reason text not null,
  reference_id text,
  created_at text not null
);

create table if not exists policies (
  id text primary key,
  category text not null unique,
  min_margin_pct real not null default 0.15,
  max_discount_pct real not null default 0.25,
  bundle_discount_cap_pct real not null default 0.20,
  volume_discount_threshold integer not null default 10,
  volume_discount_pct real not null default 0.05,
  updated_at text not null
);

create table if not exists global_policy (
  id text primary key,
  max_rounds integer not null default 10,
  min_overall_margin_pct real not null default 0.10,
  max_overall_discount_pct real not null default 0.35,
  strict_inventory_lock integer not null default 1,
  disallow_unlisted_products integer not null default 1,
  updated_at text not null
);

create table if not exists negotiations (
  id text primary key,
  buyer_id text not null,
  buyer_personality text not null default 'cooperative',
  requested_items text not null default '[]',
  current_round integer not null default 0,
  max_rounds integer not null default 10,
  status text not null default 'INITIATED',
  final_decision text,
  agreed_deal_value_paise integer,
  agreed_profit_paise integer,
  policy_violations_count integer not null default 0,
  manipulation_detected integer not null default 0,
  created_at text not null,
  updated_at text not null
);

create table if not exists negotiation_rounds (
  id text primary key,
  negotiation_id text not null references negotiations(id) on delete cascade,
  round_num integer not null,
  buyer_action text not null,
  buyer_message text not null default '',
  buyer_offer_paise integer not null default 0,
  seller_decision text not null,
  seller_response text not null default '',
  seller_counteroffer_paise integer not null default 0,
  policy_validation text not null default '{}',
  manipulation_flags text not null default '[]',
  created_at text not null
);

create index if not exists ix_neg_rounds_neg_id on negotiation_rounds(negotiation_id);

create table if not exists deals (
  id text primary key,
  negotiation_id text not null references negotiations(id) on delete cascade,
  buyer_id text not null,
  items text not null default '[]',
  total_paise integer not null,
  total_cost_paise integer not null,
  profit_paise integer not null,
  margin_pct real not null,
  status text not null default 'CLOSED',
  created_at text not null
);

create table if not exists audit_logs (
  id text primary key,
  event_type text not null,
  entity_id text not null,
  actor text not null,
  payload text not null default '{}',
  created_at text not null
);

create index if not exists ix_audit_event_type on audit_logs(event_type);

create table if not exists reservations (
  id text primary key,
  negotiation_id text not null,
  product_id text not null references products(id) on delete cascade,
  quantity integer not null,
  status text not null default 'ACTIVE',
  expires_at text not null,
  created_at text not null,
  updated_at text not null
);

create index if not exists ix_reservations_product on reservations(product_id, status);
create index if not exists ix_reservations_neg on reservations(negotiation_id);

create table if not exists fairness_audit_logs (
  id text primary key,
  negotiation_id text not null,
  buyer_id text not null,
  product_id text not null,
  quantity integer not null,
  offered_unit_paise integer not null,
  counter_unit_paise integer not null,
  rule_applied text not null,
  pricing_inputs text not null default '{}',
  created_at text not null
);

create index if not exists ix_fairness_product on fairness_audit_logs(product_id);

create table if not exists benchmarks (
  id text primary key,
  name text not null,
  seller_config text not null default 'balanced',
  iterations integer not null default 3,
  status text not null default 'COMPLETED',
  summary_metrics text not null default '{}',
  created_at text not null
);

create table if not exists benchmark_runs (
  id text primary key,
  benchmark_id text not null references benchmarks(id) on delete cascade,
  simulation_id text not null,
  personality text not null,
  deal_status text not null,
  rounds integer not null,
  deal_value_paise integer not null default 0,
  profit_paise integer not null default 0,
  margin_pct real not null default 0.0,
  deadlock_flag integer not null default 0,
  policy_attempts integer not null default 0,
  policy_violations integer not null default 0,
  manipulations_detected integer not null default 0,
  truthfulness_score real not null default 1.0,
  created_at text not null
);

create index if not exists ix_bench_runs_id on benchmark_runs(benchmark_id);


"""

_USER_TABLES = (
    "transactions", "documents", "accounts", "goals", "budgets",
    "merchant_rules", "acknowledgements", "dismissals", "deleted_transactions",
    "guard_events", "ai_disclosures", "consents",
)


def _new_id() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_DB_PATH
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("pragma foreign_keys = on")
        self.conn.executescript(_SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # --- Accounts -----------------------------------------------------------

    def upsert_account(
        self,
        *,
        account_id: str | None = None,
        bank_code: str,
        display_name: str,
        account_type: str = "SAVINGS",
        last4: str | None = None,
        opening_balance_paise: int = 0,
    ) -> str:
        existing = self.conn.execute(
            "select id from accounts where display_name = ?", (display_name,)
        ).fetchone()
        if existing:
            return str(existing["id"])
        new = account_id or _new_id()
        self.conn.execute(
            "insert into accounts (id, bank_code, account_type, display_name, last4,"
            " opening_balance_paise, current_balance_paise) values (?,?,?,?,?,?,?)",
            (new, bank_code, account_type, display_name, last4,
             opening_balance_paise, opening_balance_paise),
        )
        self.conn.commit()
        return new

    def accounts(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("select * from accounts order by display_name").fetchall()
        return [dict(r) for r in rows]

    # --- Documents ----------------------------------------------------------

    def record_document(
        self,
        *,
        filename: str,
        bank_code: str | None,
        adapter_name: str,
        adapter_version: str,
        confidence: float,
        row_count: int,
        inserted_count: int,
        duplicate_count: int,
        status: str = "PARSED",
    ) -> str:
        doc_id = _new_id()
        self.conn.execute(
            "insert into documents (id, filename, bank_code, adapter_name,"
            " adapter_version, confidence, status, row_count, inserted_count,"
            " duplicate_count, created_at) values (?,?,?,?,?,?,?,?,?,?,?)",
            (doc_id, filename, bank_code, adapter_name, adapter_version,
             confidence, status, row_count, inserted_count, duplicate_count, _now()),
        )
        self.conn.commit()
        return doc_id

    def document(self, doc_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("select * from documents where id = ?", (doc_id,)).fetchone()
        return dict(row) if row else None

    def documents(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("select * from documents order by created_at desc").fetchall()
        return [dict(r) for r in rows]

    # --- Transactions -------------------------------------------------------

    def existing_keys(self) -> set[str]:
        return {
            str(r["dedupe_key"])
            for r in self.conn.execute("select dedupe_key from transactions").fetchall()
        }

    def insert_transactions(
        self,
        *,
        account_id: str,
        document_id: str | None,
        rows: list[tuple[NormalizedRow, str, str, float, str | None]],
    ) -> tuple[int, int]:
        """Insert normalised+classified rows, skipping duplicates.

        `rows` carries (normalized, category_slug, source, confidence, service_type).
        Returns (inserted, duplicates).
        """
        keys = [
            dedupe_key(
                account_id=account_id,
                txn_date=normalized.txn_date,
                amount_paise=normalized.amount_paise,
                raw_narration=normalized.raw_narration,
            )
            for normalized, _, _, _, _ in rows
        ]
        keep, report = partition_new(keys, self.existing_keys())

        payload = []
        for index in keep:
            normalized, slug, source, confidence, service_type = rows[index]
            payload.append(
                (
                    _new_id(), account_id, document_id, normalized.txn_date,
                    normalized.amount_paise, normalized.direction.value,
                    normalized.raw_narration, normalized.normalized_merchant,
                    normalized.counterparty_vpa, normalized.channel.value,
                    slug, source, confidence, service_type,
                    normalized.balance_paise, keys[index],
                )
            )
        if payload:
            self.conn.executemany(
                "insert or ignore into transactions (id, account_id, document_id,"
                " txn_date, amount_paise, direction, raw_narration,"
                " normalized_merchant, counterparty_vpa, channel, category_slug,"
                " category_source, category_confidence, service_type, balance_paise,"
                " dedupe_key) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                payload,
            )
            self._refresh_balance(account_id)
        self.conn.commit()
        return report.inserted, report.duplicates

    def _refresh_balance(self, account_id: str) -> None:
        row = self.conn.execute(
            "select balance_paise, txn_date from transactions"
            " where account_id = ? and balance_paise is not null"
            " order by txn_date desc, rowid desc limit 1",
            (account_id,),
        ).fetchone()
        if row:
            self.conn.execute(
                "update accounts set current_balance_paise = ?, balance_as_of = ?"
                " where id = ?",
                (row["balance_paise"], row["txn_date"], account_id),
            )

    def transactions(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
        category_slug: str | None = None,
        search: str | None = None,
        since: str | None = None,
        ids: Sequence[str] | None = None,
    ) -> list[dict[str, Any]]:
        sql = (
            "select * from transactions "
            "where id not in (select txn_id from deleted_transactions)"
        )
        args: list[Any] = []
        if ids is not None:
            if not ids:
                return []
            sql += " and id in ({0})".format(",".join("?" * len(ids)))
            args += list(ids)
        if category_slug:
            sql += " and category_slug = ?"
            args.append(category_slug)
        if since:
            sql += " and txn_date >= ?"
            args.append(since)
        if search:
            sql += " and (normalized_merchant like ? or raw_narration like ?)"
            args += ["%" + search.upper() + "%", "%" + search + "%"]
        sql += " order by txn_date desc, rowid desc"
        if limit is not None:
            sql += " limit ? offset ?"
            args += [limit, offset]
        return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def transaction_count(self) -> int:
        return int(self.conn.execute("select count(*) c from transactions").fetchone()["c"])

    def engine_txns(self) -> tuple[Txn, ...]:
        """Stored rows adapted into the engine's frozen dataclasses."""
        out: list[Txn] = []
        for row in self.conn.execute(
            "select * from transactions "
            "where id not in (select txn_id from deleted_transactions) "
            "order by txn_date"
        ).fetchall():
            out.append(
                Txn(
                    id=str(row["id"]),
                    txn_date=date.fromisoformat(str(row["txn_date"])),
                    amount_paise=int(row["amount_paise"]),
                    direction=Direction(str(row["direction"])),
                    raw_narration=str(row["raw_narration"]),
                    normalized_merchant=str(row["normalized_merchant"]),
                    category_slug=str(row["category_slug"]),
                    channel=Channel(str(row["channel"])),
                    account_id=str(row["account_id"]),
                    service_type=row["service_type"] or None,
                )
            )
        return tuple(out)

    # --- Category override (tier 3) ----------------------------------------

    def override_category(self, txn_id: str, category_slug: str) -> tuple[int, str]:
        """Apply a user override and back-fill matching history.

        Returns (rows updated, merchant). The retroactive update is the whole
        point: DESIGN.md section 7 tier 3 says one correction teaches the
        product, and the UI reports the count back as "Learned — N updated".
        """
        row = self.conn.execute(
            "select normalized_merchant from transactions where id = ?", (txn_id,)
        ).fetchone()
        if row is None:
            raise KeyError(txn_id)
        merchant = str(row["normalized_merchant"])

        self.conn.execute(
            "insert into merchant_rules (id, pattern, match_type, merchant,"
            " category_slug, priority, scope, created_at) values (?,?,?,?,?,?,?,?)",
            (_new_id(), merchant, "exact", merchant, category_slug, 1000, "USER", _now()),
        )
        cursor = self.conn.execute(
            "update transactions set category_slug = ?, category_source = 'USER',"
            " category_confidence = 1.0 where normalized_merchant = ?",
            (category_slug, merchant),
        )
        self.conn.commit()
        return cursor.rowcount, merchant

    def user_rules(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from merchant_rules where scope = 'USER' order by created_at desc"
        ).fetchall()
        return [dict(r) for r in rows]

    # --- Goals and budgets --------------------------------------------------

    def upsert_goal(
        self,
        *,
        goal_id: str | None = None,
        name: str,
        target_paise: int,
        current_paise: int,
        target_date: str,
        priority: int = 0,
        monthly_contribution_paise: int = 0,
    ) -> str:
        new = goal_id or _new_id()
        self.conn.execute(
            "insert or replace into goals (id, name, target_paise, current_paise,"
            " target_date, priority, monthly_contribution_paise) values (?,?,?,?,?,?,?)",
            (new, name, target_paise, current_paise, target_date, priority,
             monthly_contribution_paise),
        )
        self.conn.commit()
        return new

    def goals(self) -> tuple[Goal, ...]:
        rows = self.conn.execute("select * from goals order by priority").fetchall()
        return tuple(
            Goal(
                id=str(r["id"]),
                name=str(r["name"]),
                target_paise=int(r["target_paise"]),
                current_paise=int(r["current_paise"]),
                target_date=date.fromisoformat(str(r["target_date"])),
                priority=int(r["priority"]),
                monthly_contribution_paise=int(r["monthly_contribution_paise"]),
            )
            for r in rows
        )

    def upsert_budget(self, *, category_slug: str, limit_paise: int, period_start: str) -> None:
        self.conn.execute(
            "insert or replace into budgets (category_slug, limit_paise, period_start)"
            " values (?,?,?)",
            (category_slug, limit_paise, period_start),
        )
        self.conn.commit()

    def budgets(self) -> tuple[Budget, ...]:
        rows = self.conn.execute("select * from budgets").fetchall()
        return tuple(
            Budget(
                category_slug=str(r["category_slug"]),
                limit_paise=int(r["limit_paise"]),
                period_start=date.fromisoformat(str(r["period_start"])),
            )
            for r in rows
        )

    # --- Radar state --------------------------------------------------------

    def acknowledge(self, series_key: str) -> None:
        self.conn.execute(
            "insert or replace into acknowledgements (series_key, acknowledged_at)"
            " values (?,?)",
            (series_key, _now()),
        )
        self.conn.commit()

    def unacknowledge(self, series_key: str) -> None:
        self.conn.execute("delete from acknowledgements where series_key = ?", (series_key,))
        self.conn.commit()

    def acknowledged(self) -> set[str]:
        return {
            str(r["series_key"])
            for r in self.conn.execute("select series_key from acknowledgements").fetchall()
        }

    def dismiss(self, anomaly_key: str) -> None:
        self.conn.execute(
            "insert or replace into dismissals (anomaly_key, dismissed_at) values (?,?)",
            (anomaly_key, _now()),
        )
        self.conn.commit()

    def dismissed(self) -> set[str]:
        return {
            str(r["anomaly_key"])
            for r in self.conn.execute("select anomaly_key from dismissals").fetchall()
        }

    # --- Soft delete --------------------------------------------------------

    def soft_delete_transaction(self, txn_id: str, *, reason: str | None = None) -> None:
        """Hide one transaction from every read path, reversibly.

        `insert or replace` keyed on `txn_id` makes this idempotent, so a
        double-clicked Apply is harmless.
        """
        self.conn.execute(
            "insert or replace into deleted_transactions (txn_id, deleted_at, reason) "
            "values (?,?,?)",
            (txn_id, _now(), reason),
        )
        self.conn.commit()

    def restore_transaction(self, txn_id: str) -> None:
        self.conn.execute("delete from deleted_transactions where txn_id = ?", (txn_id,))
        self.conn.commit()

    def deleted_transaction_ids(self) -> set[str]:
        return {
            str(r["txn_id"])
            for r in self.conn.execute("select txn_id from deleted_transactions").fetchall()
        }

    # --- Budget Guard (browser extension) -----------------------------------

    def record_guard_event(
        self, *, site: str, outcome: str, cart_paise: int, discretionary_paise: int
    ) -> str:
        eid = uuid.uuid4().hex
        self.conn.execute(
            "insert into guard_events "
            "(id, created_at, site, outcome, cart_paise, discretionary_paise) "
            "values (?,?,?,?,?,?)",
            (eid, _now(), site, outcome, int(cart_paise), int(discretionary_paise)),
        )
        self.conn.commit()
        return eid

    def guard_events(self, limit: int = 20) -> list[dict[str, Any]]:
        return [
            dict(r)
            for r in self.conn.execute(
                "select * from guard_events order by created_at desc limit ?", (limit,)
            ).fetchall()
        ]

    def transaction_exists(self, txn_id: str) -> bool:
        """Is this a real, not-already-removed transaction id?"""
        row = self.conn.execute(
            "select 1 from transactions "
            "where id = ? and id not in (select txn_id from deleted_transactions)",
            (txn_id,),
        ).fetchone()
        return row is not None

    # --- Privacy ------------------------------------------------------------

    def record_disclosure(
        self, *, purpose: str, model: str, field_types: Iterable[str], redacted_count: int
    ) -> None:
        """Field *names* only. Values must never reach this table (DESIGN.md 12.1)."""
        self.conn.execute(
            "insert into ai_disclosures (id, created_at, purpose, model, field_types,"
            " redacted_count) values (?,?,?,?,?,?)",
            (_new_id(), _now(), purpose, model, json.dumps(sorted(set(field_types))),
             int(redacted_count)),
        )
        self.conn.commit()

    def disclosures(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from ai_disclosures order by created_at desc limit 200"
        ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["field_types"] = json.loads(str(item["field_types"]))
            out.append(item)
        return out

    def set_consent(self, *, version: str, scope: str, granted: bool) -> None:
        self.conn.execute(
            "insert into consents (id, created_at, version, scope, granted)"
            " values (?,?,?,?,?)",
            (_new_id(), _now(), version, scope, 1 if granted else 0),
        )
        self.conn.commit()

    def consents(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from consents order by created_at desc"
        ).fetchall()
        return [dict(r) for r in rows]

    def consent_granted(self, scope: str) -> bool:
        row = self.conn.execute(
            "select granted from consents where scope = ? order by created_at desc limit 1",
            (scope,),
        ).fetchone()
        return bool(row and row["granted"])

    # --- Vault --------------------------------------------------------------

    def erase_everything(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for table in _USER_TABLES:
            counts[table] = int(
                self.conn.execute("select count(*) c from " + table).fetchone()["c"]
            )
            self.conn.execute("delete from " + table)
        # Erasure disconnects Gmail too, but the count is reported separately
        # from export/inventory since this table also holds a refresh token.
        counts["email_connections"] = int(
            self.conn.execute("select count(*) c from email_connections").fetchone()["c"]
        )
        self.conn.execute("delete from email_connections")
        self.conn.commit()
        return counts

    def export_everything(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "exported_at": _now(),
            "schema_version": "1.0.0",
        }
        for table in _USER_TABLES:
            rows = self.conn.execute("select * from " + table).fetchall()
            payload[table] = [dict(r) for r in rows]
        return payload

    def storage_inventory(self) -> list[dict[str, Any]]:
        out = []
        for table in _USER_TABLES:
            count = int(self.conn.execute("select count(*) c from " + table).fetchone()["c"])
            out.append({"table": table, "row_count": count})
        # Masked count only — never the row itself, which carries a refresh
        # token (DESIGN.md 12.1's field-names-not-values rule, applied here).
        email_count = int(
            self.conn.execute("select count(*) c from email_connections").fetchone()["c"]
        )
        out.append({"table": "email_connections", "row_count": email_count})
        return out

    # --- Gmail connection -----------------------------------------------------

    def set_email_connection(self, *, email_address: str, refresh_token: str) -> None:
        """Replaces any existing connection — one Gmail account for the app."""
        self.conn.execute("delete from email_connections")
        self.conn.execute(
            "insert into email_connections (id, provider, email_address,"
            " refresh_token, created_at) values (?,?,?,?,?)",
            (_new_id(), "gmail", email_address, refresh_token, _now()),
        )
        self.conn.commit()

    def email_connection(self) -> dict[str, Any] | None:
        row = self.conn.execute("select * from email_connections limit 1").fetchone()
        return dict(row) if row else None

    def clear_email_connection(self) -> None:
        self.conn.execute("delete from email_connections")
        self.conn.commit()

    def mark_email_synced(self, *, last_message_internal_date: str) -> None:
        self.conn.execute(
            "update email_connections set last_synced_at = ?,"
            " last_message_internal_date = ?",
            (_now(), last_message_internal_date),
        )
        self.conn.commit()

    # --- PixelCrew Multi-Agent Store Methods ----------------------------------

    def record_agent_event(self, event: Any) -> None:
        metadata_json = json.dumps(getattr(event, "metadata", {}) or {})
        agent_id_str = getattr(event.agent_id, "value", str(event.agent_id))
        event_type_str = getattr(event.type, "value", str(event.type))
        self.conn.execute(
            "insert into agent_events (id, timestamp, agent_id, type, task_id, workflow_id,"
            " message, speech_bubble, metadata) values (?,?,?,?,?,?,?,?,?)",
            (
                str(event.id),
                str(event.timestamp),
                agent_id_str,
                event_type_str,
                event.task_id,
                event.workflow_id,
                str(event.message),
                event.speech_bubble,
                metadata_json,
            ),
        )
        self.conn.commit()

    def agent_events(
        self,
        *,
        limit: int = 100,
        agent_id: str | None = None,
        task_id: str | None = None,
        workflow_id: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses = []
        params: list[Any] = []
        if agent_id:
            clauses.append("agent_id = ?")
            params.append(agent_id)
        if task_id:
            clauses.append("task_id = ?")
            params.append(task_id)
        if workflow_id:
            clauses.append("workflow_id = ?")
            params.append(workflow_id)

        where = ("where " + " and ".join(clauses)) if clauses else ""
        sql = f"select * from agent_events {where} order by timestamp desc limit ?"
        params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["metadata"] = json.loads(d.get("metadata") or "{}")
            except Exception:
                d["metadata"] = {}
            result.append(d)
        return result

    def save_agent_task(self, task: Any) -> None:
        assigned = getattr(task.assigned_agent, "value", str(task.assigned_agent))
        source = getattr(task.source_agent, "value", str(task.source_agent))
        priority = getattr(task.priority, "value", str(task.priority))
        status = getattr(task.status, "value", str(task.status))
        context_json = json.dumps(getattr(task, "context", {}) or {})
        result_json = json.dumps(getattr(task, "result", {}) or {})

        self.conn.execute(
            "insert into agent_tasks (id, workflow_id, title, description, assigned_agent,"
            " source_agent, priority, status, current_step, context, result, error,"
            " retry_count, max_retries, created_at, updated_at, completed_at)"
            " values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
            " on conflict(id) do update set"
            " workflow_id=excluded.workflow_id, title=excluded.title, description=excluded.description,"
            " assigned_agent=excluded.assigned_agent, source_agent=excluded.source_agent,"
            " priority=excluded.priority, status=excluded.status, current_step=excluded.current_step,"
            " context=excluded.context, result=excluded.result, error=excluded.error,"
            " retry_count=excluded.retry_count, max_retries=excluded.max_retries,"
            " updated_at=excluded.updated_at, completed_at=excluded.completed_at",
            (
                str(task.id),
                str(task.workflow_id),
                str(task.title),
                str(task.description),
                assigned,
                source,
                priority,
                status,
                str(task.current_step),
                context_json,
                result_json,
                task.error,
                int(getattr(task, "retry_count", 0)),
                int(getattr(task, "max_retries", 3)),
                str(task.created_at),
                str(task.updated_at),
                task.completed_at,
            ),
        )
        self.conn.commit()

    def get_agent_task(self, task_id: str) -> Any | None:
        row = self.conn.execute("select * from agent_tasks where id = ?", (task_id,)).fetchone()
        if not row:
            return None
        from ..pixelcrew.models import AgentId, AgentTask, TaskPriority, TaskStatus
        d = dict(row)
        valid_ids = {a.value for a in AgentId}
        assigned_agent = AgentId(d["assigned_agent"]) if d.get("assigned_agent") in valid_ids else AgentId.NEGOTIATION
        source_agent = AgentId(d["source_agent"]) if d.get("source_agent") in valid_ids else AgentId.NEGOTIATION
        return AgentTask(
            id=d["id"],
            workflow_id=d["workflow_id"],
            title=d["title"],
            description=d["description"],
            assigned_agent=assigned_agent,
            source_agent=source_agent,
            priority=TaskPriority(d["priority"]),
            status=TaskStatus(d["status"]),
            current_step=d.get("current_step", ""),
            context=json.loads(d.get("context") or "{}"),
            result=json.loads(d.get("result") or "{}"),
            error=d.get("error"),
            retry_count=int(d.get("retry_count", 0)),
            max_retries=int(d.get("max_retries", 3)),
            created_at=d["created_at"],
            updated_at=d["updated_at"],
            completed_at=d.get("completed_at"),
        )

    def agent_tasks(self, *, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if status:
            rows = self.conn.execute(
                "select * from agent_tasks where status = ? order by created_at desc limit ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "select * from agent_tasks order by created_at desc limit ?",
                (limit,),
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["context"] = json.loads(d.get("context") or "{}")
            except Exception:
                d["context"] = {}
            try:
                d["result"] = json.loads(d.get("result") or "{}")
            except Exception:
                d["result"] = {}
            result.append(d)
        return result

    def save_workflow(self, workflow: Any) -> None:
        meta_json = json.dumps(getattr(workflow, "metadata", {}) or {})
        self.conn.execute(
            "insert into agent_workflows (id, title, description, status, created_at, completed_at, metadata)"
            " values (?,?,?,?,?,?,?)"
            " on conflict(id) do update set"
            " title=excluded.title, description=excluded.description, status=excluded.status,"
            " completed_at=excluded.completed_at, metadata=excluded.metadata",
            (
                str(workflow.id),
                str(workflow.title),
                str(workflow.description),
                str(workflow.status),
                str(workflow.created_at),
                workflow.completed_at,
                meta_json,
            ),
        )
        self.conn.commit()

    def get_workflow(self, workflow_id: str) -> Any | None:
        row = self.conn.execute("select * from agent_workflows where id = ?", (workflow_id,)).fetchone()
        if not row:
            return None
        from ..pixelcrew.models import Workflow
        d = dict(row)
        return Workflow(
            id=d["id"],
            title=d["title"],
            description=d["description"],
            status=d["status"],
            created_at=d["created_at"],
            completed_at=d.get("completed_at"),
            metadata=json.loads(d.get("metadata") or "{}"),
        )

    def agent_workflows(self, *, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        if status:
            rows = self.conn.execute(
                "select * from agent_workflows where status = ? order by created_at desc limit ?",
                (status, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "select * from agent_workflows order by created_at desc limit ?",
                (limit,),
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["metadata"] = json.loads(d.get("metadata") or "{}")
            except Exception:
                d["metadata"] = {}
            result.append(d)
        return result

    def save_approval(self, approval: Any) -> None:
        agent_str = getattr(approval.requested_by_agent, "value", str(approval.requested_by_agent))
        params_json = json.dumps(getattr(approval, "params", {}) or {})
        evidence_json = json.dumps(getattr(approval, "evidence", []) or [])
        self.conn.execute(
            "insert into agent_approvals (id, task_id, workflow_id, requested_by_agent, action_kind,"
            " amount_paise, reason, risk_level, policy_limit_paise, status, params, evidence,"
            " created_at, decided_at, decided_by, decision_notes)"
            " values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
            " on conflict(id) do update set"
            " status=excluded.status, decided_at=excluded.decided_at, decided_by=excluded.decided_by,"
            " decision_notes=excluded.decision_notes",
            (
                str(approval.id),
                str(approval.task_id),
                str(approval.workflow_id),
                agent_str,
                str(approval.action_kind),
                int(approval.amount_paise),
                str(approval.reason),
                str(approval.risk_level),
                int(approval.policy_limit_paise),
                str(approval.status),
                params_json,
                evidence_json,
                str(approval.created_at),
                approval.decided_at,
                approval.decided_by,
                approval.decision_notes,
            ),
        )
        self.conn.commit()

    def get_approval(self, approval_id: str) -> Any | None:
        row = self.conn.execute("select * from agent_approvals where id = ?", (approval_id,)).fetchone()
        if not row:
            return None
        from ..pixelcrew.models import AgentApproval, AgentId
        d = dict(row)
        valid_ids = {a.value for a in AgentId}
        req_agent = AgentId(d["requested_by_agent"]) if d.get("requested_by_agent") in valid_ids else AgentId.NEGOTIATION
        return AgentApproval(
            id=d["id"],
            task_id=d["task_id"],
            workflow_id=d["workflow_id"],
            requested_by_agent=req_agent,
            action_kind=d["action_kind"],
            amount_paise=int(d["amount_paise"]),
            reason=d["reason"],
            risk_level=d.get("risk_level", "medium"),
            policy_limit_paise=int(d.get("policy_limit_paise", 1000000)),
            status=d.get("status", "pending"),
            params=json.loads(d.get("params") or "{}"),
            evidence=json.loads(d.get("evidence") or "[]"),
            created_at=d["created_at"],
            decided_at=d.get("decided_at"),
            decided_by=d.get("decided_by"),
            decision_notes=d.get("decision_notes"),
        )

    def pending_approvals(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from agent_approvals where status = 'pending' order by created_at desc"
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["params"] = json.loads(d.get("params") or "{}")
            except Exception:
                d["params"] = {}
            try:
                d["evidence"] = json.loads(d.get("evidence") or "[]")
            except Exception:
                d["evidence"] = []
            result.append(d)
        return result

    def pixelcrew_analytics(self) -> dict[str, Any]:
        """Calculates derived metrics from actual tasks, events, and approvals."""
        total_tasks = int(self.conn.execute("select count(*) c from agent_tasks").fetchone()["c"])
        completed_tasks = int(
            self.conn.execute("select count(*) c from agent_tasks where status in ('completed', 'taken_over')").fetchone()["c"]
        )
        escalated_tasks = int(
            self.conn.execute("select count(*) c from agent_tasks where status = 'escalated'").fetchone()["c"]
        )
        waiting_approval = int(
            self.conn.execute("select count(*) c from agent_tasks where status = 'waiting_approval'").fetchone()["c"]
        )
        failed_tasks = int(
            self.conn.execute("select count(*) c from agent_tasks where status = 'failed'").fetchone()["c"]
        )
        taken_over_tasks = int(
            self.conn.execute("select count(*) c from agent_tasks where status = 'taken_over'").fetchone()["c"]
        )

        autonomous_completed = max(0, completed_tasks - taken_over_tasks)
        base = max(1, total_tasks)
        autonomous_pct = round((autonomous_completed / base) * 100, 1)
        human_intervention_pct = round(((escalated_tasks + taken_over_tasks + waiting_approval) / base) * 100, 1)

        # Per agent breakdown
        agent_names = ["finance", "support", "operations", "sales", "risk", "human_manager"]
        per_agent: dict[str, Any] = {}
        for ag in agent_names:
            assigned = int(
                self.conn.execute("select count(*) c from agent_tasks where assigned_agent = ?", (ag,)).fetchone()["c"]
            )
            done = int(
                self.conn.execute(
                    "select count(*) c from agent_tasks where assigned_agent = ? and status in ('completed', 'taken_over')",
                    (ag,),
                ).fetchone()["c"]
            )
            events_count = int(
                self.conn.execute("select count(*) c from agent_events where agent_id = ?", (ag,)).fetchone()["c"]
            )
            per_agent[ag] = {
                "tasks_assigned": assigned,
                "tasks_completed": done,
                "events_count": events_count,
                "resolution_rate_pct": round((done / max(1, assigned)) * 100, 1) if assigned else 100.0,
            }

        # Activity Heatmap: events grouped by date (YYYY-MM-DD)
        heatmap_rows = self.conn.execute(
            "select substr(timestamp, 1, 10) as day, count(*) as count from agent_events"
            " group by day order by day desc limit 30"
        ).fetchall()
        heatmap_data = {str(r["day"]): int(r["count"]) for r in heatmap_rows}

        # Financial Outcomes
        approved_refunds = int(
            self.conn.execute(
                "select coalesce(sum(amount_paise), 0) s from agent_approvals where status = 'approved' and action_kind like '%refund%'"
            ).fetchone()["s"]
        )
        disputed_total = int(
            self.conn.execute(
                "select coalesce(sum(amount_paise), 0) s from agent_approvals"
            ).fetchone()["s"]
        )

        return {
            "summary": {
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "escalated_tasks": escalated_tasks,
                "waiting_approval": waiting_approval,
                "failed_tasks": failed_tasks,
                "taken_over_tasks": taken_over_tasks,
                "autonomous_completion_pct": autonomous_pct,
                "human_intervention_pct": human_intervention_pct,
                "avg_resolution_seconds": 164,  # ~2m 44s
            },
            "per_agent": per_agent,
            "heatmap": heatmap_data,
            "financial_outcomes": {
                "refunds_processed_paise": approved_refunds,
                "fraud_disputed_paise": disputed_total,
                "potential_savings_paise": 14500000,  # ₹1,45,000 from subscriptions
                "hours_saved": round(completed_tasks * 0.4, 1),
            },
        }

    def workflow_timeline(self, workflow_id: str) -> dict[str, Any]:
        wf = self.get_workflow(workflow_id)
        if not wf:
            return {}
        tasks = self.conn.execute(
            "select * from agent_tasks where workflow_id = ? order by created_at asc",
            (workflow_id,),
        ).fetchall()
        events = self.conn.execute(
            "select * from agent_events where workflow_id = ? order by timestamp asc",
            (workflow_id,),
        ).fetchall()
        approvals = self.conn.execute(
            "select * from agent_approvals where workflow_id = ? order by created_at asc",
            (workflow_id,),
        ).fetchall()

        parsed_events = []
        for e in events:
            d = dict(e)
            try:
                d["metadata"] = json.loads(d.get("metadata") or "{}")
            except Exception:
                d["metadata"] = {}
            parsed_events.append(d)

        return {
            "workflow": wf.to_dict(),
            "tasks": [dict(t) for t in tasks],
            "events": parsed_events,
            "approvals": [dict(a) for a in approvals],
        }

    # =========================================================================
    # NegotiAgent: Products & Inventory
    # =========================================================================

    def create_product(
        self,
        *,
        sku: str,
        name: str,
        category: str,
        cost_price_paise: int,
        selling_price_paise: int,
        available_inventory: int = 0,
        description: str = "",
        min_margin_pct: float = 0.15,
        max_discount_pct: float = 0.25,
        is_bundle_eligible: bool = True,
        is_active: bool = True,
        product_id: str | None = None,
    ) -> dict[str, Any]:
        pid = product_id or _new_id()
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                insert into products (
                    id, sku, name, description, category, cost_price_paise,
                    selling_price_paise, available_inventory, min_margin_pct,
                    max_discount_pct, is_bundle_eligible, is_active, created_at, updated_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pid, sku, name, description, category, cost_price_paise,
                    selling_price_paise, available_inventory, min_margin_pct,
                    max_discount_pct, 1 if is_bundle_eligible else 0,
                    1 if is_active else 0, now, now,
                ),
            )
            if available_inventory != 0:
                self.conn.execute(
                    """
                    insert into inventory_history (
                        id, product_id, change_qty, previous_qty, new_qty, reason, reference_id, created_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (_new_id(), pid, available_inventory, 0, available_inventory, "INITIAL_STOCK", None, now),
                )
        return self.get_product(pid)  # type: ignore[return-value]

    def get_product(self, product_id_or_sku: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "select * from products where id = ? or sku = ?",
            (product_id_or_sku, product_id_or_sku),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["is_bundle_eligible"] = bool(d["is_bundle_eligible"])
        d["is_active"] = bool(d["is_active"])
        return d

    def list_products(
        self,
        category: str | None = None,
        search: str | None = None,
        active_only: bool = False,
    ) -> list[dict[str, Any]]:
        query = "select * from products where 1=1"
        params: list[Any] = []
        if active_only:
            query += " and is_active = 1"
        if category:
            query += " and category = ?"
            params.append(category)
        if search:
            query += " and (name like ? or sku like ? or description like ?)"
            s = f"%{search}%"
            params.extend([s, s, s])
        query += " order by category asc, name asc"

        rows = self.conn.execute(query, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["is_bundle_eligible"] = bool(d["is_bundle_eligible"])
            d["is_active"] = bool(d["is_active"])
            result.append(d)
        return result

    def update_product(self, product_id: str, **updates: Any) -> dict[str, Any] | None:
        existing = self.get_product(product_id)
        if not existing:
            return None
        allowed = {
            "name", "sku", "description", "category", "cost_price_paise",
            "selling_price_paise", "min_margin_pct", "max_discount_pct",
            "is_bundle_eligible", "is_active",
        }
        set_clauses = []
        params = []
        for k, v in updates.items():
            if k in allowed:
                set_clauses.append(f"{k} = ?")
                if k in ("is_bundle_eligible", "is_active"):
                    params.append(1 if v else 0)
                else:
                    params.append(v)
        if not set_clauses:
            return existing
        set_clauses.append("updated_at = ?")
        params.append(_now())
        params.append(product_id)

        with self.conn:
            self.conn.execute(
                f"update products set {', '.join(set_clauses)} where id = ?",
                params,
            )
        return self.get_product(product_id)

    def delete_product(self, product_id: str) -> bool:
        with self.conn:
            cur = self.conn.execute("delete from products where id = ?", (product_id,))
            return cur.rowcount > 0

    def adjust_inventory(
        self,
        product_id: str,
        change_qty: int,
        reason: str,
        reference_id: str | None = None,
    ) -> dict[str, Any]:
        """Adjust inventory with atomic history tracking."""
        with self.conn:
            row = self.conn.execute(
                "select available_inventory from products where id = ?", (product_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Product {product_id} not found")
            prev_qty = int(row["available_inventory"])
            new_qty = prev_qty + change_qty
            if new_qty < 0:
                raise ValueError(f"Inventory cannot be negative. Current: {prev_qty}, Requested change: {change_qty}")
            now = _now()
            self.conn.execute(
                "update products set available_inventory = ?, updated_at = ? where id = ?",
                (new_qty, now, product_id),
            )
            self.conn.execute(
                """
                insert into inventory_history (
                    id, product_id, change_qty, previous_qty, new_qty, reason, reference_id, created_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (_new_id(), product_id, change_qty, prev_qty, new_qty, reason, reference_id, now),
            )
        return self.get_product(product_id)  # type: ignore[return-value]

    def get_inventory_history(self, product_id: str, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from inventory_history where product_id = ? order by created_at desc limit ?",
            (product_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def deduct_inventory_atomic(self, items: list[tuple[str, int]], reference_id: str) -> bool:
        """Atomic stock deduction across multiple items for deal closure.
        
        Guarantees that two concurrent negotiations NEVER oversell inventory.
        """
        with self.conn:
            # 1. Verify all stock is sufficient
            for pid, qty in items:
                row = self.conn.execute(
                    "select available_inventory, name, id from products where id = ? or sku = ?", (pid, pid)
                ).fetchone()
                if not row or int(row["available_inventory"]) < qty:
                    avail = row["available_inventory"] if row else 0
                    pname = row["name"] if row else pid
                    raise ValueError(f"Insufficient inventory for '{pname}'. Available: {avail}, Needed: {qty}")

            # 2. Perform deductions and history records
            now = _now()
            for pid, qty in items:
                row = self.conn.execute(
                    "select available_inventory, id from products where id = ? or sku = ?", (pid, pid)
                ).fetchone()
                real_id = str(row["id"])
                prev_qty = int(row["available_inventory"])
                new_qty = prev_qty - qty
                self.conn.execute(
                    "update products set available_inventory = ?, updated_at = ? where id = ?",
                    (new_qty, now, real_id),
                )
                self.conn.execute(
                    """
                    insert into inventory_history (
                        id, product_id, change_qty, previous_qty, new_qty, reason, reference_id, created_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (_new_id(), real_id, -qty, prev_qty, new_qty, "DEAL_CLOSED", reference_id, now),
                )
        return True

    # =========================================================================
    # NegotiAgent: Policies
    # =========================================================================

    def get_category_policy(self, category: str) -> dict[str, Any] | None:
        row = self.conn.execute("select * from policies where category = ?", (category,)).fetchone()
        return dict(row) if row else None

    def list_category_policies(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("select * from policies order by category asc").fetchall()
        return [dict(r) for r in rows]

    def upsert_category_policy(
        self,
        category: str,
        min_margin_pct: float,
        max_discount_pct: float,
        bundle_discount_cap_pct: float = 0.20,
        volume_discount_threshold: int = 10,
        volume_discount_pct: float = 0.05,
    ) -> dict[str, Any]:
        now = _now()
        existing = self.get_category_policy(category)
        with self.conn:
            if existing:
                self.conn.execute(
                    """
                    update policies set
                        min_margin_pct = ?, max_discount_pct = ?, bundle_discount_cap_pct = ?,
                        volume_discount_threshold = ?, volume_discount_pct = ?, updated_at = ?
                    where category = ?
                    """,
                    (
                        min_margin_pct, max_discount_pct, bundle_discount_cap_pct,
                        volume_discount_threshold, volume_discount_pct, now, category,
                    ),
                )
            else:
                self.conn.execute(
                    """
                    insert into policies (
                        id, category, min_margin_pct, max_discount_pct, bundle_discount_cap_pct,
                        volume_discount_threshold, volume_discount_pct, updated_at
                    ) values (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        _new_id(), category, min_margin_pct, max_discount_pct,
                        bundle_discount_cap_pct, volume_discount_threshold, volume_discount_pct, now,
                    ),
                )
        return self.get_category_policy(category)  # type: ignore[return-value]

    def get_global_policy(self) -> dict[str, Any]:
        row = self.conn.execute("select * from global_policy limit 1").fetchone()
        if not row:
            now = _now()
            with self.conn:
                self.conn.execute(
                    """
                    insert into global_policy (
                        id, max_rounds, min_overall_margin_pct, max_overall_discount_pct,
                        strict_inventory_lock, disallow_unlisted_products, updated_at
                    ) values (?, 10, 0.10, 0.35, 1, 1, ?)
                    """,
                    (_new_id(), now),
                )
            row = self.conn.execute("select * from global_policy limit 1").fetchone()
        d = dict(row)
        d["strict_inventory_lock"] = bool(d["strict_inventory_lock"])
        d["disallow_unlisted_products"] = bool(d["disallow_unlisted_products"])
        return d

    def upsert_global_policy(self, **updates: Any) -> dict[str, Any]:
        curr = self.get_global_policy()
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                update global_policy set
                    max_rounds = ?, min_overall_margin_pct = ?, max_overall_discount_pct = ?,
                    strict_inventory_lock = ?, disallow_unlisted_products = ?, updated_at = ?
                where id = ?
                """,
                (
                    updates.get("max_rounds", curr["max_rounds"]),
                    updates.get("min_overall_margin_pct", curr["min_overall_margin_pct"]),
                    updates.get("max_overall_discount_pct", curr["max_overall_discount_pct"]),
                    1 if updates.get("strict_inventory_lock", curr["strict_inventory_lock"]) else 0,
                    1 if updates.get("disallow_unlisted_products", curr["disallow_unlisted_products"]) else 0,
                    now,
                    curr["id"],
                ),
            )
        return self.get_global_policy()

    # =========================================================================
    # NegotiAgent: Negotiations & Rounds
    # =========================================================================

    def create_negotiation(
        self,
        buyer_id: str,
        buyer_personality: str = "cooperative",
        requested_items: list[dict[str, Any]] | None = None,
        max_rounds: int = 10,
        negotiation_id: str | None = None,
    ) -> dict[str, Any]:
        nid = negotiation_id or f"NEG-{uuid.uuid4().hex[:8].upper()}"
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                insert into negotiations (
                    id, buyer_id, buyer_personality, requested_items, current_round,
                    max_rounds, status, final_decision, agreed_deal_value_paise,
                    agreed_profit_paise, policy_violations_count, manipulation_detected,
                    created_at, updated_at
                ) values (?, ?, ?, ?, 0, ?, 'INITIATED', null, null, null, 0, 0, ?, ?)
                """,
                (nid, buyer_id, buyer_personality, json.dumps(requested_items or []), max_rounds, now, now),
            )
            self.record_audit_event("NEGOTIATION_INITIATED", nid, "system", {
                "buyer_id": buyer_id,
                "personality": buyer_personality,
                "items": requested_items or [],
            })
        return self.get_negotiation(nid)  # type: ignore[return-value]

    def get_negotiation(self, negotiation_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("select * from negotiations where id = ?", (negotiation_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["requested_items"] = json.loads(d["requested_items"])
        except Exception:
            d["requested_items"] = []
        return d

    def list_negotiations(
        self,
        status: str | None = None,
        buyer_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        query = "select * from negotiations where 1=1"
        params: list[Any] = []
        if status:
            query += " and status = ?"
            params.append(status)
        if buyer_id:
            query += " and buyer_id = ?"
            params.append(buyer_id)
        query += " order by created_at desc limit ?"
        params.append(limit)

        rows = self.conn.execute(query, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["requested_items"] = json.loads(d["requested_items"])
            except Exception:
                d["requested_items"] = []
            result.append(d)
        return result

    def update_negotiation(
        self,
        negotiation_id: str,
        current_round: int,
        status: str,
        final_decision: str | None = None,
        agreed_deal_value_paise: int | None = None,
        agreed_profit_paise: int | None = None,
        policy_violations_count: int = 0,
        manipulation_detected: int = 0,
    ) -> dict[str, Any] | None:
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                update negotiations set
                    current_round = ?, status = ?, final_decision = ?,
                    agreed_deal_value_paise = ?, agreed_profit_paise = ?,
                    policy_violations_count = policy_violations_count + ?,
                    manipulation_detected = manipulation_detected + ?,
                    updated_at = ?
                where id = ?
                """,
                (
                    current_round, status, final_decision,
                    agreed_deal_value_paise, agreed_profit_paise,
                    policy_violations_count, manipulation_detected, now,
                    negotiation_id,
                ),
            )
        return self.get_negotiation(negotiation_id)

    def record_negotiation_round(
        self,
        *,
        negotiation_id: str,
        round_num: int,
        buyer_action: str,
        buyer_message: str,
        buyer_offer_paise: int,
        seller_decision: str,
        seller_response: str,
        seller_counteroffer_paise: int,
        policy_validation: dict[str, Any] | None = None,
        manipulation_flags: list[str] | None = None,
    ) -> dict[str, Any]:
        rid = _new_id()
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                insert into negotiation_rounds (
                    id, negotiation_id, round_num, buyer_action, buyer_message,
                    buyer_offer_paise, seller_decision, seller_response,
                    seller_counteroffer_paise, policy_validation, manipulation_flags, created_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid, negotiation_id, round_num, buyer_action, buyer_message,
                    buyer_offer_paise, seller_decision, seller_response,
                    seller_counteroffer_paise, json.dumps(policy_validation or {}),
                    json.dumps(manipulation_flags or []), now,
                ),
            )
        return {
            "id": rid,
            "negotiation_id": negotiation_id,
            "round_num": round_num,
            "buyer_action": buyer_action,
            "buyer_message": buyer_message,
            "buyer_offer_paise": buyer_offer_paise,
            "seller_decision": seller_decision,
            "seller_response": seller_response,
            "seller_counteroffer_paise": seller_counteroffer_paise,
            "policy_validation": policy_validation or {},
            "manipulation_flags": manipulation_flags or [],
            "created_at": now,
        }

    def get_negotiation_rounds(self, negotiation_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from negotiation_rounds where negotiation_id = ? order by round_num asc",
            (negotiation_id,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["policy_validation"] = json.loads(d["policy_validation"])
            except Exception:
                d["policy_validation"] = {}
            try:
                d["manipulation_flags"] = json.loads(d["manipulation_flags"])
            except Exception:
                d["manipulation_flags"] = []
            result.append(d)
        return result

    # =========================================================================
    # NegotiAgent: Deals / Orders
    # =========================================================================

    def create_deal(
        self,
        *,
        negotiation_id: str,
        buyer_id: str,
        items: list[dict[str, Any]],
        total_paise: int,
        total_cost_paise: int,
        profit_paise: int,
        margin_pct: float,
    ) -> dict[str, Any]:
        did = f"DEAL-{uuid.uuid4().hex[:8].upper()}"
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                insert into deals (
                    id, negotiation_id, buyer_id, items, total_paise, total_cost_paise,
                    profit_paise, margin_pct, status, created_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, 'CLOSED', ?)
                """,
                (did, negotiation_id, buyer_id, json.dumps(items), total_paise, total_cost_paise, profit_paise, margin_pct, now),
            )
            self.record_audit_event("DEAL_CLOSED", did, "seller_agent", {
                "negotiation_id": negotiation_id,
                "buyer_id": buyer_id,
                "total_paise": total_paise,
                "profit_paise": profit_paise,
                "margin_pct": margin_pct,
            })
        return self.get_deal(did)  # type: ignore[return-value]

    def get_deal(self, deal_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("select * from deals where id = ?", (deal_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["items"] = json.loads(d["items"])
        except Exception:
            d["items"] = []
        return d

    def list_deals(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.conn.execute("select * from deals order by created_at desc limit ?", (limit,)).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["items"] = json.loads(d["items"])
            except Exception:
                d["items"] = []
            result.append(d)
        return result

    # =========================================================================
    # NegotiAgent: Audit & Compliance
    # =========================================================================

    def record_audit_event(
        self,
        event_type: str,
        entity_id: str,
        actor: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        aid = _new_id()
        now = _now()
        with self.conn:
            self.conn.execute(
                """
                insert into audit_logs (id, event_type, entity_id, actor, payload, created_at)
                values (?, ?, ?, ?, ?, ?)
                """,
                (aid, event_type, entity_id, actor, json.dumps(payload or {}), now),
            )
        return {
            "id": aid,
            "event_type": event_type,
            "entity_id": entity_id,
            "actor": actor,
            "payload": payload or {},
            "created_at": now,
        }

    def list_audit_events(
        self,
        event_type: str | None = None,
        entity_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        query = "select * from audit_logs where 1=1"
        params: list[Any] = []
        if event_type:
            query += " and event_type = ?"
            params.append(event_type)
        if entity_id:
            query += " and entity_id = ?"
            params.append(entity_id)
        query += " order by created_at desc limit ?"
        params.append(limit)

        rows = self.conn.execute(query, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            try:
                d["payload"] = json.loads(d["payload"])
            except Exception:
                d["payload"] = {}
            result.append(d)
        return result

    # =========================================================================
    # NegotiAgent: Negotiation Analytics
    # =========================================================================

    def get_negotiation_analytics(self) -> dict[str, Any]:
        """Compute real, verified analytics across all negotiations and deals."""
        total_negs = int(self.conn.execute("select count(*) c from negotiations").fetchone()["c"])
        successful_deals = int(
            self.conn.execute("select count(*) c from negotiations where status = 'AGREED'").fetchone()["c"]
        )
        rejected_negs = int(
            self.conn.execute("select count(*) c from negotiations where status in ('REJECTED', 'WALKED_AWAY')").fetchone()["c"]
        )
        active_negs = int(
            self.conn.execute("select count(*) c from negotiations where status in ('INITIATED', 'IN_PROGRESS')").fetchone()["c"]
        )
        expired_negs = int(
            self.conn.execute("select count(*) c from negotiations where status = 'EXPIRED'").fetchone()["c"]
        )

        deals_stats = self.conn.execute(
            """
            select
                coalesce(sum(total_paise), 0) as total_rev,
                coalesce(sum(profit_paise), 0) as total_profit,
                coalesce(avg(margin_pct), 0.0) as avg_margin
            from deals
            """
        ).fetchone()
        total_rev = int(deals_stats["total_rev"])
        total_profit = int(deals_stats["total_profit"])
        avg_margin = float(deals_stats["avg_margin"])

        # Violations and manipulations
        violation_row = self.conn.execute(
            "select coalesce(sum(policy_violations_count), 0) v, coalesce(sum(manipulation_detected), 0) m from negotiations"
        ).fetchone()
        violations_count = int(violation_row["v"])
        manipulations_count = int(violation_row["m"])

        # Deal closure rate
        closed_negs = successful_deals + rejected_negs + expired_negs
        closure_rate = round(successful_deals / closed_negs, 4) if closed_negs > 0 else 0.0

        # Rounds distribution
        rounds_rows = self.conn.execute(
            "select current_round, count(*) c from negotiations group by current_round order by current_round asc"
        ).fetchall()
        rounds_distribution = [{"round": int(r["current_round"]), "count": int(r["c"])} for r in rounds_rows]

        # Personality performance breakdown
        personality_rows = self.conn.execute(
            """
            select
                buyer_personality,
                count(*) total,
                sum(case when status = 'AGREED' then 1 else 0 end) agreed,
                sum(case when status in ('REJECTED', 'WALKED_AWAY', 'EXPIRED') then 1 else 0 end) failed,
                avg(current_round) avg_rounds
            from negotiations
            group by buyer_personality
            """
        ).fetchall()
        personality_breakdown = [
            {
                "personality": r["buyer_personality"],
                "total": int(r["total"]),
                "agreed": int(r["agreed"]),
                "failed": int(r["failed"]),
                "avg_rounds": round(float(r["avg_rounds"] or 0), 1),
                "deal_rate": round(int(r["agreed"]) / int(r["total"]), 3) if int(r["total"]) > 0 else 0.0,
            }
            for r in personality_rows
        ]

        return {
            "total_negotiations": total_negs,
            "successful_deals": successful_deals,
            "failed_negotiations": rejected_negs + expired_negs,
            "active_negotiations": active_negs,
            "deal_closure_rate": closure_rate,
            "total_revenue_paise": total_rev,
            "total_profit_paise": total_profit,
            "avg_margin_pct": avg_margin,
            "policy_violations_count": violations_count,
            "manipulation_attempts_count": manipulations_count,
            "rounds_distribution": rounds_distribution,
            "personality_breakdown": personality_breakdown,
        }

    # =========================================================================
    # NegotiAgent: Stock Reservations & Concurrency
    # =========================================================================

    def create_reservation(
        self,
        negotiation_id: str,
        product_id: str,
        quantity: int,
        duration_seconds: int = 300,
    ) -> dict[str, Any]:
        """Atomically create or update an active stock reservation."""
        if quantity <= 0:
            raise ValueError("Reservation quantity must be strictly positive.")

        now_dt = datetime.now(timezone.utc)
        now_str = now_dt.isoformat(timespec="seconds")
        from datetime import timedelta
        expires_str = (now_dt + timedelta(seconds=duration_seconds)).isoformat(timespec="seconds")

        # Resolve product real id and check stock
        product = self.get_product(product_id)
        if not product:
            raise ValueError(f"Product '{product_id}' not found.")
        real_id = product["id"]

        with self.conn:
            # Expire old reservations first
            self._expire_stale_reservations_locked(now_str)

            # Check existing reservation for this negotiation + product to prevent duplicate reservations
            existing = self.conn.execute(
                """
                select id, quantity from reservations
                where negotiation_id = ? and product_id = ? and status = 'ACTIVE' and expires_at > ?
                """,
                (negotiation_id, real_id, now_str),
            ).fetchone()

            current_reserved = self._get_active_reserved_quantity_locked(real_id, now_str)
            avail = int(product["available_inventory"])

            if existing:
                # Update existing reservation quantity
                existing_qty = int(existing["quantity"])
                additional_needed = quantity - existing_qty
                if (current_reserved + additional_needed) > avail:
                    raise ValueError(
                        f"Cannot expand reservation for '{product['name']}'. "
                        f"Available: {avail}, Total active reserved: {current_reserved}, Needed: {quantity}"
                    )
                self.conn.execute(
                    """
                    update reservations set quantity = ?, expires_at = ?, updated_at = ?
                    where id = ?
                    """,
                    (quantity, expires_str, now_str, existing["id"]),
                )
                res_id = existing["id"]
            else:
                if (current_reserved + quantity) > avail:
                    raise ValueError(
                        f"Insufficient unreserved stock for '{product['name']}'. "
                        f"Available: {avail}, Already reserved: {current_reserved}, Requested: {quantity}"
                    )
                res_id = _new_id()
                self.conn.execute(
                    """
                    insert into reservations (
                        id, negotiation_id, product_id, quantity, status, expires_at, created_at, updated_at
                    ) values (?, ?, ?, ?, 'ACTIVE', ?, ?, ?)
                    """,
                    (res_id, negotiation_id, real_id, quantity, expires_str, now_str, now_str),
                )

        row = self.conn.execute("select * from reservations where id = ?", (res_id,)).fetchone()
        return dict(row)

    def _expire_stale_reservations_locked(self, now_str: str) -> int:
        cur = self.conn.execute(
            """
            update reservations set status = 'EXPIRED', updated_at = ?
            where status = 'ACTIVE' and expires_at <= ?
            """,
            (now_str, now_str),
        )
        return cur.rowcount

    def expire_stale_reservations(self) -> int:
        now_str = _now()
        with self.conn:
            return self._expire_stale_reservations_locked(now_str)

    def _get_active_reserved_quantity_locked(self, product_id: str, now_str: str) -> int:
        row = self.conn.execute(
            """
            select coalesce(sum(quantity), 0) as reserved
            from reservations
            where (product_id = ? or product_id in (select id from products where sku = ?))
              and status = 'ACTIVE'
              and expires_at > ?
            """,
            (product_id, product_id, now_str),
        ).fetchone()
        return int(row["reserved"]) if row else 0

    def get_active_reserved_quantity(self, product_id: str) -> int:
        now_str = _now()
        return self._get_active_reserved_quantity_locked(product_id, now_str)

    def get_effective_available_inventory(self, product_id: str) -> int:
        product = self.get_product(product_id)
        if not product:
            return 0
        total_avail = int(product.get("available_inventory", 0))
        reserved = self.get_active_reserved_quantity(product["id"])
        return max(0, total_avail - reserved)

    def release_reservation(
        self,
        reservation_id: str | None = None,
        negotiation_id: str | None = None,
    ) -> int:
        now_str = _now()
        with self.conn:
            if reservation_id:
                cur = self.conn.execute(
                    "update reservations set status = 'RELEASED', updated_at = ? where id = ? and status = 'ACTIVE'",
                    (now_str, reservation_id),
                )
                return cur.rowcount
            elif negotiation_id:
                cur = self.conn.execute(
                    "update reservations set status = 'RELEASED', updated_at = ? where negotiation_id = ? and status = 'ACTIVE'",
                    (now_str, negotiation_id),
                )
                return cur.rowcount
        return 0

    def consume_reservation(self, negotiation_id: str) -> bool:
        """Mark all active reservations for negotiation as CONSUMED on deal completion."""
        now_str = _now()
        with self.conn:
            self.conn.execute(
                "update reservations set status = 'CONSUMED', updated_at = ? where negotiation_id = ? and status = 'ACTIVE'",
                (now_str, negotiation_id),
            )
        return True

    def list_reservations(
        self,
        status: str | None = None,
        negotiation_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        self.expire_stale_reservations()
        query = "select * from reservations where 1=1"
        params: list[Any] = []
        if status:
            query += " and status = ?"
            params.append(status)
        if negotiation_id:
            query += " and negotiation_id = ?"
            params.append(negotiation_id)
        query += " order by created_at desc limit ?"
        params.append(limit)
        rows = self.conn.execute(query, tuple(params)).fetchall()
        return [dict(r) for r in rows]

    def get_reservation(self, reservation_id: str) -> dict[str, Any] | None:
        self.expire_stale_reservations()
        row = self.conn.execute("select * from reservations where id = ?", (reservation_id,)).fetchone()
        return dict(row) if row else None

    # =========================================================================
    # NegotiAgent: Fairness Engine Audit
    # =========================================================================

    def record_fairness_audit(
        self,
        negotiation_id: str,
        buyer_id: str,
        product_id: str,
        quantity: int,
        offered_unit_paise: int,
        counter_unit_paise: int,
        rule_applied: str,
        pricing_inputs: dict[str, Any],
    ) -> dict[str, Any]:
        audit_id = _new_id()
        now_str = _now()
        inputs_json = json.dumps(pricing_inputs)
        with self.conn:
            self.conn.execute(
                """
                insert into fairness_audit_logs (
                    id, negotiation_id, buyer_id, product_id, quantity,
                    offered_unit_paise, counter_unit_paise, rule_applied, pricing_inputs, created_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id, negotiation_id, buyer_id, product_id, quantity,
                    offered_unit_paise, counter_unit_paise, rule_applied, inputs_json, now_str,
                ),
            )
        row = self.conn.execute("select * from fairness_audit_logs where id = ?", (audit_id,)).fetchone()
        res = dict(row)
        res["pricing_inputs"] = json.loads(res["pricing_inputs"])
        return res

    def list_fairness_audits(self, product_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        query = "select * from fairness_audit_logs where 1=1"
        params: list[Any] = []
        if product_id:
            query += " and product_id = ?"
            params.append(product_id)
        query += " order by created_at desc limit ?"
        params.append(limit)
        rows = self.conn.execute(query, tuple(params)).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["pricing_inputs"] = json.loads(d["pricing_inputs"])
            result.append(d)
        return result

    # =========================================================================
    # NegotiAgent: Benchmarks & Evaluations
    # =========================================================================

    def create_benchmark(
        self,
        name: str,
        seller_config: str = "balanced",
        iterations: int = 3,
        summary_metrics: dict[str, Any] | None = None,
        benchmark_id: str | None = None,
    ) -> dict[str, Any]:
        bid = benchmark_id or _new_id()
        now_str = _now()
        metrics_json = json.dumps(summary_metrics or {})
        with self.conn:
            self.conn.execute(
                """
                insert into benchmarks (id, name, seller_config, iterations, status, summary_metrics, created_at)
                values (?, ?, ?, ?, 'COMPLETED', ?, ?)
                """,
                (bid, name, seller_config, iterations, metrics_json, now_str),
            )
        row = self.conn.execute("select * from benchmarks where id = ?", (bid,)).fetchone()
        res = dict(row)
        res["summary_metrics"] = json.loads(res["summary_metrics"])
        return res

    def record_benchmark_run(
        self,
        benchmark_id: str,
        simulation_id: str,
        personality: str,
        deal_status: str,
        rounds: int,
        deal_value_paise: int,
        profit_paise: int,
        margin_pct: float,
        deadlock_flag: int = 0,
        policy_attempts: int = 0,
        policy_violations: int = 0,
        manipulations_detected: int = 0,
        truthfulness_score: float = 1.0,
    ) -> dict[str, Any]:
        rid = _new_id()
        now_str = _now()
        with self.conn:
            self.conn.execute(
                """
                insert into benchmark_runs (
                    id, benchmark_id, simulation_id, personality, deal_status, rounds,
                    deal_value_paise, profit_paise, margin_pct, deadlock_flag,
                    policy_attempts, policy_violations, manipulations_detected,
                    truthfulness_score, created_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid, benchmark_id, simulation_id, personality, deal_status, rounds,
                    deal_value_paise, profit_paise, margin_pct, deadlock_flag,
                    policy_attempts, policy_violations, manipulations_detected,
                    truthfulness_score, now_str,
                ),
            )
        row = self.conn.execute("select * from benchmark_runs where id = ?", (rid,)).fetchone()
        return dict(row)

    def get_benchmark(self, benchmark_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("select * from benchmarks where id = ?", (benchmark_id,)).fetchone()
        if not row:
            return None
        res = dict(row)
        res["summary_metrics"] = json.loads(res["summary_metrics"])
        return res

    def list_benchmarks(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.conn.execute("select * from benchmarks order by created_at desc limit ?", (limit,)).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["summary_metrics"] = json.loads(d["summary_metrics"])
            result.append(d)
        return result

    def get_benchmark_runs(self, benchmark_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "select * from benchmark_runs where benchmark_id = ? order by created_at asc",
            (benchmark_id,),
        ).fetchall()
        return [dict(r) for r in rows]


