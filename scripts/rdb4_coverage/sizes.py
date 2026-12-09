"""RDB4: bytes per row in a throwaway schema of the LOCAL database (never a cloud URL; the script refuses one).

Creates schema rdb4_scratch, copies the shape of public.releases and public.works (LIKE ... INCLUDING ALL, so the same
indexes, the HNSW one too), makes tables shaped like the design's catalog_identifiers and catalog_fact_sources (RDB3,
section 3), fills them, prints bytes per row from pg_column_size / pg_total_relation_size, and drops the schema.
No existing table is altered. The vectors are random, since only their size matters.

  python sizes.py --db postgresql://postgres:postgres@127.0.0.1:54322/postgres --films wikidata_films.json
  --films: JSON list of {"qid", "title", "tmdb", "year"} (Wikidata film works, from the Wikidata query service).
"""
import argparse
import json
import random
import sys
import uuid

import psycopg
from psycopg.conninfo import conninfo_to_dict

LOCAL_HOSTS = {'127.0.0.1', 'localhost', '::1'}
N_RELEASES, N_EMBEDDED, N_WORKS_BIG = 10_000, 2_000, 10_000


def ean13(n):
    body = f'{n:012d}'
    c = (10 - sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body))) % 10) % 10
    return body + str(c)


def sizes(cur, schema, table):
    cur.execute(f"select pg_total_relation_size('{schema}.{table}'), pg_relation_size('{schema}.{table}'), "
                f"pg_indexes_size('{schema}.{table}'), "
                f"coalesce(pg_total_relation_size(reltoastrelid),0) from pg_class where oid='{schema}.{table}'::regclass")
    return cur.fetchone()


def is_local(db: str) -> bool:
    """True only when every host libpq would use is this machine (URL or key=value form, query parameters
    included), never by a substring match. A connection string with no host is refused."""
    try:
        info = conninfo_to_dict(db)
    except psycopg.ProgrammingError:
        return False
    hosts = [h for h in (info.get('host') or '').split(',') + (info.get('hostaddr') or '').split(',') if h]
    return bool(hosts) and all(h in LOCAL_HOSTS for h in hosts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', required=True)
    ap.add_argument('--films', required=True)
    a = ap.parse_args()
    if not is_local(a.db):
        sys.exit('refusing: not a local database')
    films, seen = [], set()
    for f in json.loads(open(a.films).read()):  # one work per TMDB ID (works.catalog_ref is unique)
        if f['tmdb'] not in seen:
            seen.add(f['tmdb'])
            films.append(f)
    random.seed(4)
    out = {}
    with psycopg.connect(a.db, autocommit=True) as c:
        cur = c.cursor()
        cur.execute('drop schema if exists rdb4_scratch cascade')
        cur.execute('create schema rdb4_scratch')
        try:
            S = 'rdb4_scratch'
            cur.execute(f'create table {S}.releases (like public.releases including all)')
            cur.execute(f'create table {S}.works (like public.works including all)')
            # the design's sketches (3.1 and 3.3), without the foreign keys to tables that do not exist here
            cur.execute(f'''create table {S}.catalog_identifiers (
              id uuid primary key default gen_random_uuid(), work_id uuid, release_id uuid, company_id uuid,
              scheme text not null, value text not null, is_primary boolean not null default false,
              source_id text not null, edit_id bigint, created_at timestamptz not null default now())''')
            cur.execute(f"""create unique index ci_unique on {S}.catalog_identifiers (scheme, value)
              where scheme not in ('catalog_number','platform_code','model_number')""")
            cur.execute(f"""create index ci_value on {S}.catalog_identifiers (scheme, value)
              where scheme in ('catalog_number','platform_code','model_number')""")
            cur.execute(f'create unique index ci_primary on {S}.catalog_identifiers (release_id) where is_primary')
            cur.execute(f'create index ci_release on {S}.catalog_identifiers (release_id) where release_id is not null')
            cur.execute(f'create index ci_work on {S}.catalog_identifiers (work_id) where work_id is not null')
            cur.execute(f'''create table {S}.catalog_fact_sources (
              entity_type text not null, entity_id uuid not null, field text not null, source_id text not null,
              source_ref text, lookup_source_id text, confirmed boolean not null default false, edit_id bigint,
              retrieved_at timestamptz not null default now(), keep_until timestamptz,
              primary key (entity_type, entity_id, field))''')
            cur.execute(f'create index cfs_source on {S}.catalog_fact_sources (source_id)')
            cur.execute(f'create index cfs_lookup on {S}.catalog_fact_sources (lookup_source_id) where lookup_source_id is not null')
            cur.execute(f'create index cfs_keep on {S}.catalog_fact_sources (keep_until) where keep_until is not null')

            # works: the 1,000 real Wikidata films, then (second figure) 10,000 with the same shape
            def add_works(n):
                ids = []
                for i in range(n):
                    f = films[i % len(films)]
                    wid, tag = str(uuid.uuid4()), ('' if i < len(films) else f' {i}')
                    ref = f"tmdb_movie:{f['tmdb']}{'' if i < len(films) else 'x' + str(i)}"
                    cur.execute(f'insert into {S}.works (id, title, year, kind, external_ids, catalog_ref) '
                                'values (%s,%s,%s,%s,%s,%s)',
                                (wid, (f['title'] or f['qid']) + tag, f['year'], 'movie',
                                 json.dumps({'wikidata': f['qid']}), ref))
                    ids.append((wid, f, i))
                return ids

            def add_work_side_tables(ids):
                for wid, f, i in ids:
                    x = '' if i < len(films) else f'x{i}'
                    for scheme, val in (('wikidata', f['qid'] + x), ('tmdb_movie', f['tmdb'] + x),
                                        ('tmdb_collection', 'c' + f['tmdb'] + x)):
                        cur.execute(f'insert into {S}.catalog_identifiers (work_id, scheme, value, source_id) '
                                    'values (%s,%s,%s,%s)', (wid, scheme, val, 'wikidata'))
                    cur.execute(f'insert into {S}.catalog_fact_sources (entity_type, entity_id, field, source_id, source_ref)'
                                " values ('work', %s, '*', 'wikidata', %s)", (wid, f['qid']))

            def measure_works(label, n):
                cur.execute(f'vacuum analyze {S}.works, {S}.catalog_identifiers, {S}.catalog_fact_sources')
                w = sizes(cur, S, 'works')
                cur.execute(f'select avg(pg_column_size(t.*)) from {S}.works t')
                w_row = float(cur.fetchone()[0])
                ci = sizes(cur, S, 'catalog_identifiers'); fs = sizes(cur, S, 'catalog_fact_sources')
                cur.execute(f'select count(*) from {S}.catalog_identifiers'); ci_n = cur.fetchone()[0]
                cur.execute(f'select count(*) from {S}.catalog_fact_sources where entity_type=%s', ('work',)); fs_n = cur.fetchone()[0]
                cur.execute(f'select avg(pg_column_size(t.*)) from {S}.catalog_identifiers t'); ci_row = float(cur.fetchone()[0])
                cur.execute(f'select avg(pg_column_size(t.*)) from {S}.catalog_fact_sources t'); fs_row = float(cur.fetchone()[0])
                out[label] = {
                    'works': n, 'works_total_bytes_per_row': w[0] / n, 'works_row_bytes': w_row, 'works_heap': w[1] / n,
                    'works_indexes_per_row': w[2] / n,
                    'identifiers_rows': ci_n, 'identifiers_total_per_row': ci[0] / ci_n, 'identifiers_row_bytes': ci_row,
                    'identifiers_indexes_per_row': ci[2] / ci_n,
                    'fact_sources_rows': fs_n, 'fact_sources_total_per_row': fs[0] / fs_n, 'fact_sources_row_bytes': fs_row,
                    'fact_sources_indexes_per_row': fs[2] / fs_n}

            ids = add_works(len(films)); add_work_side_tables(ids); measure_works('works_1000_real', len(films))
            cur.execute(f'truncate {S}.works, {S}.catalog_identifiers, {S}.catalog_fact_sources')
            ids = add_works(N_WORKS_BIG); add_work_side_tables(ids); measure_works('works_cloned_big', N_WORKS_BIG)

            # releases: 10,000 rows shaped like today's; the first N_EMBEDDED carry a 512-number vector
            fmts = ['Blu-ray', 'DVD', '4K UHD', 'Book', 'Game', 'Vinyl']
            for i in range(N_RELEASES):
                f = films[i % len(films)]
                vec = None
                if i < N_EMBEDDED:
                    vec = '[' + ','.join(f'{random.uniform(-1, 1):.7f}' for _ in range(512)) + ']'
                cur.execute(f'''insert into {S}.releases (barcode, title, edition, format, region, publisher, release_year,
                                attributes, verified, embedding, msrp, msrp_currency)
                                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
                            (ean13(100_000_000 + i), f"{f['title'] or f['qid']} ({i})", 'Standard', fmts[i % 6], 'A',
                             'Example Studio Home Entertainment', f['year'],
                             json.dumps({'catalog': {'model': None, 'source': 'upcitemdb', 'category': 'Media > DVDs & Videos'}}),
                             False, vec, 19.99, 'USD'))
            cur.execute(f'vacuum analyze {S}.releases')
            r = sizes(cur, S, 'releases')
            cur.execute(f'select avg(pg_column_size(t.*)) filter (where embedding is null), avg(pg_column_size(t.*)) '
                        f'filter (where embedding is not null) from {S}.releases t')
            plain, emb = (float(x) for x in cur.fetchone())
            cur.execute(f"select indexdef, pg_relation_size(indexrelid) from pg_indexes i join pg_class c "
                        f"on c.relname = i.indexname and c.relnamespace = '{S}'::regnamespace "
                        f"join pg_index x on x.indexrelid = c.oid where i.schemaname = '{S}' and i.tablename = 'releases'")
            ix = {('hnsw' if 'hnsw' in d else 'gin' if 'gin' in d else 'barcode' if '(barcode)' in d else 'pkey'): n
                  for d, n in cur.fetchall()}
            hnsw, pk, bc, tg = ix['hnsw'], ix['pkey'], ix['barcode'], ix['gin']
            cur.execute(f"select pg_total_relation_size(reltoastrelid) from pg_class where oid='{S}.releases'::regclass")
            toast = cur.fetchone()[0]
            # the same table with no embeddings at all, for the plain per-row cost
            cur.execute(f'create table {S}.releases_plain (like public.releases including all)')
            cur.execute(f'insert into {S}.releases_plain select id, barcode || \'\', title, edition, format, region, publisher, '
                        f'release_year, attributes, verified, created_by, null, created_at, updated_at, msrp, msrp_currency '
                        f'from {S}.releases')
            cur.execute(f'vacuum analyze {S}.releases_plain')
            p = sizes(cur, S, 'releases_plain')
            out['releases'] = {
                'rows': N_RELEASES, 'embedded': N_EMBEDDED,
                'row_bytes_without_embedding': plain, 'row_bytes_with_embedding': emb,
                'plain_table_total_per_row': p[0] / N_RELEASES, 'plain_heap_per_row': p[1] / N_RELEASES,
                'plain_indexes_per_row': p[2] / N_RELEASES,
                'with_vectors_total_per_row_all': r[0] / N_RELEASES, 'toast_bytes_per_embedded_row': toast / N_EMBEDDED,
                'hnsw_bytes_per_embedded_row': hnsw / N_EMBEDDED, 'hnsw_bytes': hnsw,
                'btree_pkey_per_row': pk / N_RELEASES, 'barcode_unique_per_row': bc / N_RELEASES,
                'trgm_per_row': tg / N_RELEASES}
            # identifiers and fact sources for releases: 2 and 2 per release
            cur.execute(f'truncate {S}.catalog_identifiers, {S}.catalog_fact_sources')
            cur.execute(f'select id, barcode from {S}.releases_plain')
            rows = cur.fetchall()
            cur2 = c.cursor()
            for rid, bcode in rows:
                cur2.execute(f'insert into {S}.catalog_identifiers (release_id, scheme, value, is_primary, source_id) '
                                   "values (%s,'gtin',%s,true,'upc')", (rid, bcode))
                cur2.execute(f'insert into {S}.catalog_identifiers (release_id, scheme, value, source_id) '
                                   "values (%s,'catalog_number',%s,'user_card')", (rid, 'CN-' + bcode[-8:]))
                cur2.execute(f'insert into {S}.catalog_fact_sources (entity_type, entity_id, field, source_id) '
                                   "values ('release', %s, '*', 'upcitemdb')", (rid,))
                cur2.execute(f'insert into {S}.catalog_fact_sources (entity_type, entity_id, field, source_id, confirmed) '
                                   "values ('release', %s, 'title', 'user_card', true)", (rid,))
            cur.execute(f'vacuum analyze {S}.catalog_identifiers, {S}.catalog_fact_sources')
            ci = sizes(cur, S, 'catalog_identifiers'); fs = sizes(cur, S, 'catalog_fact_sources')
            out['release_side_tables'] = {'identifiers_per_row': ci[0] / (2 * N_RELEASES),
                                          'fact_sources_per_row': fs[0] / (2 * N_RELEASES)}
        finally:
            cur.execute('drop schema if exists rdb4_scratch cascade')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
