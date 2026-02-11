// React hookovi
import { useEffect, useMemo, useState } from "react";

// Router hookovi + Link + navigate za promjenu query parametara
import { Link, useLocation, useNavigate } from "react-router-dom";

// CSS
import "../App.css";

/**
 * Mapiranje query parametara u backend status vrijednosti.
 * Backend statusi (po tvom modelu/enumu): "new", "in_progress", "done", "spam"
 *
 * Napomena: ranije si imao "closed". Sad mapiramo "closed" -> "done" da ti
 * stari linkovi i query parametri ne puknu.
 */
const STATUS_MAP = {
  new: "new",
  progress: "in_progress",
  in_progress: "in_progress",

  // kompatibilnost: "closed" tretiramo kao backend "done"
  closed: "done",
  done: "done",

  spam: "spam",
};

/**
 * Folder query parametri.
 * - drafts: koristimo backend filter has_draft=1
 * - sent: još nema backend logike (npr. has_response=1), pa ostaje placeholder
 */
const FOLDER_MAP = {
  drafts: "drafts",
  sent: "sent",
};

/**
 * AI kategorije (1:1 s backend TextChoices).
 * Ključevi su vrijednosti iz URL-a (?ai=order_status),
 * vrijednosti su one koje backend vraća u mail.ai_category.
 */
const AI_CATEGORY_MAP = {
  all: null,

  uncategorized: "uncategorized",

  product_availability: "product_availability",
  quote_request: "quote_request",
  bulk_discount: "bulk_discount",
  product_recommendation: "product_recommendation",
  technical_product_question: "technical_product_question",

  order_problem: "order_problem",
  order_status: "order_status",

  complaint: "complaint",
  return_request: "return_request",

  invoice_documentation: "invoice_documentation",
  general_inquiry: "general_inquiry",

  spam: "spam",
  legal_sensitive: "legal_sensitive",
};

const AI_CATEGORY_OPTIONS = [
  { value: "all", label: "Sve kategorije" },

  { value: "uncategorized", label: "Nekategorizirano" },

  { value: "product_availability", label: "Dostupnost artikla" },
  { value: "quote_request", label: "Upit za ponudu / R1" },
  { value: "bulk_discount", label: "Količinski popust" },
  { value: "product_recommendation", label: "Savjet / preporuka proizvoda" },
  { value: "technical_product_question", label: "Tehničko pitanje o proizvodu" },

  { value: "order_problem", label: "Problem s narudžbom / webshopom" },
  { value: "order_status", label: "Status narudžbe / dostava" },

  { value: "complaint", label: "Reklamacija / neispravan proizvod" },
  { value: "return_request", label: "Povrat / odustanak" },

  { value: "invoice_documentation", label: "Računi i dokumentacija" },
  { value: "general_inquiry", label: "Općeniti / nejasni upiti" },

  { value: "spam", label: "Spam / nebitni mailovi" },
  { value: "legal_sensitive", label: "Pravni / osjetljivi slučajevi" },
];

const AI_CATEGORY_LABELS = {
  uncategorized: "Nekategorizirano",

  product_availability: "Dostupnost artikla",
  quote_request: "Upit za ponudu / R1",
  bulk_discount: "Količinski popust",
  product_recommendation: "Preporuka proizvoda",
  technical_product_question: "Tehničko pitanje",

  order_problem: "Problem s narudžbom",
  order_status: "Status narudžbe",

  complaint: "Reklamacija",
  return_request: "Povrat / odustanak",

  invoice_documentation: "Računi i dokumentacija",
  general_inquiry: "Općeniti upit",

  spam: "Spam",
  legal_sensitive: "Pravni slučaj",
};

/**
 * Priority opcije.
 * Pretpostavka: backend vraća "low" | "normal" | "high".
 */
const PRIORITY_OPTIONS = [
  { value: "all", label: "Sve" },
  { value: "low", label: "Low" },
  { value: "normal", label: "Normal" },
  { value: "high", label: "High" },
];

/**
 * Sort opcije (URL param: sort).
 */
const SORT_OPTIONS = [
  { value: "received_desc", label: "Najnovije prvo" },
  { value: "received_asc", label: "Najstarije prvo" },
  { value: "priority_desc", label: "Priority: high -> low" },
  { value: "confidence_desc", label: "AI confidence: visok -> nizak" },
];

function getParams(search) {
  return new URLSearchParams(search);
}

function setOrDeleteParam(params, key, value) {
  const v = (value ?? "").toString().trim();

  if (!v || v === "all") {
    params.delete(key);
  } else {
    params.set(key, v);
  }

  return params.toString();
}

function deleteParams(params, keys) {
  keys.forEach((k) => params.delete(k));
  return params.toString();
}

function parseMinConf(value) {
  const n = Number(value);
  if (Number.isNaN(n)) return null;
  if (n <= 0) return null;
  if (n > 1) return 1;
  return n;
}

/**
 * Filter chip bar.
 */
function FilterBar({ chips, onRemoveChip, onClearAll, disabled }) {
  if (!chips.length) return null;

  return (
    <div className="filterBar" style={disabled ? { opacity: 0.6 } : undefined}>
      <div className="filterChips">
        {chips.map((c) => (
          <button
            key={c.key}
            type="button"
            className="filterChip"
            title="Ukloni filter"
            onClick={() => onRemoveChip(c.key)}
            disabled={disabled}
          >
            <span className="filterChipText">{c.label}</span>
            <span className="filterChipX">x</span>
          </button>
        ))}
      </div>

      <button
        type="button"
        className="clearFiltersBtn"
        onClick={onClearAll}
        disabled={disabled}
      >
        Clear all
      </button>
    </div>
  );
}

export default function InboxPage() {
  const [mails, setMails] = useState([]);
  const [loading, setLoading] = useState(true);

  // Search input state (kontroliran, ali sinkan s URL parametrom q)
  const [searchTerm, setSearchTerm] = useState("");

  // UI state: prikaz naprednih filtera
  const [showFilters, setShowFilters] = useState(false);

  // Router helpers
  const location = useLocation();
  const navigate = useNavigate();

  /**
   * Čitanje query parametara iz URL-a.
   */
  const query = useMemo(() => {
    const params = getParams(location.search);

    const statusParam = (params.get("status") || "").toLowerCase();
    const folderParam = (params.get("folder") || "").toLowerCase();

    const qParam = params.get("q") || "";
    const sortParam = (params.get("sort") || "received_desc").toLowerCase();

    const aiParam = (params.get("ai") || "all").toLowerCase();
    const priorityParam = (params.get("priority") || "all").toLowerCase();

    const minConfParamRaw = params.get("min_conf");
    const minConfParam =
      minConfParamRaw !== null ? parseMinConf(minConfParamRaw) : null;

    return {
      statusParam,
      folderParam,
      qParam,
      sortParam,
      aiParam,
      priorityParam,
      minConfParam,
    };
  }, [location.search]);

  /**
   * Normalizacija query parametara u vrijednosti koje koristimo u filterima.
   */
  const statusForFilter = STATUS_MAP[query.statusParam] || null;
  const folderForFilter = FOLDER_MAP[query.folderParam] || null;

  const aiCategoryForFilter = AI_CATEGORY_MAP[query.aiParam] ?? null;
  const priorityForFilter =
    query.priorityParam === "all" ? null : query.priorityParam;

  const sortForFilter = SORT_OPTIONS.some((o) => o.value === query.sortParam)
    ? query.sortParam
    : "received_desc";

  const minConfForFilter = query.minConfParam;

  const filtersDisabled = false;

  useEffect(() => {
    if (filtersDisabled) {
      setShowFilters(false);
    }
  }, [filtersDisabled]);

  /**
   * Sinkanje URL search parametra q u lokalni state (input).
   */
  useEffect(() => {
    setSearchTerm(query.qParam);
  }, [query.qParam]);

  /**
   * Dohvat mailova s backend-a.
   *
   * - Normal view (status tabovi): dohvatimo samo taj status (npr. ?status=new)
   * - Draftovi folder: dohvatimo samo mailove s draftom (?has_draft=1)
   *
   * Napomena: Napredne filtere (ai/priority/min_conf/q/sort) i dalje radimo u frontendu,
   * ali baza liste dolazi s backend-a (manji payload + Draftovi rade kako treba).
   */
  useEffect(() => {
    const loadMails = async () => {
      try {
        setLoading(true);

        const baseUrl = "http://127.0.0.1:8000/api/emails/";
        const params = new URLSearchParams();

        // Folder logika
        if (folderForFilter === "drafts") {
          // Draftovi: backend filter
          params.set("has_draft", "1");
        } else if (folderForFilter === "sent") {
          // Sent: backend filter (mailovi koji imaju response)
          params.set("has_response", "1");
        } else if (!folderForFilter) {
          // Status tabovi: ako nema status parametra, default je "new"
          const effectiveStatus = statusForFilter || "new";
          params.set("status", effectiveStatus);
        } else {
          // neki drugi folder koji ne podržavamo
          setMails([]);
          return;
        }

        const url = `${baseUrl}?${params.toString()}`;

        const res = await fetch(url);
        if (!res.ok) throw new Error("Server vratio grešku");

        const data = await res.json();
        setMails(data);
      } catch (error) {
        console.error("Dogodila se greška:", error.message);
      } finally {
        setLoading(false);
      }
    };

    loadMails();
  }, [folderForFilter, statusForFilter]);

  /**
   * Akcije za upis u URL (jedno mjesto, konzistentno).
   */
  const updateQueryParam = (key, value) => {
    const params = getParams(location.search);
    const nextSearch = setOrDeleteParam(params, key, value);
    navigate({ pathname: location.pathname, search: nextSearch });
  };

  const removeQueryParam = (key) => {
    const params = getParams(location.search);
    params.delete(key);
    navigate({ pathname: location.pathname, search: params.toString() });
  };

  const clearAllFilters = () => {
    const params = getParams(location.search);

    // Ne diramo folder/status jer su "navigacija",
    // brišemo samo filtere koji su dio filter sustava.
    const nextSearch = deleteParams(params, [
      "q",
      "ai",
      "priority",
      "min_conf",
      "sort",
    ]);
    navigate({ pathname: location.pathname, search: nextSearch });
  };

  /**
   * Dinamički naslov stranice.
   */
  const pageTitle = useMemo(() => {
    if (folderForFilter === "drafts") return "Draftovi";
    if (folderForFilter === "sent") return "Poslano";

    const s = statusForFilter || "new";
    if (s === "new") return "Inbox";
    if (s === "in_progress") return "U obradi";
    if (s === "done") return "Zatvoreno";
    if (s === "spam") return "Spam";

    return "Inbox";
  }, [folderForFilter, statusForFilter]);

  /**
   * Glavna logika filtriranja mailova.
   * Napomena: status/folder već su suženi preko backenda (fetch),
   * ovdje radimo samo napredne filtre + sort.
   */
  const filteredMails = useMemo(() => {
    let result = mails;

    // AI kategorija
    if (aiCategoryForFilter) {
      result = result.filter(
        (m) => (m.ai_category || "uncategorized") === aiCategoryForFilter
      );
    }

    // Priority
    if (priorityForFilter) {
      result = result.filter(
        (m) => (m.priority || "").toLowerCase() === priorityForFilter
      );
    }

    // Min confidence
    if (minConfForFilter !== null) {
      result = result.filter((m) => {
        const c = Number(m.ai_confidence);
        const conf = Number.isNaN(c) ? 0 : c;
        return conf >= minConfForFilter;
      });
    }

    // Search
    const q = (query.qParam || "").trim().toLowerCase();
    if (q) {
      result = result.filter((m) => {
        const subject = (m.subject || "").toLowerCase();
        const sender = (m.sender_email || "").toLowerCase();
        return subject.includes(q) || sender.includes(q);
      });
    }

    // Sort
    const sorted = [...result];

    if (sortForFilter === "received_desc" || sortForFilter === "received_asc") {
      sorted.sort((a, b) => {
        const da = new Date(a.received_at || a.created_at || 0).getTime();
        const db = new Date(b.received_at || b.created_at || 0).getTime();
        return sortForFilter === "received_desc" ? db - da : da - db;
      });
    }

    if (sortForFilter === "priority_desc") {
      const rank = { high: 3, normal: 2, low: 1 };
      sorted.sort((a, b) => {
        const ra = rank[(a.priority || "").toLowerCase()] || 0;
        const rb = rank[(b.priority || "").toLowerCase()] || 0;
        return rb - ra;
      });
    }

    if (sortForFilter === "confidence_desc") {
      sorted.sort((a, b) => {
        const ca = Number(a.ai_confidence);
        const cb = Number(b.ai_confidence);
        const va = Number.isNaN(ca) ? 0 : ca;
        const vb = Number.isNaN(cb) ? 0 : cb;
        return vb - va;
      });
    }

    return sorted;
  }, [
    mails,
    aiCategoryForFilter,
    priorityForFilter,
    minConfForFilter,
    sortForFilter,
    query.qParam,
  ]);

  /**
   * Chips koji se prikazuju iznad liste.
   */
  const activeChips = useMemo(() => {
    const chips = [];

    if (query.qParam && query.qParam.trim()) {
      chips.push({ key: "q", label: `search: ${query.qParam.trim()}` });
    }

    if (aiCategoryForFilter) {
      chips.push({ key: "ai", label: `ai: ${aiCategoryForFilter}` });
    }

    if (priorityForFilter) {
      chips.push({ key: "priority", label: `priority: ${priorityForFilter}` });
    }

    if (minConfForFilter !== null) {
      chips.push({ key: "min_conf", label: `min conf: ${minConfForFilter}` });
    }

    if (sortForFilter && sortForFilter !== "received_desc") {
      chips.push({ key: "sort", label: `sort: ${sortForFilter}` });
    }

    return chips;
  }, [
    query.qParam,
    aiCategoryForFilter,
    priorityForFilter,
    minConfForFilter,
    sortForFilter,
  ]);

  /**
   * Label za empty state poruke.
   */
  const activeLabel = useMemo(() => {
    if (folderForFilter) return `folder=${folderForFilter}`;

    const s = statusForFilter || "new";
    return `status=${s}`;
  }, [folderForFilter, statusForFilter]);

  return (
    <div className="inboxPage">
      {/* HEADER */}
      <div className="pageHeader">
        <div className="headerLeft">
          <h1 className="pageTitle">{pageTitle}</h1>
        </div>

        <div className="headerRight">
          {/* Search input: pišemo u URL param q */}
          <input
            className="searchInput"
            placeholder="Search subject or sender..."
            value={searchTerm}
            disabled={filtersDisabled}
            onChange={(e) => {
              const next = e.target.value;
              setSearchTerm(next);
              updateQueryParam("q", next);
            }}
          />

          {/* Sort dropdown */}
          <select
            className="sortSelect"
            value={sortForFilter}
            disabled={filtersDisabled}
            onChange={(e) => updateQueryParam("sort", e.target.value)}
          >
            {SORT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          {/* Toggle advanced filters */}
          <button
            type="button"
            className="filtersToggleBtn"
            disabled={filtersDisabled}
            onClick={() => setShowFilters((v) => !v)}
          >
            Filters
          </button>

          {/* Clear filteri (ne dira status/folder) */}
          <button
            type="button"
            className="clearFiltersBtn"
            disabled={filtersDisabled}
            onClick={clearAllFilters}
          >
            Clear
          </button>
        </div>
      </div>

      {/* FILTER BAR (chipovi) */}
      <FilterBar
        chips={activeChips}
        onRemoveChip={(key) => removeQueryParam(key)}
        onClearAll={clearAllFilters}
        disabled={filtersDisabled}
      />

      {/* ADVANCED FILTERS PANEL */}
      {showFilters && !filtersDisabled && (
        <div className="filtersPanel">
          <div className="filtersRow">
            <div className="filterField">
              <label className="filterLabel">AI kategorija</label>
              <select
                className="filterSelect"
                value={query.aiParam || "all"}
                onChange={(e) => updateQueryParam("ai", e.target.value)}
              >
                {AI_CATEGORY_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="filterField">
              <label className="filterLabel">Priority</label>
              <select
                className="filterSelect"
                value={query.priorityParam || "all"}
                onChange={(e) => updateQueryParam("priority", e.target.value)}
              >
                {PRIORITY_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="filterField">
              <label className="filterLabel">Min AI confidence (0-1)</label>
              <input
                className="filterInput"
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={minConfForFilter !== null ? minConfForFilter : ""}
                placeholder="npr. 0.70"
                onChange={(e) => {
                  const raw = e.target.value;

                  // Prazno polje = makni filter
                  if (!raw) {
                    updateQueryParam("min_conf", "all");
                    return;
                  }

                  const parsed = parseMinConf(raw);
                  if (parsed === null) {
                    updateQueryParam("min_conf", "all");
                    return;
                  }

                  updateQueryParam("min_conf", parsed.toString());
                }}
              />
            </div>
          </div>
        </div>
      )}

      {/* LOADING */}
      {loading && <div style={{ padding: 16, color: "#666" }}>Učitavanje...</div>}


      {/* EMPTY STATE */}
      {!loading && folderForFilter !== "sent" && filteredMails.length === 0 && (
        <div style={{ padding: 16, color: "#666" }}>
          Nema mailova za: <b>{activeLabel}</b>
        </div>
      )}

      {/* LISTA MAILOVA */}
      <div className="mailList">
        {filteredMails.map((mail) => {
          const aiKey = mail.ai_category || "uncategorized";
          const aiLabel = AI_CATEGORY_LABELS[aiKey] || "Nekategorizirano";

          return (
            <Link key={mail.id} to={`/emails/${mail.id}`} className="mailRowLink">
              <div className="mailRow">
                <div className="mailMain">
                  <div className="mailSubject">{mail.subject}</div>
                  <div className="mailMeta">
                    Poslao: <span className="mailSender">{mail.sender_email}</span>
                  </div>
                </div>

                <div className="mailSide">
                  <span className="badge">{mail.status}</span>
                  <span className="badge">{mail.priority}</span>
                  <span className={`badge badge--ai-${aiKey}`}>{aiLabel}</span>

                  {"ai_confidence" in mail ? (
                    <span className="badge">
                      {Number.isFinite(Number(mail.ai_confidence))
                        ? Number(mail.ai_confidence).toFixed(2)
                        : "0.00"}
                    </span>
                  ) : null}
                </div>
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
