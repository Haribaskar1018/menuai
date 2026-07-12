"use client";

import { useEffect, useRef, useState } from "react";

type Dish = {
  id: string;
  name: string;
  description_en: string;
  description_ta: string;
  description_hi: string;
  price_low: number;
  price_high: number;
  allergens: string[];
  portion_size: string;
  photo_url: string;
};

const ALLERGEN_ICONS: Record<string, string> = {
  nuts: "🌰",
  peanuts: "🥜",
  dairy: "🥛",
  gluten: "🌾",
  egg: "🥚",
  soy: "🌱",
  shellfish: "🦐",
  fish: "🐟",
  sesame: "◈",
  mustard: "●",
};

const LANGUAGES = [
  { code: "en", label: "EN", fontClass: "" },
  { code: "ta", label: "த", fontClass: "font-tamil" },
  { code: "hi", label: "हि", fontClass: "font-devanagari" },
] as const;

type LangCode = (typeof LANGUAGES)[number]["code"];

export default function DishCard({ dish, index }: { dish: Dish; index: number }) {
  const [lang, setLang] = useState<LangCode>("en");
  const [visible, setVisible] = useState(false);
  const ref = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.15 }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const description =
    lang === "en"
      ? dish.description_en
      : lang === "ta"
      ? dish.description_ta
      : dish.description_hi;

  const descriptionFontClass =
    lang === "ta" ? "font-tamil" : lang === "hi" ? "font-devanagari" : "";

  const realAllergens = dish.allergens.filter((a) => a.toLowerCase() !== "none");

  return (
    <article
      ref={ref}
      style={{ transitionDelay: visible ? `${index * 60}ms` : "0ms" }}
      className={`rounded-3xl border border-turmeric/15 bg-[#1c1815] shadow-[0_25px_60px_-20px_rgba(0,0,0,0.7)] p-6 sm:p-8 transition-all duration-700 ease-out motion-reduce:transition-none motion-reduce:opacity-100 motion-reduce:translate-y-0 ${
        visible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"
      }`}
    >
      {dish.photo_url && (
        <div className="overflow-hidden rounded-2xl mb-6 -mt-2 -mx-2 sm:-mt-3 sm:-mx-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={dish.photo_url}
            alt={dish.name}
            className="w-full h-64 object-cover transition-transform duration-700 ease-out hover:scale-105"
          />
        </div>
      )}

      {/* Dish name ... dotted leader ... price — the classic printed-menu device */}
      <div className="flex items-end gap-3">
        <h2 className="font-display text-3xl whitespace-nowrap">{dish.name}</h2>
        <div className="flex-1 border-b border-dotted border-ivory/25 mb-1.5" />
        <span className="font-medium text-turmeric whitespace-nowrap">
          ₹{dish.price_low}–{dish.price_high}
        </span>
      </div>

      <div className="flex gap-2 mt-5 mb-4">
        {LANGUAGES.map((l) => (
          <button
            key={l.code}
            onClick={() => setLang(l.code)}
            className={`${l.fontClass} text-sm leading-none rounded-full w-10 h-10 flex items-center justify-center border transition-all duration-300 ${
              lang === l.code
                ? "bg-turmeric text-char border-turmeric scale-110"
                : "border-hairline text-ivory/50 hover:text-ivory/80"
            }`}
          >
            {l.label}
          </button>
        ))}
      </div>

      <p
        key={lang}
        className={`text-ivory/80 leading-relaxed transition-opacity duration-500 ${descriptionFontClass}`}
      >
        {description}
      </p>

      <div className="flex flex-wrap gap-2 text-xs mt-5">
        <span className="border border-hairline text-ivory/50 rounded-full px-3 py-1">
          {dish.portion_size} portion
        </span>
        {realAllergens.map((allergen) => (
          <span
            key={allergen}
            className="border border-turmeric/40 text-turmeric/90 rounded-full px-3 py-1 flex items-center gap-1"
            title={`This dish contains ${allergen}`}
          >
            <span>{ALLERGEN_ICONS[allergen.toLowerCase()] ?? "⚠"}</span>
            <span>Contains {allergen}</span>
          </span>
        ))}
      </div>
    </article>
  );
}