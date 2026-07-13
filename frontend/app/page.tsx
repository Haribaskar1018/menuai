"use client";

import { useState, useEffect } from "react";

// Hardcoded for now — once login exists, this comes from the logged-in owner's session
const RESTAURANT_ID = "11451f95-0e46-4699-b051-b6314570acd8";
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

type DishResult = {
  name: string;
  description_en: string;
  description_ta: string;
  description_hi: string;
  price_band_inr: [number, number];
  allergens: string[];
  portion_size: string;
};

type UploadResponse = {
  dish: { id: string; status: string };
  needs_review: boolean;
  gemini_result: DishResult;
  groq_result: DishResult;
};

type Dish = {
  id: string;
  name: string;
  price_low: number;
  price_high: number;
  status: string;
};

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dishes, setDishes] = useState<Dish[]>([]);

  // Tracks which dish (by id) is currently being edited, and the
  // in-progress edited values for it. null = nothing being edited.
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editPriceLow, setEditPriceLow] = useState("");
  const [editPriceHigh, setEditPriceHigh] = useState("");

  useEffect(() => {
    fetchDishes();
  }, []);

  async function fetchDishes() {
    const response = await fetch(`${API_BASE}/dishes/${RESTAURANT_ID}`);
    const data = await response.json();
    setDishes(data);
  }

  async function handleUpload() {
    if (!file) return;

    setLoading(true);
    setError(null);
    setResult(null);

    const formData = new FormData();
    formData.append("restaurant_id", RESTAURANT_ID);
    formData.append("photo", file);

    try {
      const response = await fetch(`${API_BASE}/dishes/upload`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Upload failed (${response.status})`);
      }

      const data: UploadResponse = await response.json();
      setResult(data);
      fetchDishes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  // Called when the owner clicks "Edit" on a dish row —
  // pre-fills the edit form with that dish's current values.
  function startEditing(dish: Dish) {
    setEditingId(dish.id);
    setEditName(dish.name);
    setEditPriceLow(String(dish.price_low));
    setEditPriceHigh(String(dish.price_high));
  }

  function cancelEditing() {
    setEditingId(null);
  }

  async function saveEdit(dishId: string) {
    await fetch(`${API_BASE}/dishes/${dishId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: editName,
        price_low: Number(editPriceLow),
        price_high: Number(editPriceHigh),
      }),
    });
    setEditingId(null);
    fetchDishes();
  }

  async function publishDish(dishId: string) {
    await fetch(`${API_BASE}/dishes/${dishId}/publish`, {
      method: "POST",
    });
    fetchDishes();
  }

  return (
    <main className="min-h-screen flex flex-col items-center px-6 py-16">
      <h1 className="font-display text-4xl text-turmeric mb-2">MenuAI</h1>
      <p className="text-ivory/70 mb-10">Photograph a dish. Get a menu card.</p>

      <div className="w-full max-w-md flex flex-col gap-4">
        <input
          type="file"
          accept="image/*"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="border border-hairline rounded-lg p-3 text-sm"
        />

        <button
          onClick={handleUpload}
          disabled={!file || loading}
          className="bg-brick text-ivory rounded-lg py-3 font-medium disabled:opacity-40 transition-opacity"
        >
          {loading ? "Analyzing photo..." : "Upload dish"}
        </button>

        {error && <p className="text-maroon text-sm">{error}</p>}
      </div>

      {result && (
        <div className="w-full max-w-md mt-12 border border-hairline rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-display text-2xl">{result.gemini_result.name}</h2>
            <span
              className={`text-xs px-2 py-1 rounded-full border ${
                result.needs_review
                  ? "text-maroon border-maroon"
                  : "text-sage border-sage"
              }`}
            >
              {result.needs_review ? "Needs review" : "Auto-approved"}
            </span>
          </div>

          <p className="text-ivory/80 mb-4">{result.gemini_result.description_en}</p>

          <div className="flex items-center gap-4 text-sm">
            <span className="font-medium">
              ₹{result.gemini_result.price_band_inr[0]}–{result.gemini_result.price_band_inr[1]}
            </span>
            <span className="text-ivory/60">
              {result.gemini_result.allergens.join(", ") || "no known allergens"}
            </span>
          </div>
        </div>
      )}

      <div className="w-full max-w-md mt-16">
        <h2 className="font-display text-2xl mb-4">Your dishes</h2>
        {dishes.length === 0 && (
          <p className="text-ivory/50 text-sm">No dishes yet.</p>
        )}
        {dishes.map((dish) => (
          <div
            key={dish.id}
            className="border border-hairline rounded-lg p-4 mb-3"
          >
            {editingId === dish.id ? (
              // --- EDIT MODE ---
              <div className="flex flex-col gap-2">
                <input
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="bg-transparent border border-hairline rounded p-2 text-sm"
                  placeholder="Dish name"
                />
                <div className="flex gap-2">
                  <input
                    value={editPriceLow}
                    onChange={(e) => setEditPriceLow(e.target.value)}
                    className="bg-transparent border border-hairline rounded p-2 text-sm w-1/2"
                    placeholder="Price low"
                  />
                  <input
                    value={editPriceHigh}
                    onChange={(e) => setEditPriceHigh(e.target.value)}
                    className="bg-transparent border border-hairline rounded p-2 text-sm w-1/2"
                    placeholder="Price high"
                  />
                </div>
                <div className="flex gap-2 mt-1">
                  <button
                    onClick={() => saveEdit(dish.id)}
                    className="bg-turmeric text-char rounded px-3 py-1 text-sm font-medium"
                  >
                    Save
                  </button>
                  <button
                    onClick={cancelEditing}
                    className="border border-hairline rounded px-3 py-1 text-sm"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              // --- VIEW MODE ---
              <div className="flex justify-between items-center">
                <div>
                  <p className="font-medium">{dish.name}</p>
                  <p className="text-sm text-ivory/60">
                    ₹{dish.price_low}–{dish.price_high} · {dish.status}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => startEditing(dish)}
                    className="border border-hairline rounded px-3 py-1 text-sm"
                  >
                    Edit
                  </button>
                  {dish.status !== "published" && (
                    <button
                      onClick={() => publishDish(dish.id)}
                      className="bg-sage text-char rounded px-3 py-1 text-sm font-medium"
                    >
                      Publish
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </main>
  );
}