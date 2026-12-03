"use client";

import { useEffect, useMemo, useState } from "react";
import { apiRequest } from "../lib/api";
import { BrandMark, Icon, SearchableMultiSelect, SearchableSelect, ThemeToggle, useStoredTheme } from "../components";

const NAV = [
  ["Explore India", "explore"],
  ["Destination Guide", "map"],
  ["AI Discover", "search"],
  ["Plan My Trip", "route"],
  ["Hotels & Stays", "hotel"],
  ["Travel Services", "bus"],
  ["My Wishlist", "bookmark"],
  ["About", "info"],
];

const TAJ_PHOTO = {
  image_url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8d/Taj_Mahal_-_Agra%2C_India.jpg/960px-Taj_Mahal_-_Agra%2C_India.jpg",
  source_url: "https://commons.wikimedia.org/wiki/File:Taj_Mahal_-_Agra,_India.jpg",
  license: "CC BY-SA 4.0",
  license_url: "https://creativecommons.org/licenses/by-sa/4.0/",
  artist: "Siva301in",
  subject: "Taj Mahal, Agra"
};

const EXPERIENCE_CARDS = [
  { title: "Heritage & History", copy: "Forts, palaces, monuments and living history.", icon: "building", interests: ["Historical", "Architectural", "Cultural"] },
  { title: "Spiritual Journeys", copy: "Temples, monasteries and sacred places.", icon: "compass", interests: ["Religious", "Spiritual"] },
  { title: "Nature Escapes", copy: "Lakes, hills, waterfalls and scenic places.", icon: "leaf", interests: ["Nature", "Scenic", "Botanical"] },
  { title: "Wildlife Trails", copy: "National parks, sanctuaries and biodiversity.", icon: "image", interests: ["Wildlife", "Environmental", "Nature"] },
  { title: "Adventure Seekers", copy: "Trekking, outdoor activities and exploration.", icon: "route", interests: ["Adventure", "Trekking", "Sports"] },
  { title: "Culture & Local Life", copy: "Art, food, markets and cultural places.", icon: "star", interests: ["Cultural", "Food", "Shopping", "Artistic"] },
];

function money(value) {
  if (value === null || value === undefined || value === "") return "Price not listed";
  const number = Number(value);
  return Number.isFinite(number) ? `₹${number.toLocaleString("en-IN", { maximumFractionDigits: 0 })}` : "Price not listed";
}

function PhotoCredit({ photo }) {
  if (!photo) return null;
  return <div className="photo-credit">Photo: {photo.artist || "Wikimedia Commons contributor"} · <a href={photo.license_url} target="_blank" rel="noreferrer">{photo.license || "Reuse licence"}</a> · <a href={photo.source_url} target="_blank" rel="noreferrer">Source file <Icon name="external" size={11}/></a></div>;
}

function Notice({ kind = "info", children }) {
  return <div className={`notice notice-${kind}`} role="status">{children}</div>;
}

function EmptyState({ icon = "database", title, children }) {
  return <div className="empty-state"><div className="empty-icon"><Icon name={icon} size={23}/></div><h3>{title}</h3><p>{children}</p></div>;
}

function Metric({ label, value, icon }) {
  return <div className="metric-card"><span className="metric-icon"><Icon name={icon || "info"} size={17}/></span><div><span className="metric-label">{label}</span><strong>{value ?? "—"}</strong></div></div>;
}

function ResultCard({ item, index, onSave, onLoadPhotos, photos }) {
  const name = item.attraction_name || "Unnamed attraction";
  return <article className="result-card">
    <div className="result-topline"><span className="result-number">{String(index + 1).padStart(2, "0")}</span><span className="match-pill">{(Number(item.similarity_score || 0) * 100).toFixed(1)}% text match</span></div>
    <h3>{name}</h3>
    <p className="muted-line">{item.city}, {item.state} · {item.attraction_type || "Attraction"} · {item.significance || "Category not listed"}</p>
    {photos?.length > 0 && <><div className="mini-gallery">{photos.slice(0, 3).map((photo) => <a key={photo.image_url} href={photo.source_url} target="_blank" rel="noreferrer" title={photo.subject || name}><img src={photo.image_url} alt={photo.subject || name}/></a>)}</div><div className="gallery-credits">{photos.slice(0, 3).map((photo) => <span key={`${photo.image_url}-credit`}>{photo.artist || "Commons contributor"} · {photo.license || "Licence"}</span>)}</div></>}
    <div className="result-metrics">
      <div><span>Source rating</span><b>{item.google_rating ? `${Number(item.google_rating).toFixed(1)}/5` : "Not listed"}</b></div>
      <div><span>Entry fee</span><b>{money(item.entrance_fee_inr)}</b></div>
      <div><span>Visit duration</span><b>{item.visit_duration_hours ? `${item.visit_duration_hours} hrs` : "Not listed"}</b></div>
      <div><span>Best time</span><b>{item.best_time_to_visit || "Not listed"}</b></div>
    </div>
    <div className="card-actions"><button className="button button-secondary button-small" onClick={() => onLoadPhotos(item)}><Icon name="image" size={15}/> {photos?.length ? "Refresh photos" : "Find photos"}</button><button className="button button-quiet button-small" onClick={() => onSave(item)}><Icon name="bookmark" size={15}/> Save place</button></div>
  </article>;
}

export default function HomePage() {
  const [theme, toggleTheme] = useStoredTheme();
  const [page, setPage] = useState("Explore India");
  const [readiness, setReadiness] = useState(null);
  const [catalog, setCatalog] = useState(null);
  const [destinations, setDestinations] = useState([]);
  const [globalError, setGlobalError] = useState("");
  const [busy, setBusy] = useState(false);
  const [wishlists, setWishlists] = useState({ attractions: [], hotels: [], itinerary: null });

  // Discover form
  const [interests, setInterests] = useState(["Historical", "Nature"]);
  const [types, setTypes] = useState([]);
  const [keywords, setKeywords] = useState("");
  const [state, setState] = useState("Any state");
  const [city, setCity] = useState("Any city");
  const [visitTime, setVisitTime] = useState("Any time");
  const [budgetEnabled, setBudgetEnabled] = useState(false);
  const [budget, setBudget] = useState("500");
  const [includeUnknown, setIncludeUnknown] = useState(false);
  const [topN, setTopN] = useState("6");
  const [recommendations, setRecommendations] = useState([]);
  const [photoGalleries, setPhotoGalleries] = useState({});

  // Destination Guide
  const [guideDestination, setGuideDestination] = useState("");
  const [guideDetail, setGuideDetail] = useState(null);
  const [weatherData, setWeatherData] = useState(null);
  const [weatherBusy, setWeatherBusy] = useState(false);

  // Trip planner
  const [tripDays, setTripDays] = useState("2");
  const [placesPerDay, setPlacesPerDay] = useState("2");
  const [itinerary, setItinerary] = useState(null);

  // Hotel directory
  const [hotelState, setHotelState] = useState("Any state");
  const [hotelCity, setHotelCity] = useState("Any city");
  const [hotelSearch, setHotelSearch] = useState("");
  const [hotelSources, setHotelSources] = useState([]);
  const [hotelSourceOptions, setHotelSourceOptions] = useState([]);
  const [hotelUsePrice, setHotelUsePrice] = useState(false);
  const [hotelMaxPrice, setHotelMaxPrice] = useState("10000");
  const [hotelMinRating, setHotelMinRating] = useState("0");
  const [hotelResults, setHotelResults] = useState(null);

  // Provider directory
  const [providerState, setProviderState] = useState("Any state");
  const [providerCity, setProviderCity] = useState("Any city");
  const [providerType, setProviderType] = useState("All categories");
  const [providerSearch, setProviderSearch] = useState("");
  const [providerResults, setProviderResults] = useState(null);

  useEffect(() => {
    try {
      const saved = JSON.parse(window.localStorage.getItem("ite-wishlist") || "{}");
      setWishlists({ attractions: saved.attractions || [], hotels: saved.hotels || [], itinerary: saved.itinerary || null });
    } catch { /* Keep an empty local wishlist if storage was malformed. */ }
  }, []);

  useEffect(() => {
    window.localStorage.setItem("ite-wishlist", JSON.stringify(wishlists));
  }, [wishlists]);

  useEffect(() => {
    let alive = true;
    async function loadInitialState() {
      try {
        const status = await apiRequest("/readiness");
        if (!alive) return;
        setReadiness(status);
        if (status.data_ready) {
          const [meta, destinationList, summary] = await Promise.all([
            apiRequest("/catalog"), apiRequest("/destinations"), apiRequest("/overview")
          ]);
          if (!alive) return;
          setCatalog({ ...meta, overview: summary });
          setDestinations(destinationList.items || []);
          setHotelSources(summary.hotel_sources || []);
          setHotelSourceOptions(summary.hotel_sources || []);
          if (destinationList.items?.length) {
            const first = destinationList.items[0];
            setGuideDestination(`${first.state}|||${first.city}`);
          }
        }
      } catch (error) {
        if (alive) setGlobalError(error.message || "Could not connect to the API.");
      }
    }
    loadInitialState();
    return () => { alive = false; };
  }, []);

  const cityOptions = useMemo(() => {
    if (!catalog) return [];
    return destinations.filter((item) => state === "Any state" || item.state === state);
  }, [catalog, destinations, state]);

  const guideOptions = useMemo(() => destinations.map((item) => ({ value: `${item.state}|||${item.city}`, label: `${item.city}, ${item.state}`, ...item })), [destinations]);
  const hotelLocations = catalog?.hotel_locations || [];
  const providerLocations = catalog?.provider_locations || [];

  async function loadWeather() {
    if (!guideDetail) return;
    setWeatherBusy(true); setGlobalError("");
    try {
      const params = new URLSearchParams({ city: guideDetail.city, state: guideDetail.state });
      setWeatherData(await apiRequest(`/weather?${params.toString()}`));
    } catch (error) { setWeatherData(null); setGlobalError(error.message); }
    finally { setWeatherBusy(false); }
  }

  function updateWishlist(bucket, item) {
    const id = String(item.attraction_id || item.Hotel_ID || `${item.attraction_name}-${item.city}`);
    setWishlists((current) => {
      const list = current[bucket] || [];
      if (list.some((saved) => String(saved.id) === id)) return current;
      const entry = bucket === "attractions"
        ? { id, name: item.attraction_name, city: item.city, state: item.state, type: item.attraction_type, rating: item.google_rating }
        : { id, name: item.Hotel_Name, city: item.City, state: item.State, type: item.Property_Type, rating: item.Rating_5_Scale, price: item.Price_Per_Night_INR, source: item.Source_Platform };
      return { ...current, [bucket]: [...list, entry] };
    });
  }

  function removeWishlist(bucket, id) {
    setWishlists((current) => ({ ...current, [bucket]: current[bucket].filter((item) => String(item.id) !== String(id)) }));
  }

  // Save the latest generated trip draft in the browser-backed wishlist.
  function saveItineraryDraft() {
    if (!itinerary || !Array.isArray(itinerary.days) || itinerary.days.length === 0) return;
    setWishlists((current) => ({
      ...current,
      itinerary: { ...itinerary, saved_at: new Date().toISOString() }
    }));
  }

  function removeItineraryDraft() {
    setWishlists((current) => ({ ...current, itinerary: null }));
  }

  async function runRecommendations(event) {
    event?.preventDefault();
    setBusy(true); setGlobalError("");
    try {
      const result = await apiRequest("/recommendations", {
        method: "POST",
        body: JSON.stringify({
          interests, attraction_types: types, keywords, preferred_time: visitTime,
          state, city, max_budget: budgetEnabled ? Number(budget) : null,
          include_unknown_cost: includeUnknown, top_n: Number(topN)
        })
      });
      setRecommendations(result.items || []);
      setPhotoGalleries({});
    } catch (error) {
      setGlobalError(error.message);
      setRecommendations([]);
    } finally { setBusy(false); }
  }

  async function loadGallery(item) {
    const key = String(item.attraction_id || item.attraction_name);
    setPhotoGalleries((current) => ({ ...current, [key]: current[key] || [] }));
    try {
      const params = new URLSearchParams({ attraction_name: item.attraction_name, city: item.city || "", state: item.state || "" });
      const response = await apiRequest(`/photos/gallery?${params.toString()}`);
      setPhotoGalleries((current) => ({ ...current, [key]: response.items || [] }));
    } catch (error) { setGlobalError(error.message); }
  }

  async function loadGuide(event) {
    event?.preventDefault();
    if (!guideDestination) return;
    const [selectedState, selectedCity] = guideDestination.split("|||");
    setBusy(true); setGlobalError("");
    try {
      const response = await apiRequest(`/destinations/${encodeURIComponent(selectedState)}/${encodeURIComponent(selectedCity)}`);
      setGuideDetail(response);
    } catch (error) { setGuideDetail(null); setGlobalError(error.message); }
    finally { setBusy(false); }
  }

  async function makeItinerary(event) {
    event.preventDefault(); setBusy(true); setGlobalError("");
    try {
      const response = await apiRequest("/itinerary", {
        method: "POST",
        body: JSON.stringify({ interests, attraction_types: types, keywords, preferred_time: visitTime, state, city,
          max_budget: budgetEnabled ? Number(budget) : null, include_unknown_cost: includeUnknown, top_n: Number(topN),
          number_of_days: Number(tripDays), attractions_per_day: Number(placesPerDay) })
      });
      setItinerary(response);
    } catch (error) { setItinerary(null); setGlobalError(error.message); }
    finally { setBusy(false); }
  }

  async function searchHotels(event) {
    event.preventDefault(); setBusy(true); setGlobalError("");
    try {
      const params = new URLSearchParams({ state: hotelState, city: hotelCity, search: hotelSearch, use_price: String(hotelUsePrice), max_price: hotelMaxPrice, min_rating: hotelMinRating, page_size: "24" });
      if (hotelSources.length) hotelSources.forEach((source) => params.append("sources", source));
      else params.append("sources", "__none__");
      setHotelResults(await apiRequest(`/hotels?${params.toString()}`));
    } catch (error) { setHotelResults(null); setGlobalError(error.message); }
    finally { setBusy(false); }
  }

  async function searchProviders(event) {
    event.preventDefault(); setBusy(true); setGlobalError("");
    try {
      const params = new URLSearchParams({ state: providerState, city: providerCity, service_type: providerType, q: providerSearch, page_size: "24" });
      setProviderResults(await apiRequest(`/providers?${params.toString()}`));
    } catch (error) { setProviderResults(null); setGlobalError(error.message); }
    finally { setBusy(false); }
  }

  const activeNav = NAV.find(([label]) => label === page) || NAV[0];
  const dataReady = Boolean(readiness?.data_ready);

  return <div className="app-shell" data-theme={theme}>
    <aside className="sidebar">
      <div className="sidebar-brand"><BrandMark/><div><strong>India Tourism Explorer</strong><span>DISCOVER · PLAN · EXPERIENCE</span></div></div>
      <div className="sidebar-kicker">YOUR JOURNEY</div>
      <div className="sidebar-section-title">MAIN MENU</div>
      <nav className="side-nav" aria-label="Main navigation">
        {NAV.map(([label, icon]) => <button key={label} type="button" className={`nav-item ${page === label ? "active" : ""}`} aria-current={page === label ? "page" : undefined} onClick={() => { setPage(label); setGlobalError(""); }}>
          <span className="nav-icon"><Icon name={icon} size={19}/></span><span>{label}</span>
        </button>)}
      </nav>
      <div className="sidebar-bottom"><span className="live-dot"/> Discovery-first travel planning <small>Historical data · No live bookings</small></div>
    </aside>

    <main className="main-area">
      <header className="site-header">
        <div className="masthead-brand"><div><span className="masthead-eyebrow">INDIA / TRAVEL DISCOVERY</span><h1>{page}</h1></div></div>
        <div className="header-right"><p>Explore first. Plan when you are ready.</p><ThemeToggle theme={theme} onToggle={toggleTheme}/></div>
      </header>
      <div className="status-row"><span>Student ML project</span><span className="status-separator"/> Historical snapshots <span className="status-separator"/> No live booking or availability</div>

      {globalError && <div className="page-notice notice-error"><Icon name="info" size={18}/><span>{globalError}</span><button onClick={() => setGlobalError("")} aria-label="Dismiss"><Icon name="close" size={16}/></button></div>}
      {!dataReady && <div className="page-notice notice-warning"><Icon name="database" size={18}/><span>{readiness ? `API is reachable, but the tourism datasets are not connected yet. Missing: ${(readiness.missing_files || []).join(", ")}.` : "Connect the FastAPI service to load the tourism catalogues."} The migration bundle deliberately keeps CSV datasets out of GitHub.</span></div>}

      {page === "Explore India" && <>
        <section className="home-hero" aria-labelledby="home-title">
          <div className="hero-copy">
            <div className="eyebrow">A FIELD GUIDE TO INDIA</div>
            <h2 id="home-title">There is more than one way to see India.</h2>
            <p>Begin with a city, a landscape or a story. Browse attraction records, compare source details and use explainable recommendations to find places worth exploring.</p>
            <div className="hero-meta"><span>Attraction discovery</span><b>·</b><span>Interest-based matches</span><b>·</b><span>Day-wise planning</span></div>
            <button className="button button-primary" onClick={() => setPage("AI Discover")}>Find places to explore <Icon name="arrow" size={16}/></button>
          </div>
          <figure className="hero-photo-wrap">
            <img className="hero-photo" src={TAJ_PHOTO.image_url} alt="Taj Mahal and reflecting pool in Agra"/>
            <figcaption><PhotoCredit photo={TAJ_PHOTO}/></figcaption>
          </figure>
        </section>
        <nav className="quick-actions" aria-label="Start exploring">
          <button onClick={() => setPage("Destination Guide")}><Icon name="map"/>Browse destinations<Icon name="arrow" size={14}/></button>
          <button onClick={() => setPage("Plan My Trip")}><Icon name="route"/>Draft an itinerary<Icon name="arrow" size={14}/></button>
          <button onClick={() => setPage("Hotels & Stays")}><Icon name="hotel"/>Compare stays<Icon name="arrow" size={14}/></button>
        </nav>
        <section className="section-block"><div className="section-heading"><div><span className="eyebrow">A PLACE TO BEGIN</span><h2>Follow an interest</h2><p>Choose a subject and carry it into the recommendation filters.</p></div><button className="text-link" onClick={() => setPage("AI Discover")}>All discovery filters <Icon name="arrow" size={14}/></button></div>
          <div className="experience-grid">{EXPERIENCE_CARDS.map((item, index) => <button className="experience-card" key={item.title} onClick={() => { setInterests(item.interests); setPage("AI Discover"); }}><span className="experience-index">{String(index + 1).padStart(2, "0")}</span><span className="experience-icon"><Icon name={item.icon} size={18}/></span><span className="experience-copy"><strong>{item.title}</strong><p>{item.copy}</p></span><span className="experience-link">Explore <Icon name="arrow" size={13}/></span></button>)}</div>
        </section>
        <section className="section-block overview-strip"><div className="section-heading"><div><span className="eyebrow">THE PROJECT CATALOGUE</span><h2>The records behind the recommendations</h2></div></div>
          {dataReady && catalog?.overview ? <div className="metric-grid"><Metric label="Attractions" value={catalog.overview.attractions.toLocaleString("en-IN")} icon="map"/><Metric label="Hotel records" value={catalog.overview.hotels.toLocaleString("en-IN")} icon="hotel"/><Metric label="Travel providers" value={catalog.overview.providers.toLocaleString("en-IN")} icon="bus"/><Metric label="Priced hotel records" value={catalog.overview.hotels_with_source_price.toLocaleString("en-IN")} icon="database"/></div> : <div className="soft-panel">The catalogue will appear here once the private CSV data source is configured. No sample counts are substituted.</div>}
        </section>
      </>}

      {page === "AI Discover" && <section className="page-content"><PageHeading eyebrow="PERSONALISED DISCOVERY" title="Find places that fit your travel style" copy="The recommendation engine ranks attraction text profiles with TF-IDF and cosine similarity, then applies your selected filters."/>
        {!dataReady ? <EmptyState title="Tourism data is not connected yet">Connect the three cleaned CSV files to the API. The recommender is ready, but it won't return made-up recommendations.</EmptyState> : <form className="filter-panel" onSubmit={runRecommendations}>
          <div className="form-grid two discover-select-grid">
            <SearchableMultiSelect id="rec-interests" label="What are you interested in?" values={interests} onChange={setInterests} options={catalog?.interests || []} placeholder="Choose travel interests" searchPlaceholder="Search interests…"/>
            <SearchableMultiSelect id="rec-attraction-types" label="Preferred attraction types" values={types} onChange={setTypes} options={catalog?.attraction_types || []} placeholder="Choose attraction types" searchPlaceholder="Search attraction types…"/>
          </div>
          <div className="form-grid three">
            <SearchableSelect id="rec-state" label="State" value={state} onChange={(value) => { setState(value || "Any state"); setCity("Any city"); }} options={[{ value: "Any state", label: "Any state" }, ...(catalog?.states || []).map((value) => ({ value, label: value }))]} placeholder="Choose a state" searchPlaceholder="Search states…"/>
            <SearchableSelect id="rec-city" label="City" value={city} onChange={(value) => setCity(value || "Any city")} options={[{ value: "Any city", label: "Any city" }, ...cityOptions.map((item) => ({ value: item.city, label: `${item.city}, ${item.state}`, searchText: item.state }))]} placeholder="Choose a city" searchPlaceholder="Search cities…"/>
            <div className="form-field"><label htmlFor="rec-time">Preferred visit time</label><select id="rec-time" value={visitTime} onChange={(e) => setVisitTime(e.target.value)}>{(catalog?.visit_times || ["Any time", "Morning", "Afternoon", "Evening"]).map((value) => <option key={value}>{value}</option>)}</select></div>
          </div>
          <div className="form-grid two"><div className="form-field"><label htmlFor="rec-keywords">Extra keywords</label><input id="rec-keywords" value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="architecture, wildlife, peaceful, trekking" maxLength={240}/></div><div className="form-field"><label htmlFor="rec-topn">Number of recommendations</label><select id="rec-topn" value={topN} onChange={(e) => setTopN(e.target.value)}>{[3, 5, 6, 8, 10, 12, 15, 20].map((n) => <option key={n} value={n}>{n}</option>)}</select></div></div>
          <div className="budget-row"><label className="inline-check"><input type="checkbox" checked={budgetEnabled} onChange={(e) => setBudgetEnabled(e.target.checked)}/>Apply maximum entry fee per attraction</label><input type="number" min="0" max="1000000" value={budget} disabled={!budgetEnabled} onChange={(e) => setBudget(e.target.value)}/><label className="inline-check"><input type="checkbox" checked={includeUnknown} onChange={(e) => setIncludeUnknown(e.target.checked)}/>Include unknown/conflicting fees</label></div>
          <button className="button button-primary" disabled={busy || (!interests.length && !keywords.trim())}>{busy ? "Finding matches…" : "Find my matches"}<Icon name="arrow" size={16}/></button>
        </form>}
        {recommendations.length > 0 && <div className="results-section"><div className="section-heading"><div><span className="eyebrow">YOUR MATCHES</span><h2>{recommendations.length} recommended places</h2><p>Sorted by text similarity, with source rating as a tie-break where present.</p></div></div><div className="results-grid">{recommendations.map((item, index) => <ResultCard key={item.attraction_id || `${item.attraction_name}-${item.city}`} item={item} index={index} onSave={(value) => updateWishlist("attractions", value)} onLoadPhotos={loadGallery} photos={photoGalleries[String(item.attraction_id || item.attraction_name)]}/>)}</div></div>}
        <div className="method-note"><Icon name="info" size={18}/><span>The similarity percentage is not a probability, classifier confidence or model accuracy. This is a content-based information-retrieval recommender.</span></div>
      </section>}

      {page === "Destination Guide" && <section className="page-content"><PageHeading eyebrow="DESTINATION GUIDE · INDIA" title="Explore a destination in detail" copy="Browse attraction records, source ratings and directory coverage for cities represented in the project catalogue."/>
        {!dataReady ? <EmptyState title="Destination catalogue not connected">Configure the attraction CSV data source to browse destination profiles.</EmptyState> : <>
          <form className="filter-panel compact-filter" onSubmit={loadGuide}>
            <SearchableSelect id="guide-destination" label="Choose a destination" value={guideDestination} onChange={setGuideDestination} options={guideOptions} placeholder="Search or select a destination" searchPlaceholder="Type a city or state name…" emptyMessage="No destinations match your search."/>
            <button className="button button-primary" disabled={busy || !guideDestination}>{busy ? "Loading…" : "Open destination guide"}<Icon name="arrow" size={16}/></button>
          </form>
          {guideDetail && <><div className="destination-hero"><div><span className="eyebrow">{guideDetail.profile.eyebrow || "DISCOVER INDIA"}</span><h2>{guideDetail.city}</h2><p>{guideDetail.profile.intro}</p><span className="location-line">{guideDetail.city}, {guideDetail.state}</span></div><div className="destination-stats"><Metric label="Attractions" value={guideDetail.metrics.attraction_count} icon="map"/><Metric label="Average source rating" value={guideDetail.metrics.average_rating ? `${guideDetail.metrics.average_rating}/5` : "Not listed"} icon="star"/><Metric label="Hotel records" value={guideDetail.hotel_count} icon="hotel"/><Metric label="Service records" value={guideDetail.provider_count} icon="bus"/></div></div><div className="destination-weather"><div><span className="eyebrow">WEATHER & PRACTICAL PLANNING</span><h3>Check conditions in {guideDetail.city}</h3><p>Model-based weather and a five-day forecast from Open-Meteo.</p></div><button className="button button-secondary" onClick={loadWeather} disabled={weatherBusy}>{weatherBusy ? "Checking…" : "Check destination weather"}<Icon name="cloud" size={16}/></button></div>{weatherData && <div className="weather-panel"><div className="weather-current"><span className="weather-temp">{weatherData.temperature_c}°C</span><div><strong>{weatherData.condition}</strong><p>Feels like {weatherData.feels_like_c}°C · Humidity {weatherData.humidity_pct}% · Wind {weatherData.wind_kmh} km/h</p></div></div><div className="forecast-grid">{(weatherData.forecast || []).map((day) => <div key={day.Date}><span>{day.Date}</span><strong>{day.Condition}</strong><small>{day["High °C"]}° / {day["Low °C"]}°</small></div>)}</div><p className="footnote">Forecast generated from model-based conditions. Weather source: Open-Meteo.</p></div>}<div className="result-list">{guideDetail.attractions.map((item) => <div className="list-row" key={item.attraction_id || item.attraction_name}><div><strong>{item.attraction_name}</strong><p>{item.attraction_type} · {item.significance}</p></div><span>{item.google_rating ? `${item.google_rating}/5` : "Rating not listed"}</span></div>)}</div><p className="footnote">{guideDetail.data_note}</p></>}
        </>}
      </section>}

      {page === "Plan My Trip" && <section className="page-content"><PageHeading eyebrow="PLAN YOUR JOURNEY" title="Turn your interests into a day-wise draft" copy="The planner distributes ranked recommendations across days. It is not a route optimiser and does not estimate travel times."/>
        {!dataReady ? <EmptyState title="Trip planning data is not connected">Connect the attraction dataset to generate an itinerary from actual recommendation results.</EmptyState> : <><form className="filter-panel" onSubmit={makeItinerary}><div className="form-grid three"><div className="form-field"><label>Destination state</label><select value={state} onChange={(e) => { setState(e.target.value); setCity("Any city"); }}><option>Any state</option>{(catalog?.states || []).map((value) => <option key={value}>{value}</option>)}</select></div><div className="form-field"><label>Destination city</label><select value={city} onChange={(e) => setCity(e.target.value)}><option>Any city</option>{cityOptions.map((item) => <option key={item.city}>{item.city}</option>)}</select></div><div className="form-field"><label>Travel interests</label><input value={interests.join(", ")} onChange={(e) => setInterests(e.target.value.split(",").map((v) => v.trim()).filter(Boolean))} placeholder="Historical, Nature"/></div></div><div className="form-grid two"><div className="form-field"><label>Number of days</label><input type="number" min="1" max="14" value={tripDays} onChange={(e) => setTripDays(e.target.value)}/></div><div className="form-field"><label>Places per day</label><input type="number" min="1" max="5" value={placesPerDay} onChange={(e) => setPlacesPerDay(e.target.value)}/></div></div><div className="form-field"><label>Optional keywords</label><input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="museum, lakeside, architecture"/></div><button className="button button-primary" disabled={busy}>{busy ? "Creating draft…" : "Create my itinerary"}<Icon name="arrow" size={16}/></button></form>{itinerary?.days?.length > 0 && <div className="itinerary-days">{itinerary.days.map((day) => <article className="day-card" key={day.day}><span className="eyebrow">DAY {day.day}</span>{day.attractions.map((item) => <div className="list-row" key={item.attraction_id || item.attraction_name}><div><strong>{item.attraction_name}</strong><p>{item.city}, {item.state}</p></div><span>{item.similarity_score ? `${(item.similarity_score * 100).toFixed(1)}% match` : "Suggested"}</span></div>)}</article>)}<p className="footnote">{itinerary.note}</p><button className="button button-secondary" onClick={saveItineraryDraft}><Icon name="bookmark" size={16}/> Save draft to wishlist</button></div>}</>}
      </section>}

      {page === "Hotels & Stays" && <section className="page-content"><PageHeading eyebrow="ACCOMMODATION DIRECTORY" title="Find a base for your next adventure" copy="Compare property categories, source ratings and available historical prices. These are not live rates or booking inventory."/>
        {!dataReady ? <EmptyState title="Hotel directory not connected">The private hotel snapshot is not available to this deployment. It remains excluded from the Git repository.</EmptyState> : <><form className="filter-panel" onSubmit={searchHotels}><div className="form-grid three"><div className="form-field"><label>State</label><select value={hotelState} onChange={(e) => { setHotelState(e.target.value); setHotelCity("Any city"); }}><option>Any state</option>{(catalog?.hotel_states || catalog?.states || []).map((value) => <option key={value}>{value}</option>)}</select></div><div className="form-field"><label>City</label><select value={hotelCity} onChange={(e) => setHotelCity(e.target.value)}><option>Any city</option>{hotelLocations.filter((item) => hotelState === "Any state" || item.state === hotelState).map((item) => <option key={`${item.city}-${item.state}`}>{item.city}</option>)}</select></div><div className="form-field"><label>Search hotel or locality</label><input value={hotelSearch} onChange={(e) => setHotelSearch(e.target.value)} placeholder="Hotel name, landmark…"/></div></div><div className="form-field"><label>Source platform</label><div className="chip-options">{hotelSourceOptions.map((source) => <label className="check-chip" key={source}><input type="checkbox" checked={hotelSources.includes(source)} onChange={(e) => setHotelSources((current) => e.target.checked ? [...current, source] : current.filter((v) => v !== source))}/><span>{source}</span></label>)}</div></div><div className="form-grid two"><div className="form-field"><label>Maximum nightly source price (₹)</label><div className="input-inline"><input type="number" min="0" value={hotelMaxPrice} onChange={(e) => setHotelMaxPrice(e.target.value)} disabled={!hotelUsePrice}/><label className="inline-check"><input type="checkbox" checked={hotelUsePrice} onChange={(e) => setHotelUsePrice(e.target.checked)}/>Apply price filter</label></div></div><div className="form-field"><label>Minimum standardized rating</label><select value={hotelMinRating} onChange={(e) => setHotelMinRating(e.target.value)}>{[0, 1, 2, 3, 3.5, 4, 4.5].map((v) => <option key={v} value={v}>{v === 0 ? "Any rating" : `${v}+ / 5`}</option>)}</select></div></div><button className="button button-primary" disabled={busy}>{busy ? "Searching…" : "Search stays"}<Icon name="arrow" size={16}/></button></form>{hotelResults && <div className="section-block"><h2>{hotelResults.total.toLocaleString("en-IN")} matching listings</h2><div className="results-grid">{hotelResults.items.map((item) => <article className="result-card" key={item.Hotel_ID}><span className="match-pill">{item.Source_Platform}</span><h3>{item.Hotel_Name}</h3><p className="muted-line">{item.City}, {item.State}</p><div className="result-metrics"><div><span>Property type</span><b>{item.Property_Type || "Not listed"}</b></div><div><span>Source rating</span><b>{item.Rating_5_Scale || "Not listed"}</b></div><div><span>Source price</span><b>{money(item.Price_Per_Night_INR)}</b></div></div><button className="button button-quiet button-small" onClick={() => updateWishlist("hotels", item)}><Icon name="bookmark" size={15}/> Save stay</button></article>)}</div><p className="footnote">Prices are available only where a source price exists. Platform ratings are not necessarily directly comparable.</p></div>}</>}
      </section>}

      {page === "Travel Services" && <section className="page-content"><PageHeading eyebrow="LOCAL KNOW-HOW" title="Find travel services and local operators" copy="Search the supplied historical directory of travel agents, tour operators and tourist transport providers. Verify details independently before contacting."/>
        {!dataReady ? <EmptyState title="Provider directory not connected">The provider dataset is not present in the deployment. It is not replaced with example listings.</EmptyState> : <><form className="filter-panel" onSubmit={searchProviders}><div className="form-grid three"><div className="form-field"><label>State</label><select value={providerState} onChange={(e) => setProviderState(e.target.value)}><option>Any state</option>{(catalog?.provider_states || catalog?.states || []).map((value) => <option key={value}>{value}</option>)}</select></div><div className="form-field"><label>City</label><select value={providerCity} onChange={(e) => setProviderCity(e.target.value)}><option>Any city</option>{providerLocations.filter((item) => providerState === "Any state" || item.state === providerState).map((item) => <option key={`${item.city}-${item.state}`}>{item.city}</option>)}</select></div><div className="form-field"><label>Search provider or address</label><input value={providerSearch} onChange={(e) => setProviderSearch(e.target.value)} placeholder="Provider name or address"/></div></div><div className="form-field"><label>Provider category</label><select value={providerType} onChange={(e) => setProviderType(e.target.value)}><option>All categories</option>{(catalog?.provider_types || []).map((value) => <option key={value}>{value}</option>)}</select></div><button className="button button-primary" disabled={busy}>{busy ? "Searching…" : "Search travel services"}<Icon name="arrow" size={16}/></button></form>{providerResults && <div className="result-list">{providerResults.items.map((item) => <div className="provider-row" key={item.service_id}><div><strong>{item.provider_name}</strong><p>{item.service_type} · {item.city}, {item.state}</p><small>{item.address || "Address not listed"}</small></div><span className="history-pill">Historical directory</span></div>)}{providerResults.total === 0 && <Notice>No provider records match these filters.</Notice>}</div>}<p className="footnote">The supplied government directory has a 2019 reference/update period. Current operating status and contact details are not independently verified.</p></>}
      </section>}

      {page === "My Wishlist" && <section className="page-content"><PageHeading eyebrow="YOUR SAVED JOURNEY" title="Keep the places you do not want to forget" copy="Your favourites are stored in this browser only. Export your saved list if you want to keep a separate copy."/><div className="section-block"><div className="section-heading"><h2>Saved attractions ({wishlists.attractions.length})</h2></div>{wishlists.attractions.length ? wishlists.attractions.map((item) => <SavedRow key={item.id} item={item} onRemove={() => removeWishlist("attractions", item.id)}/>) : <EmptyState icon="bookmark" title="No saved attractions yet">Use Save place in AI Discover to collect your favourite places here.</EmptyState>}</div><div className="section-block"><div className="section-heading"><h2>Saved stays ({wishlists.hotels.length})</h2></div>{wishlists.hotels.length ? wishlists.hotels.map((item) => <SavedRow key={item.id} item={item} onRemove={() => removeWishlist("hotels", item.id)}/>) : <p className="footnote">No stays saved yet.</p>}</div>{wishlists.itinerary && <div className="section-block"><div className="section-heading"><div><h2>Saved itinerary draft</h2><p className="footnote">{wishlists.itinerary.days?.length || 0} day(s) · Stored in this browser</p></div><button type="button" className="button button-quiet button-small" onClick={removeItineraryDraft}>Remove draft</button></div><div className="itinerary-days">{(wishlists.itinerary.days || []).map((day) => <article className="day-card" key={day.day}><span className="eyebrow">DAY {day.day}</span>{(day.attractions || []).map((item) => <div className="list-row" key={item.attraction_id || item.attraction_name}><div><strong>{item.attraction_name || "Unnamed attraction"}</strong><p>{item.city}, {item.state}</p></div><span>{item.similarity_score ? `${(item.similarity_score * 100).toFixed(1)}% match` : "Suggested"}</span></div>)}</article>)}</div></div>}<button className="button button-secondary" onClick={() => { const blob = new Blob([JSON.stringify(wishlists, null, 2)], { type: "application/json" }); const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = url; a.download = "india-tourism-wishlist.json"; a.click(); URL.revokeObjectURL(url); }}><Icon name="bookmark" size={16}/> Download wishlist JSON</button></section>}

      {page === "About" && <section className="page-content"><PageHeading eyebrow="ABOUT THIS PROJECT" title="A discovery-first tourism companion" copy="An evolution of the student-built India Tourism Explorer, connecting attraction discovery, explainable content-based recommendations and practical planning."/><div className="about-grid"><article className="info-panel"><span className="eyebrow">RECOMMENDATION METHOD</span><h2>TF-IDF + cosine similarity</h2><p>Attraction names, locations, types, significance and best-time fields form text profiles. The user's selected preferences are compared against these profiles using cosine similarity.</p><p className="footnote">A similarity score is not a probability, predictive accuracy or classifier confidence.</p></article><article className="info-panel"><span className="eyebrow">DATA TRANSPARENCY</span><h2>Historical source snapshots</h2><p>Attractions are from a third-party curated dataset; hotel listings combine historical MakeMyTrip, Booking.com and Cleartrip records; tourism services come from a 2019-reference government catalogue extract.</p><p className="footnote">No live bookings, payments, room availability or verified provider status are provided.</p></article><article className="info-panel"><span className="eyebrow">PHOTOGRAPHY</span><h2>Wikimedia Commons</h2><p>The original project includes manually reviewed photo metadata and licence/source links. Only reusable images are intended to be displayed, with creator attribution.</p></article><article className="info-panel"><span className="eyebrow">MIGRATION STATUS</span><h2>Next.js + FastAPI</h2><p>The new frontend is separate from the existing Streamlit app. The FastAPI adapter calls the same recommender and data-filtering helpers. CSV data is deliberately not bundled in the public Git repository.</p></article></div></section>}

      <footer className="site-footer"><BrandMark/><div><strong>India Tourism Explorer</strong><span>DISCOVER · PLAN · EXPERIENCE</span></div><small>Student ML project · Historical snapshots · No live booking or availability</small></footer>
    </main>
  </div>;
}

function PageHeading({ eyebrow, title, copy }) {
  return <div className="page-heading"><span className="eyebrow">{eyebrow}</span><h2>{title}</h2><p>{copy}</p></div>;
}

function SavedRow({ item, onRemove }) {
  return <div className="saved-row"><div><strong>{item.name}</strong><p>{item.city}, {item.state} · {item.type || ""}</p></div><button className="icon-action" onClick={onRemove} title="Remove from wishlist" aria-label="Remove from wishlist"><Icon name="close" size={17}/></button></div>;
}
