export const CATEGORY_COLORS: Record<string, string> = {
  cereal_millet: '#C9A15B',
  pulse_legume: '#9C6B3F',
  oilseed_nut: '#5E4B3C',
  leafy_green: '#2F7D4F',
  fruit_veggie: '#7FA82E',
  sweetener_spice: '#B5654A',
  dairy: '#B8C4D6',
  fat: '#E0B94F',
  fungi: '#8C7B75',
};
export const colorFor = (category: string) => CATEGORY_COLORS[category] || '#94A3B8';
