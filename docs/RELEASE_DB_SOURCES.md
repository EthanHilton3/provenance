# Release database: sources and licences (RDB1)

Plan session RDB1, 2026-12-04, branch `rdb1-sources`. No app code, no migration, $0 spent. It answers
`RELEASE_DB_QUESTIONS.md` A3 (what the sources say), B8 (licences), D1 to D3, D6, E2 and F3, against Ethan's
decisions of 2026-12-04 ("Answers" in that file): every permanent manufactured thing sold in the US, films and TV
first; a closed catalog whose contributor terms allow opening it later; **no share-alike data** (ODbL, CC BY-SA)
imported; public-domain data (CC0, US government) may be; the business is commercial (freemium).

Every row below was read on the web on **2026-12-04** unless it says **unverified**. Quotes are short and verbatim.
This is a plan, not legal advice; the "Ask a lawyer" list at the end is for one.

## Summary

There is **no open, importable source of physical film and TV releases with barcodes.** The open (CC0) sources give
us the *works* well (Wikidata holds 292,790 TMDB movie IDs and 68,791 TMDB TV IDs) but almost no
*releases*: all of Wikidata holds only 3,157 barcodes (GTIN values, on 2,853 items). So for films and TV the shared releases
will keep coming from users' confirmed cards, helped by barcode look-ups. The look-up services (UPCitemdb, Barcode
Lookup, EAN-Search, Go-UPC) all license use, not ownership, and none says plainly that we may keep their answers on a
shared release; Barcode Lookup says we must delete them when we stop paying. TMDB, which we use today, forbids
commercial use without a separate agreement and caching anything for more than six months, which clashes with
storing TMDB facts on shared works for good. Books are the easy kind: Open Library's catalog is public domain and
dumped monthly. Games need a commercial deal with IGDB. For durable non-media goods, no source is both large and
open: Open Products Facts is ODbL (ruled out), GS1's data is closed, retailer APIs (Best Buy, Amazon) allow only
short caches to drive their own sales. **The plan changes:** use Wikidata (CC0) as the source of record for film and
TV works, with TMDB as a look-up under a commercial agreement; rule out TVmaze, IMDb, Open Products Facts imports,
Best Buy, Amazon, Google Books and the game-preservation lists; ask UPCitemdb (in writing) and a lawyer whether a
barcode look-up's answer may stay on a shared release.

## Ranked short list

Ranked within each group by what it adds and how clean its licence is.

| # | Source | Kind | Verdict | Why, in one line |
|---|---|---|---|---|
| **Films and TV** |||||
| 1 | Wikidata | Works, IDs | **Ruled in (import)** | CC0; good for works and the TMDB/IMDb/IGDB crosswalk; nearly no barcodes |
| 2 | Users' confirmed cards | Releases | **Ruled in** (already) | The only real source of film and TV releases with barcodes; needs contributor terms (RDB3) |
| 3 | TMDB | Works, posters | **Look-up only, facts not kept past 6 months**; commercial agreement needed before charging | Terms forbid commercial use without an agreement and caching over 6 months |
| 4 | UPCitemdb | Barcodes | **Look-up only; ask before keeping facts** | Licence "solely for Customer's operations"; silent on storing; DEV $99/mo |
| 5 | TheTVDB | TV orders | **Look-up only, ask for a quote** | Commercial use offered, price not public; storage not stated |
| - | IMDb datasets, TVmaze, Blu-ray.com, dvdcompare | | **Ruled out** | Non-commercial; CC BY-SA; no crawling without written consent; unreadable terms |
| **Books** |||||
| 1 | Open Library | Works, editions, ISBNs | **Ruled in (import)**; covers look-up only | Catalog dedicated to the public domain; monthly dumps (editions about 9.2 GB) |
| 2 | Library of Congress (MDSConnect) | Editions (MARC) | **Ask a lawyer** (likely import) | Free, about 25 million records, but no licence statement on the page |
| 3 | BookBrainz | Works, editions | **Ruled in (import), core data only** | Core data CC0; other data CC BY-SA (out) |
| - | Google Books API | | **Ruled out** | "You may not charge users any fee for the use of your application." |
| **Games** |||||
| 1 | Wikidata | Game works, IGDB IDs | **Ruled in (import)** | CC0; carries IGDB game IDs (P5794) |
| 2 | IGDB | Games, platforms | **Ask (commercial partnership)** | "free for **non-commercial** usage"; commercial partnership offered, terms not public |
| 3 | MobyGames | Releases per platform | **Unverified** (pages refused) | Search results say the API is free for not-for-profit use only |
| - | Redump, No-Intro, GameTDB | | **Ruled out** | No licence found; no licence means all rights reserved |
| **Music** (only if albums are in scope) |||||
| 1 | MusicBrainz core data | Releases with barcodes | **Ruled in (import), core only** | Core data CC0; supplementary data CC BY-NC-SA (out) |
| 2 | Discogs monthly dumps | Releases with barcodes | **Ruled in (import)** | Dumps "made available under the CC0 No Rights Reserved license"; API terms unverified |
| **Durable goods** (toys, tools, kitchenware, electronics) |||||
| 1 | UPCitemdb | Barcodes, all kinds | **Look-up only; ask before keeping facts** | Largest free tier we can use today; PRO $699/mo |
| 2 | EAN-Search.org | Barcodes, all kinds | **Ask in writing before storing** | Claims 1.3 billion products; €9 to €149/mo; "Database downloads" in every plan; terms silent |
| 3 | Barcode Lookup | Barcodes, all kinds | **Look-up only, facts not kept** | Must "delete all Product Data previously provided" on termination; $99 to $949/mo |
| 4 | Open Icecat | Electronics data-sheets | **Unverified; ask** | Licence text behind a bot check; fair-use policy read |
| 5 | Go-UPC | Barcodes | **Unverified** | Prices read ($74.95 to $795/mo); terms page refused twice |
| 6 | Wikidata GTIN (P3962) | Barcodes | **Ruled in (import)**, tiny | CC0, but only 3,157 GTINs (2,853 items) in all |
| - | Open Products Facts | Non-food products | **Ruled out for import**; look-up to measure only | ODbL (share-alike) |
| - | GS1 US / Verified by GS1 | Prefix owners, brand data | **Ruled out for now** | Site licence "personal, non-commercial use only"; API only through GS1 members |
| - | Best Buy API, Amazon PA-API | Retail catalog | **Ruled out** for the catalog | 72-hour and 24-hour cache limits; use only to sell their products |
| **Any kind** |||||
| - | AI web search (OpenAI) | Anything | **Suggestion only** (as planned) | $10 per 1,000 calls plus content tokens; citations must show as clickable links |

## The full table

"Store" means keeping facts on our shared release or work beyond a cache. "Bulk" means importing a dump or many
records at once. Prices are list prices on the page read.

| Source | Licence or terms, deciding clause | Store | Bulk | Show | Commercial | Cache limit | Credit | Rate, price | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **Wikidata** | [Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing): "All structured data (i.e. the main, Property, Lexeme, and EntitySchema namespaces) is released into the public domain" (CC0). Other namespaces CC BY-SA. Read 2026-12-04 | Yes | Yes ([dumps](https://www.wikidata.org/wiki/Wikidata:Database_download): weekly JSON, about 131 GiB compressed in Jan 2024) | Yes | Yes | None | None required | [Query service](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual): 60 s per query, 60 s processing a minute, 5 parallel, good User-Agent required | **Ruled in (import)**. Counts of values (query service, 2026-12-04): TMDB movie ID (P4947) 292,790 (292,681 items); TMDB TV ID (P4983) 68,791; ISBN-13 (P212) 378,490; GTIN (P3962) 3,157 (2,853 items) |
| **TMDB** | [API terms](https://www.themoviedb.org/api-terms-of-use) 2.A: commercial use "is only permitted under a separate written agreement between You and TMDB." 1.C: do not "Cache, for longer than 6 months, any information obtained through or from TMDB". Read 2026-12-04 | No, past 6 months; purge all on termination (1.D) | No | Yes, with credit | Only under a written agreement ("may be subject to... payment of fees"); [API for Business](https://www.themoviedb.org/api-for-business) gives no price, only a contact form | 6 months | Logo, less prominent than ours, and "uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB", "prominently" (section 3) | No number; bans "excessive" bandwidth | **Look-up only, facts not kept past 6 months; commercial agreement before the paid tier.** Also bans use "for training" AI |
| **TVmaze** | [API](https://www.tvmaze.com/api): "Use of the TVmaze API is licensed by CC BY-SA." Read 2026-12-04 | Only under CC BY-SA | Only under CC BY-SA | Yes, with a link back | Yes, if share-alike | None | Link back to TVmaze | 20 calls per 10 s per IP | **Ruled out** (share-alike) |
| **TheTVDB** | [API information](https://thetvdb.com/api-information): for "both commercial projects and to individual developers"; prices from sales. Read 2026-12-04 | Not stated | Not stated | Yes, with credit | Yes, with a licence | Not stated | "attribution with a direct link to TheTVDB.com must be displayed to end users viewing metadata" | Price not public | **Look-up only; ask for a quote** if TV season orders matter |
| **IMDb datasets** | [Non-commercial datasets](https://data.imdb.com/non-commercial-datasets/): "available ... for personal and non-commercial use." Read 2026-12-04 | No | No | No | No (licence via sales) | - | - | - | **Ruled out** (non-commercial). Wikidata carries IMDb IDs if we need the crosswalk |
| **Blu-ray.com** | [Legal notices](https://www.blu-ray.com/legal/): "You are not allowed to crawl our web site without our written consent." Manual scraping allowed if "not done "en masse"". RSS allowed. Read 2026-12-04 | No | No | No | No | - | - | No API, no feed of releases | **Ruled out** (ask them for a licence only if users' cards fall short) |
| **dvdcompare** | Site refused the fetch (403), 2026-12-04 | ? | ? | ? | ? | ? | ? | ? | **Unverified; ruled out until read** |
| **Open Library** | [FAQ](https://openlibrary.org/help/faq/using): "Our catalog was created by the generous donations of libraries who dedicated their data into the public domain." Contributions asked under CC0. [Licensing page](https://openlibrary.org/developers/licensing): Internet Archive "does not assert any new copyright". Read 2026-12-04 | Yes | Yes ([dumps](https://openlibrary.org/developers/dumps), monthly: editions about 9.2 GB, works about 2.9 GB) | Yes | Yes | None | None required; courtesy link asked for covers | [Covers API](https://openlibrary.org/dev/docs/api/covers): 100 requests per IP per 5 min by ISBN; "not for bulk download" | **Ruled in (import)** for data. Covers: look-up only (see B8). The licensing page also warns of "existing rights issues on some contributions" |
| **Library of Congress** | [MDS](https://www.loc.gov/cds/products/marcDist.php): MDSConnect "at no cost", "nearly 25 million MARC records" (2016 retrospective sets, UTF8 and XML), "made available primarily for research and development usage." No licence statement. Read 2026-12-04 | Probably | Yes | Probably | Probably | None | None stated | Big gzip files | **Ask a lawyer** (records made by federal staff are US government works; copy-cataloged records may not be) |
| **BookBrainz** | [Licensing](https://bookbrainz.org/licensing): "core data is licensed under the Creative Commons CC0 license"; "Other publically available data is licensed under the Creative Commons CC BY-SA license." Read 2026-12-04 | Core only | Core only | Yes | Core only | None | None for core | Small | **Ruled in (import), core only.** Size not checked |
| **Google Books API** | [Books API terms](https://developers.google.com/books/terms): "You may not charge users any fee for the use of your application", unless under a separate agreement or Google's written permission. Read 2026-12-04 | - | - | - | No (freemium charges) | - | - | - | **Ruled out** |
| **ISBNdb** | Page refused (403), 2026-12-04 | ? | ? | ? | ? | ? | ? | ? | **Unverified** (paid; not needed while Open Library covers books) |
| **IGDB** | [API docs](https://api-docs.igdb.com/): "free for **non-commercial** usage under the terms of the Twitch Developer Service Agreement"; "We offer commercial partnership for users with a commercial need". Read 2026-12-04 | Unverified (the Twitch agreement page would not render; forums quote a 24-hour storage rule) | No | Unverified | Only by partnership | Unverified | Unverified (reported: visible attribution for commercial partners) | 4 requests a second, 8 open | **Ask IGDB (commercial partnership)**; Wikidata carries IGDB IDs meanwhile |
| **MobyGames** | API page refused (403) twice, 2026-12-04. Search results say the key is free for not-for-profit use and commercial use means contacting them | ? | ? | ? | Probably no without a deal | ? | ? | ? | **Unverified** |
| **Redump** | Site refused connections twice, 2026-12-04 | ? | ? | ? | ? | ? | ? | ? | **Unverified; ruled out** (no licence found) |
| **No-Intro** | [Home](https://www.no-intro.org/): no licence or terms statement found. Read 2026-12-04 | No | No | No | No | - | - | - | **Ruled out** (no licence means all rights reserved) |
| **GameTDB** | Site refused (403) twice, 2026-12-04; a search found no named licence | ? | ? | ? | ? | ? | ? | ? | **Unverified; ruled out** until a licence is found |
| **MusicBrainz** | [Data licence](https://musicbrainz.org/doc/About/Data_License): "The core data of the database is licensed under the CC0"; the rest CC BY-NC-SA 3.0, and so is the Live Data Feed. Read 2026-12-04 | Core only | Core only | Yes | Core only | None | None for core | Not checked | **Ruled in (import), core only**, if albums are in scope. Which tables are core: their "Database" page, not read |
| **Discogs** | [Data dumps](https://data.discogs.com/): "This data is made available under the CC0 No Rights Reserved license" (releases, artists, labels, masters; monthly XML). Read 2026-12-04. [API terms](https://support.discogs.com/hc/en-us/articles/360009334593) refused (403) twice | Dumps yes; API unverified | Dumps yes | Yes | Dumps yes | None for dumps | None for dumps | - | **Ruled in (import) from the dumps**, if albums are in scope. API: unverified (search snippets say some API data is "Restricted Data", no commercial use) |
| **UPCitemdb** | [Terms](https://upcitemdb.com/terms): "limited, non-exclusive, non-transferable and terminable license", "solely for Customer's operations"; silent on storing, attribution, redistribution. On termination "Customer's rights under this Agreement will cease" (whether that reaches facts already stored is unclear). [API page](https://upcitemdb.com/api): offers data "cannot redistribute the information" (said of Amazon and eBay sales information). Read 2026-12-04 | **Not stated** | No | Yes (our own operation) | Paid plans exist; not stated otherwise | Not stated | None stated | [Plans](https://www.upcitemdb.com/wp/docs/main/development/plan/): free 100 a day (6 lookups a minute); DEV $99/mo, 20,000 a day; PRO $699/mo, 150,000 a day; overage $0.04 per 100 | **Look-up only; ask UPCitemdb in writing and a lawyer before keeping facts on shared releases** |
| **Barcode Lookup** | [Terms](https://www.barcodelookup.com/terms-and-conditions) section 4: on termination "you shall delete all Product Data previously provided to you (including any cached and backed up Product Data)." Section 7: images and descriptions "are the property of third parties". Read 2026-12-04 | No (deleted on termination) | No | Yes, while subscribed | Not stated | Until termination | None required | [API](https://www.barcodelookup.com/api): $99/mo for 5,000 calls up to $949/mo for 500,000; no free tier seen | **Look-up only, facts not kept** |
| **EAN-Search.org** | [API plans](https://www.ean-search.org/ean-database-api.html): "Search 1.3 billion products"; "Database downloads" in every plan. [Terms](https://www.ean-search.org/tos.html): silent on storing and reuse; "Most of the product data ... is supplied by third-party providers." Read 2026-12-04 | Not stated | "Database downloads" offered, terms silent | Not stated | Paid plans | Not stated | None stated | €1 first month then €9/mo (100 a month) to €149/mo (300,000 a month) | **Ask in writing before storing**; a candidate for a paid barcode source |
| **Go-UPC** | [Plans](https://go-upc.com/plans) read 2026-12-04: 74.95/mo (5,000 a month) to 795/mo (450,000 a month), currency not shown. Terms page refused connections twice | ? | ? | ? | ? | ? | ? | As read | **Unverified** |
| **Open Icecat** | [Fair use policy](https://iceclog.com/open-icecat-fair-use-policy/): users must "be fully compliant to the Open Content License Agreement" and include the "AS IS" disclaimer; AI-training scraping prohibited; fee over 1 million downloads a month. The licence itself sits behind a bot check (not read). Read 2026-12-04 | ? | ? | ? | ? | ? | "AS IS" disclaimer | Free to 1 million a month | **Unverified; ask** (brand-sponsored electronics data-sheets) |
| **Open Products Facts** | [Terms](https://world.openproductsfacts.org/terms-of-use) (shared by the Open Food Facts family): "available under the Open Database License"; images "Creative Commons Attribution ShareAlike". [ODbL summary](https://opendatacommons.org/licenses/odbl/summary/): an adapted database used publicly must be offered "under the ODbL." Read 2026-12-04 | No (share-alike) | No | Yes, with credit, if not stored | Yes, if share-alike | - | Licence named and link to the source | Not checked | **Ruled out for import; look-up only to measure coverage (RDB4), nothing kept** |
| **GS1 US** | [Terms](https://www.gs1us.org/terms-of-use): licence for "your personal, non-commercial use only"; "crawlers, scrapers, or any other automatic system ... is strictly prohibited"; Data Hub under a separate agreement. Read 2026-12-04. Verified by GS1 terms (PDF) refused (403) twice | No | No | No | No | - | - | API only "through their GS1 member organisation"; price not public | **Ruled out for now**; ask GS1 US for a quote only if prefix owners (brand names) become needed |
| **Best Buy API** | [Legal](https://developer.bestbuy.com/legal): no storing "except on a temporary basis not to exceed seventy-two (72) hours"; use "in connection with offers to sell or sales of our products"; games, CD, DVD and Blu-ray content excluded without an affiliate or signed agreement. Read 2026-12-04 | No | No | Only to sell Best Buy products | Only so | 72 hours | Attribute "as received from Best Buy" and logo | - | **Ruled out** for the catalog |
| **Amazon PA-API** | [Associates policies](https://affiliate-program.amazon.com/help/operating/policies) 2(h): non-image content cached "for up to 24 hours"; images not stored; ASINs may be stored "for an indefinite period"; 2(e) no "aggregating, analyzing, extracting, or repurposing". Read 2026-12-04 | No (ASINs only) | No | Only to send sales to Amazon | Only so | 24 hours | Per Associates rules | - | **Ruled out** for the catalog (it may still serve wishlist affiliate links, a separate question) |
| **AI web search (OpenAI)** | [Web search guide](https://developers.openai.com/api/docs/guides/tools-web-search): "you must show inline citations as prominent, clickable links." [Pricing](https://developers.openai.com/api/docs/pricing): "$10.00 / 1k calls + Search content tokens billed at model rates." Read 2026-12-04 | User-confirmed facts only | No | Yes, with citations | Yes | - | Citation links on the suggestion | $0.01 a search plus tokens | **Suggestion only**, as planned; each cited page's own terms still apply to what is kept |

## A3. Work and edition, as each source models it

Only what the sources read here show; RDB3 decides our model.

| Kind | Source | Work | Edition or release |
|---|---|---|---|
| Films, TV | TMDB | Movie; TV series (with seasons and episodes); collections | None: no physical releases or barcodes |
| Films, TV | Wikidata | Film and series items | Rare. The GTIN property's own note asks that a barcode "be moved to a seperate item about this specific release" (sic), so Wikidata wants releases as their own items, but has very few |
| Books | Open Library | Works dump | Editions dump (with ISBNs); we already follow this split |
| Books | Library of Congress | (none) | One MARC record per edition (not re-read in RDB1) |
| Music | Discogs | Master release | Release (the dump has both) |
| Music | MusicBrainz | Release group | Release (known model; not re-read in RDB1) |
| Games | IGDB | Game | Per-platform data: not read in RDB1 (pages refused); Wikidata links games to IGDB IDs |
| Durable goods | UPCitemdb, Barcode Lookup, EAN-Search, Go-UPC, Icecat | None | One product per barcode; no work level |

For durable goods the sources give no work level at all; a "work" for a toy or a tool (a product line or model)
would be ours to define (RDB3).

## B8. Cover images: whose, under what licence

None of the sources owns the cover art; studios, publishers and makers do. What the sources let us do:

| Source | What the terms say | Use |
|---|---|---|
| TMDB posters | Images are "TMDB Content" under the same API licence (commercial agreement, 6-month cache); not to be used "as an image hosting service" | Show by TMDB's URL under the agreement; do not copy into our storage |
| Open Library covers | No licence stated; the API is "intended for displaying covers on public facing websites and not for bulk download"; courtesy link asked | Show by Open Library's URL with a link; do not bulk-copy |
| Barcode Lookup | Images "are the property of third parties and not Barcode Lookup" | Do not keep |
| Amazon | Images may not be stored or cached | Out |
| Best Buy | 72-hour cache, for selling Best Buy products | Out |
| Open Products Facts | Images CC BY-SA, and other rights (designs, trademarks) "may still apply" | Out (share-alike) |
| Discogs | Unverified (API terms refused) | Out until read |
| Users' own photos | Owner-only today | Never moved onto a shared release without the owner's explicit choice and a licence grant (RDB3) |

Verdict: no source gives us cover art we may keep in a closed commercial catalog. The safe path is to show TMDB and
Open Library images by their own URLs, credited, under their terms, and never store them. Whether a user may
contribute a photo of a cover to a shared release (the art itself belongs to the publisher) is on the lawyer list.

## D1 to D3. Terms, share-alike and non-commercial

- **D1:** the full table above.
- **D2, share-alike sources (ruled out for import, by Ethan's decision):** TVmaze (CC BY-SA), Open Products Facts
  (ODbL, images CC BY-SA), BookBrainz's non-core data (CC BY-SA), Wikidata's non-data namespaces (CC BY-SA; the
  structured data is CC0). Nothing on this list is needed for films and TV: Wikidata and TMDB cover what TVmaze would.
- **D3, non-commercial sources:** IMDb datasets (ruled out), MusicBrainz supplementary data (CC BY-NC-SA, out),
  Google Books (no fees to users, out), GS1 US site data (out), IGDB and TMDB (non-commercial by default; each needs
  a commercial agreement before the paid tier). **TMDB is in use today**: the app is free while it is a class
  project, but an agreement is needed before any user pays. Ethan's call is when to ask TMDB for one.

## D6. Facts and expression: what we may keep

- **US law.** *Feist v. Rural* (1991): "Facts, whether alone or as part of a compilation, are not original and
  therefore may not be copyrighted"; a compilation's copyright "is thin" (only its original selection and
  arrangement). [Opinion](https://www.law.cornell.edu/supremecourt/text/499/340), read 2026-12-04. So bare facts
  (title, year, barcode, format, runtime, publisher) are free of copyright; synopses, descriptions, reviews and
  cover art are not.
- **EU law.** The database right protects a "substantial investment in obtaining, verifying or presenting the
  contents" for 15 years, against copying substantial parts "even if data is extracted and reconstructed piecemeal";
  "no database right exists in the United States." ([Summary](https://en.wikipedia.org/wiki/Database_right), read
  2026-12-04; the directive's own text did not load.) If Provenance serves EU users, repeated look-ups that rebuild
  a large part of a European source (EAN-Search's operator, Icecat) could matter.
- **Contracts still bind.** Facts being free of copyright does not cancel a licence we accepted to get them. TMDB
  (6 months, purge on termination), Barcode Lookup (delete on termination), Best Buy (72 h) and Amazon (24 h) set
  limits by contract. Whether those limits reach facts a user then confirms against the box in hand is the main
  lawyer question.
- **What we keep from a strict-terms look-up, until the lawyer answers:**
  1. The barcode itself (read from the user's item, not from the source).
  2. Facts the user confirms from the item in hand (title, edition, format, region as printed on the box), recorded
     as "user card", with the look-up source noted per fact (B3) so it can be removed if a source objects.
  3. The source's own ID (a TMDB or IGDB ID), as a pointer for later look-ups. TMDB's terms do not mention IDs;
     Amazon expressly allows keeping ASINs. Ask TMDB in writing.
  4. Never: synopses, descriptions, images, prices from retailers, or a source's answer stored as-is beyond its
     cache limit.

## E2. May a look-up's answer be stored on a shared release?

| Source | Store on a shared release? |
|---|---|
| Wikidata, Open Library, BookBrainz core, MusicBrainz core, Discogs dumps | **Yes** (public domain) |
| Library of Congress | Probably yes; **ask a lawyer** |
| TMDB | **No** past 6 months, and all purged if the licence ends. Today `work_from_catalog()` keeps TMDB titles and years on shared works indefinitely; RDB3 should move work facts to Wikidata (CC0) and keep only the TMDB ID, or get TMDB's written yes |
| UPCitemdb | **Not stated**; ask UPCitemdb in writing and a lawyer. Today `release_from_catalog()` already turns a UPCitemdb hit into a shared release (migration `20261126000000_barcode_lookup.sql`), so this is a live question, not only a future one. Until answered, RDB3 should plan to keep only the barcode and user-confirmed facts (D6) |
| Barcode Lookup | **No** (delete on termination) |
| EAN-Search, Go-UPC, Open Icecat, TheTVDB, IGDB | **Not stated or unverified**; ask before storing |
| Open Products Facts, TVmaze | **No** (share-alike) |
| Best Buy, Amazon | **No** (72 h and 24 h; ASINs excepted) |
| AI web search | Only facts a person confirms; the citation is kept as the source |

## F3. Required credits, and where they show

| Source | Required credit | Where |
|---|---|---|
| TMDB | TMDB logo (less prominent than ours) and "This product uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB." | "Prominently in or on" the app: done in U6 (`TmdbCredit.vue`, the About page); next to TMDB data too |
| TheTVDB | "attribution with a direct link to TheTVDB.com" | Wherever its metadata shows |
| TVmaze | Link back to TVmaze | Where its data shows (ruled out anyway) |
| Best Buy | "clearly and conspicuously attribute the source" plus logo | Ruled out |
| Open Icecat | The Open Icecat "AS IS" disclaimer | If ever used |
| AI web search | "inline citations as prominent, clickable links" | On the suggestion card, beside each suggested fact |
| IGDB, Discogs API, MobyGames | Unverified | Read before use |
| Wikidata, Open Library, BookBrainz core, MusicBrainz core, Discogs dumps, UPCitemdb, Barcode Lookup, EAN-Search | None required | A courtesy credit on the About page (Open Library is credited already; Open Library asks a courtesy link for covers) |

## What RDB3 and RDB4 need from this

**RDB3 (design):**

- Sources per fact (B3) are required, not optional: the verdicts above differ per source, and TMDB and Barcode
  Lookup can make us delete their data.
- A source registry with each source's licence class (public domain, look-up with time limit, look-up not kept,
  ruled out), so a script can purge one source.
- Work facts for films and TV from Wikidata (CC0), with TMDB IDs as pointers; TMDB answers held only in
  `catalog_cache` within 6 months.
- Contributor terms cover user-confirmed facts and any cover photo a user chooses to share.

**RDB4 (coverage eval) at $0, with no new keys:**

| Source | How | Kinds | Notes |
|---|---|---|---|
| UPCitemdb free trial | Existing `upc.py` path, cached, against the local database only (a hit makes a shared release) | All barcodes | 100 a day for the whole app; spread the set over days or measure a sample |
| Open Library | Existing ISBN look-up | Books | Free |
| Wikidata query service | SPARQL by GTIN (P3962) and ISBN-13 (P212), no key | All | Expect very few barcode hits (3,157 GTINs in all); send a proper User-Agent |
| Open Products Facts | Public read API by barcode, no key | Non-food goods | Measure only; keep its answers out of the catalog and out of the repo |
| Discogs dumps, MusicBrainz | Only if the labelled set has music | Music | Dumps are large; skip unless albums are in |
| TMDB | Not a barcode source | Films, TV | Measures work matching after the barcode step, not barcode coverage |

Not measurable at $0: Barcode Lookup (no free tier seen), EAN-Search (€1 trial), Go-UPC, UPCitemdb DEV, IGDB
(needs a Twitch account and key, which the app does not have), TheTVDB.

Nothing here blocks RDB3 or RDB4. The open question for RDB4's target (A5: 80% of Ethan's barcodes) is whether any
free source finds film and TV barcodes beyond UPCitemdb's 100 a day; the expected answer is no.

## Ask a lawyer

1. **Look-up facts on a shared release.** If a user scans a barcode, a look-up (UPCitemdb, TMDB) proposes a title,
   and the user confirms it against the box, may that fact stay on a shared release after the look-up's cache limit
   or after our subscription ends? (Feist says facts are free; the contract may still bind.)
2. **TMDB IDs and facts already stored** on shared works by `work_from_catalog()`, and UPCitemdb answers already
   stored on shared releases by `release_from_catalog()`: within those sources' terms or not?
3. **Library of Congress MDSConnect records**: public domain for commercial import, given "primarily for research
   and development usage" and records that may come from other libraries?
4. **Cover photos by users** on shared releases: fair use of the publisher's art, or not without a licence?
5. **EU database right** for EU users: does looking up many records from a European provider count as extracting a
   substantial part?
6. **Contributor terms** (already on Ethan's list): the grant that lets the catalog be opened later.

Questions for the sources themselves (in writing, before RDB5 imports or the paid tier): TMDB (commercial agreement,
price, storing IDs); UPCitemdb (may answers be kept on a shared catalog?); IGDB (commercial partnership); EAN-Search
(what "Database downloads" may be used for); TheTVDB (price).

## Not read, and why

dvdcompare, ISBNdb, MobyGames, GameTDB, Discogs API terms, GS1's Verified by GS1 terms (PDF): the site refused
automated reading (403). Redump and Go-UPC's terms: connection refused twice. Open Icecat's licence: behind a bot
check. The Twitch Developer Services Agreement: the page loaded without its text. The EU Database Directive: the
text did not load (a summary was read instead). Each such row is marked unverified above; none of their licences
is guessed.
