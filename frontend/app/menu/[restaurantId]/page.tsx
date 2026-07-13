import DishCard from "./DishCard";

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

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

async function getMenu(restaurantId: string): Promise<Dish[]> {
  const response = await fetch(`${API_BASE}/menu/${restaurantId}`, {
    cache: "no-store",
  });
  if (!response.ok) return [];
  return response.json();
}

export default async function PublicMenuPage({
  params,
}: {
  params: Promise<{ restaurantId: string }>;
}) {
  const { restaurantId } = await params;
  const dishes = await getMenu(restaurantId);

  return (
    <main className="min-h-screen px-6 py-20 max-w-2xl mx-auto">
      <header className="text-center mb-20 px-4">
        <p className="text-[11px] tracking-wide uppercase text-ivory/40 mb-4 leading-relaxed">
          Every dish read twice, by two different eyes
        </p>
        <h1 className="font-display text-5xl text-turmeric mb-4">Menu</h1>
        <div className="flex items-center justify-center gap-3">
          <div className="w-10 h-px bg-turmeric/40" />
          <div className="w-1.5 h-1.5 rounded-full bg-turmeric/60" />
          <div className="w-10 h-px bg-turmeric/40" />
        </div>
      </header>

      {dishes.length === 0 && (
        <p className="text-center text-ivory/50">
          This menu doesn&apos;t have any published dishes yet.
        </p>
      )}

      <div className="flex flex-col gap-10 px-2 sm:px-0">
        {dishes.map((dish, index) => (
          <DishCard key={dish.id} dish={dish} index={index} />
        ))}
      </div>
    </main>
  );
}