"use client";

import { useEffect, useMemo, useRef, useState } from "react";

const PATHS = {
  compass: <><circle cx="12" cy="12" r="9"/><path d="m15.8 8.2-2.9 6.1-6.7 3.5 3.4-6.7 6.2-2.9Z"/><circle cx="12" cy="12" r="1"/></>,
  explore: <><circle cx="12" cy="12" r="9"/><path d="m15.7 8.3-2.8 6-6.6 3.4 3.4-6.6 6-2.8Z"/></>,
  map: <><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3V6Z"/><path d="M9 3v15m6-12v15"/></>,
  search: <><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5M8 10.8h5.6m-2.8-2.8v5.6"/></>,
  route: <><circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="6" r="2.2"/><path d="M8 18h3.5a3 3 0 0 0 3-3v-6a3 3 0 0 1 3-3"/></>,
  hotel: <><path d="M3 20V5m0 11h18v4M3 16V9h7a3 3 0 0 1 3 3v4m0-4h5a3 3 0 0 1 3 3v1"/><path d="M6 12h2m-2 2h2"/></>,
  bus: <><rect x="4" y="3" width="16" height="15" rx="3"/><path d="M4 9h16M8 18v3m8-3v3M7.5 13h.01M16.5 13h.01M7 6h10"/></>,
  bookmark: <><path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4V4.5Z"/></>,
  info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/></>,
  sun: <><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></>,
  moon: <><path d="M20.5 15.2A8.6 8.6 0 0 1 8.8 3.5 8.8 8.8 0 1 0 20.5 15.2Z"/></>,
  chevron: <path d="m7 10 5 5 5-5"/>,
  arrow: <><path d="M5 12h14m-6-6 6 6-6 6"/></>,
  spark: <><path d="m12 3 1.5 6.5L20 11l-6.5 1.5L12 19l-1.5-6.5L4 11l6.5-1.5L12 3Z"/><path d="m19 16 .6 2.4L22 19l-2.4.6L19 22l-.6-2.4L16 19l2.4-.6L19 16Z"/></>,
  leaf: <><path d="M20 4c-8 0-14 3.5-14 10a6 6 0 0 0 6 6c6.5 0 8-8 8-16Z"/><path d="M4 21c3-5 7-8 12-11"/></>,
  building: <><path d="M4 21V5l8-3 8 3v16M2 21h20M8 8h1m6 0h1M8 12h1m6 0h1M8 16h1m6 0h1M11 21v-4h2v4"/></>,
  heart: <path d="M20.8 8.8c0 5-8.8 11.2-8.8 11.2S3.2 13.8 3.2 8.8A4.8 4.8 0 0 1 12 6.2a4.8 4.8 0 0 1 8.8 2.6Z"/>,
  calendar: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h2m4 0h2m-8 3h2"/></>,
  filter: <><path d="M3 5h18l-7 8v6l-4 2v-8L3 5Z"/></>,
  external: <><path d="M14 4h6v6m0-6-9 9"/><path d="M18 13v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5"/></>,
  check: <path d="m5 12 4 4L19 6"/>,
  close: <path d="m6 6 12 12M18 6 6 18"/>,
  image: <><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9" r="1.5"/><path d="m21 15-5-5L5 20"/></>,
  database: <><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/></>,
  cloud: <><path d="M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 9a4.5 4.5 0 0 0 1 9Z"/></>,
  star: <path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>,
};

export function Icon({ name = "info", size = 20, className = "" }) {
  return <svg className={`icon ${className}`} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{PATHS[name] || PATHS.info}</svg>;
}

export function BrandMark() {
  return <div className="brand-mark"><Icon name="compass" size={25}/></div>;
}

export function ThemeToggle({ theme, onToggle }) {
  const label = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
  return <button className="theme-toggle" type="button" onClick={onToggle} aria-label={label} title={label}>
    <Icon name={theme === "dark" ? "sun" : "moon"} size={20}/>
  </button>;
}

export function useStoredTheme() {
  const [theme, setTheme] = useState("light");
  useEffect(() => {
    const stored = window.localStorage.getItem("ite-theme");
    if (stored === "dark" || stored === "light") setTheme(stored);
  }, []);
  useEffect(() => {
    window.localStorage.setItem("ite-theme", theme);
  }, [theme]);
  return [theme, () => setTheme((current) => current === "dark" ? "light" : "dark")];
}


function useDropdownDismiss(isOpen, setIsOpen, rootRef) {
  useEffect(() => {
    if (!isOpen) return undefined;
    function handlePointerDown(event) {
      if (!rootRef.current?.contains(event.target)) setIsOpen(false);
    }
    function handleKeyDown(event) {
      if (event.key === "Escape") setIsOpen(false);
    }
    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen, setIsOpen, rootRef]);
}

function normalizeOptions(options) {
  return (options || []).map((option) => typeof option === "string"
    ? { value: option, label: option }
    : option
  ).filter((option) => option && option.value !== undefined && option.value !== null);
}

export function SearchableSelect({
  id,
  label,
  value,
  onChange,
  options = [],
  placeholder = "Select an option",
  searchPlaceholder = "Search options…",
  emptyMessage = "No matching options found."
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const rootRef = useRef(null);
  const searchRef = useRef(null);
  const normalizedOptions = useMemo(() => normalizeOptions(options), [options]);
  const selectedOption = normalizedOptions.find((option) => String(option.value) === String(value));
  const filteredOptions = useMemo(() => {
    const search = query.trim().toLocaleLowerCase();
    if (!search) return normalizedOptions;
    return normalizedOptions.filter((option) =>
      `${option.label} ${option.searchText || ""}`.toLocaleLowerCase().includes(search)
    );
  }, [normalizedOptions, query]);

  useDropdownDismiss(isOpen, setIsOpen, rootRef);
  useEffect(() => {
    if (isOpen) searchRef.current?.focus();
    else setQuery("");
  }, [isOpen]);

  return <div className="form-field searchable-field" ref={rootRef}>
    {label && <label className="control-label" id={`${id}-label`}>{label}</label>}
    <button
      type="button"
      className="searchable-trigger"
      role="combobox"
      aria-labelledby={label ? `${id}-label` : undefined}
      aria-label={label || placeholder}
      aria-expanded={isOpen}
      aria-controls={`${id}-listbox`}
      aria-haspopup="listbox"
      onClick={() => setIsOpen((current) => !current)}
    >
      <span className={`searchable-trigger-title ${selectedOption ? "" : "is-placeholder"}`}>
        {selectedOption?.label || placeholder}
      </span>
      <Icon name="chevron" size={17} className={isOpen ? "is-rotated" : ""}/>
    </button>
    {isOpen && <div className="searchable-menu" role="presentation">
      <div className="searchable-menu-search">
        <Icon name="search" size={16}/>
        <input
          ref={searchRef}
          id={`${id}-search`}
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={searchPlaceholder}
          aria-label={`Search ${label || "options"}`}
          autoComplete="off"
        />
        {query && <button type="button" className="searchable-clear-query" onClick={() => setQuery("")} aria-label="Clear search"><Icon name="close" size={14}/></button>}
      </div>
      <div className="searchable-options" id={`${id}-listbox`} role="listbox" aria-label={label || "Options"}>
        {filteredOptions.length ? filteredOptions.map((option, index) => {
          const selected = String(option.value) === String(value);
          return <button
            type="button"
            role="option"
            aria-selected={selected}
            className={`searchable-option ${selected ? "selected" : ""}`}
            key={`${String(option.value)}-${index}`}
            onClick={() => { onChange(option.value); setIsOpen(false); }}
          >
            <span>{option.label}</span>
            {selected && <Icon name="check" size={16}/>}
          </button>;
        }) : <p className="searchable-empty">{emptyMessage}</p>}
      </div>
      <div className="searchable-menu-footer">
        <span>{filteredOptions.length.toLocaleString("en-IN")} options</span>
        <button type="button" onClick={() => { onChange(""); setIsOpen(false); }}>Clear selection</button>
      </div>
    </div>}
  </div>;
}

export function SearchableMultiSelect({
  id,
  label,
  values = [],
  onChange,
  options = [],
  placeholder = "Choose options",
  searchPlaceholder = "Search options…",
  emptyMessage = "No matching options found."
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const rootRef = useRef(null);
  const searchRef = useRef(null);
  const normalizedOptions = useMemo(() => normalizeOptions(options), [options]);
  const selectedValues = Array.isArray(values) ? values : [];
  const selectedSet = useMemo(() => new Set(selectedValues.map(String)), [selectedValues]);
  const filteredOptions = useMemo(() => {
    const search = query.trim().toLocaleLowerCase();
    if (!search) return normalizedOptions;
    return normalizedOptions.filter((option) =>
      `${option.label} ${option.searchText || ""}`.toLocaleLowerCase().includes(search)
    );
  }, [normalizedOptions, query]);
  const selectedLabels = normalizedOptions
    .filter((option) => selectedSet.has(String(option.value)))
    .map((option) => option.label);

  useDropdownDismiss(isOpen, setIsOpen, rootRef);
  useEffect(() => {
    if (isOpen) searchRef.current?.focus();
    else setQuery("");
  }, [isOpen]);

  function toggleOption(optionValue) {
    const key = String(optionValue);
    onChange(selectedSet.has(key)
      ? selectedValues.filter((item) => String(item) !== key)
      : [...selectedValues, optionValue]
    );
  }

  return <div className="form-field searchable-field" ref={rootRef}>
    {label && <label className="control-label" id={`${id}-label`}>{label}</label>}
    <button
      type="button"
      className="searchable-trigger"
      role="combobox"
      aria-labelledby={label ? `${id}-label` : undefined}
      aria-label={label || placeholder}
      aria-expanded={isOpen}
      aria-controls={`${id}-listbox`}
      aria-haspopup="listbox"
      onClick={() => setIsOpen((current) => !current)}
    >
      <span className="searchable-trigger-title">
        {selectedValues.length ? `${selectedValues.length} selected` : <span className="is-placeholder">{placeholder}</span>}
      </span>
      <span className="searchable-trigger-trailing">
        {selectedValues.length > 0 && <span className="selection-count">{selectedValues.length}</span>}
        <Icon name="chevron" size={17} className={isOpen ? "is-rotated" : ""}/>
      </span>
    </button>
    {selectedLabels.length > 0 && <div className="selected-chip-row">
      {selectedLabels.slice(0, 3).map((item) => <span className="selected-chip" key={item}>{item}</span>)}
      {selectedLabels.length > 3 && <span className="selected-chip selected-chip-more">+{selectedLabels.length - 3} more</span>}
    </div>}
    {isOpen && <div className="searchable-menu" role="presentation">
      <div className="searchable-menu-search">
        <Icon name="search" size={16}/>
        <input
          ref={searchRef}
          id={`${id}-search`}
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={searchPlaceholder}
          aria-label={`Search ${label || "options"}`}
          autoComplete="off"
        />
        {query && <button type="button" className="searchable-clear-query" onClick={() => setQuery("")} aria-label="Clear search"><Icon name="close" size={14}/></button>}
      </div>
      <div className="searchable-options" id={`${id}-listbox`} role="listbox" aria-label={label || "Options"} aria-multiselectable="true">
        {filteredOptions.length ? filteredOptions.map((option, index) => {
          const selected = selectedSet.has(String(option.value));
          return <button
            type="button"
            role="option"
            aria-selected={selected}
            className={`searchable-option searchable-multi-option ${selected ? "selected" : ""}`}
            key={`${String(option.value)}-${index}`}
            onClick={() => toggleOption(option.value)}
          >
            <span className={`multi-check ${selected ? "checked" : ""}`}>{selected && <Icon name="check" size={13}/>}</span>
            <span>{option.label}</span>
          </button>;
        }) : <p className="searchable-empty">{emptyMessage}</p>}
      </div>
      <div className="searchable-menu-footer">
        <span>{selectedValues.length} selected · {filteredOptions.length.toLocaleString("en-IN")} shown</span>
        <button type="button" onClick={() => onChange([])}>Clear all</button>
      </div>
    </div>}
  </div>;
}
