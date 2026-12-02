# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""PostgreSQL trigram indexes behind `GET /search`.

Search finds a run of characters anywhere in a text, ignoring case and Vietnamese accents ("bao c" finds
"Báo cáo"). A word index (`tsvector`) cannot answer that; a trigram index (`pg_trgm`, part of PostgreSQL's own
contrib modules) can. The indexes hold an expression over the row, so PostgreSQL keeps them current on every
insert, update and delete, whichever code wrote the row.

The index only narrows the rows down. `text.matches` and the permission checks still decide what is returned, and on
any other database (SQLite in the tests) they do all the work.
"""

from __future__ import annotations

import re

from sqlalchemy import DDL, Index, event, func, or_, select, true
from sqlalchemy.sql.elements import True_

from .text import fold

# The same folding as text.fold(). Accents go before lower(), so Vietnamese does not depend on the database's locale.
# PL/pgSQL with a COST, not inlined SQL: folding a text takes far longer than PostgreSQL assumes for a built-in
# function, and without the true price it folds every row of a conversation rather than open the index.
# Only pg_catalog is used inside, so the functions also work while a backup is being restored (empty search_path).
EXTENSION = "CREATE EXTENSION IF NOT EXISTS pg_trgm"
FUNCTIONS = (
    r"""
CREATE OR REPLACE FUNCTION dx_search_fold(value text) RETURNS text
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE COST 1000 AS $$
BEGIN
  RETURN lower(regexp_replace(normalize(translate(value, 'Đđ', 'dd'), NFD), '[\u0300-\u036f]', '', 'g'));
END
$$""",
    """
CREATE OR REPLACE FUNCTION dx_search_labels(value json) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT coalesce(string_agg(label, ' ' ORDER BY place), '')
  FROM jsonb_array_elements_text(
    CASE WHEN jsonb_typeof(value::jsonb) = 'array' THEN value::jsonb ELSE '[]'::jsonb END
  ) WITH ORDINALITY AS labels(label, place)
$$""",
)


def folded(column):
    return func.dx_search_fold(column)


def folded_labels(column):
    return func.dx_search_fold(func.dx_search_labels(column))


def declare(index_name: str, table, /, *, where=None, **columns) -> Index:
    """A trigram index on `columns` (name -> expression); exists on PostgreSQL only."""
    expressions = [expression.label(key) for key, expression in columns.items()]
    index = Index(
        index_name, *expressions, postgresql_using="gin", postgresql_ops=dict.fromkeys(columns, "gin_trgm_ops"),
        postgresql_where=where,
    ).ddl_if(dialect="postgresql")  # fmt: skip
    # Whatever creates the table (the first migration does, from the models) needs these before its indexes.
    for statement in (EXTENSION, *FUNCTIONS):
        event.listen(table, "before_create", DDL(statement).execute_if(dialect="postgresql"))
    return index


def narrow(db, needle: str, *expressions):
    """Rows that may contain `needle` in one of the folded `expressions`.

    Every row where the index cannot help: another database, or no run of three letters or digits to look up.
    """
    text = fold(needle).strip()
    if db.get_bind().dialect.name != "postgresql" or not re.search(r"[^\W_]{3}", text):
        return true()
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return or_(*(expression.like(f"%{escaped}%") for expression in expressions))


def narrow_messages(db, needle: str, message):
    """`narrow` for chat, looked up in the index before anything is joined.

    PostgreSQL guesses that a conversation is short and would fold each of its messages; OFFSET keeps the lookup a
    step of its own. The caller still joins the membership, so nobody's messages are returned here.
    """
    condition = narrow(db, needle, folded(message.body))
    if isinstance(condition, True_):
        return condition
    return message.id.in_(select(message.id).where(message.deleted_at.is_(None), condition).offset(0))
