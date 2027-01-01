declare global {
  interface Window {
    Telegram?: {
      WebApp?: {
        initData: string;
        ready: () => void;
        expand: () => void;
        setHeaderColor?: (color: string) => void;
        setBackgroundColor?: (color: string) => void;
        HapticFeedback?: {
          impactOccurred: (style: 'light' | 'medium' | 'heavy') => void;
          notificationOccurred: (type: 'error' | 'success' | 'warning') => void;
        };
      };
    };
  }
}

export interface UserProfile {
  telegram_id: number;
  username: string;
  first_name: string;
  photo_url: string;
  lang: 'uz' | 'ru';
  balance_uzs: number;
  coins: number;
  total_spent: number;
  orders_count: number;
  referral_count: number;
  referral_earnings: number;
  last_daily_pack_at: number;
}

export interface Product {
  id: number;
  category: 'stars' | 'gifts' | 'premium';
  slug: string;
  title_uz: string;
  title_ru: string;
  subtitle_uz: string;
  subtitle_ru: string;
  icon: string;
  badge_uz: string;
  badge_ru: string;
  discount_pct: number;
  old_price_uzs: number;
  price_uzs: number;
  stars_amount: number;
  months: number;
}

export interface PackReward {
  type: 'coins' | 'uzs';
  value: number;
  weight: number;
  label_uz: string;
  label_ru: string;
  icon: string;
}

export interface PackItem {
  id: number;
  slug: string;
  tier: 'daily' | 'common' | 'gold' | 'vip';
  title_uz: string;
  title_ru: string;
  desc_uz: string;
  desc_ru: string;
  icon: string;
  accent: string;
  price_uzs: number;
  price_coins: number;
  rewards: PackReward[];
}

export interface OrderRecord {
  id: number;
  daily_number: number;
  product_title_uz: string;
  product_title_ru: string;
  product_icon: string;
  recipient_username: string;
  amount_uzs: number;
  status: 'processing' | 'completed' | 'failed';
  delivery_seconds: number;
  created_at: number;
}

export interface TaskItem {
  id: number;
  slug: string;
  title_uz: string;
  title_ru: string;
  desc_uz: string;
  desc_ru: string;
  reward_uzs: number;
  reward_coins: number;
  url: string;
  icon: string;
  completed: number;
}

export interface LeaderItem {
  telegram_id: number;
  username: string;
  first_name: string;
  total_spent: number;
  orders_count: number;
  coins: number;
}

function getHeaders(): HeadersInit {
  const initData = window.Telegram?.WebApp?.initData || '';
  return {
    'Content-Type': 'application/json',
    ...(initData ? { 'X-Telegram-Init-Data': initData } : {}),
  };
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(url, {
    ...options,
    headers: {
      ...getHeaders(),
      ...(options.headers || {}),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || 'Xatolik yuz berdi');
  }
  return data as T;
}

export const api = {
  getMe: () =>
    request<{
      user: UserProfile;
      daily_pack_remaining_sec: number;
      payment: { card_number: string; card_holder: string; min_topup_uzs: number };
      reviews_url: string;
      coin_rate_uzs: number;
    }>('/api/me'),

  setLang: (lang: 'uz' | 'ru') =>
    request<{ user: UserProfile }>('/api/me/lang', {
      method: 'POST',
      body: JSON.stringify({ lang }),
    }),

  getProducts: () => request<{ products: Product[] }>('/api/products'),

  lookupUser: (username: string) =>
    request<{ found: boolean; username: string; display_name?: string; bio?: string }>(
      `/api/lookup-user?username=${encodeURIComponent(username)}`
    ),

  createOrder: (payload: {
    product_id: number;
    is_self: boolean;
    recipient_username: string;
    gift_message: string;
  }) =>
    request<{ order: OrderRecord; user: UserProfile }>('/api/orders', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getOrder: (orderId: number) => request<{ order: OrderRecord }>(`/api/orders/${orderId}`),
  getOrders: () => request<{ orders: OrderRecord[] }>('/api/orders'),

  getPacks: () =>
    request<{ packs: PackItem[]; daily_pack_remaining_sec: number }>('/api/packs'),

  openPack: (pack_slug: string, pay_with: 'uzs' | 'coins') =>
    request<{
      winner: PackReward;
      strip: PackReward[];
      winner_index: number;
      user: UserProfile;
    }>('/api/packs/open', {
      method: 'POST',
      body: JSON.stringify({ pack_slug, pay_with }),
    }),

  playGame: (game: 'dice' | 'flip' | 'wheel', bet_coins: number, choice: string) =>
    request<{
      won: boolean;
      multiplier: number;
      payout_coins: number;
      delta_coins: number;
      outcome_label: string;
      outcome_icon: string;
      user: UserProfile;
    }>('/api/games/play', {
      method: 'POST',
      body: JSON.stringify({ game, bet_coins, choice }),
    }),

  exchangeCoins: (coins: number) =>
    request<{ uzs_gained: number; user: UserProfile }>('/api/exchange', {
      method: 'POST',
      body: JSON.stringify({ coins }),
    }),

  getTasks: () => request<{ tasks: TaskItem[] }>('/api/earn/tasks'),
  claimTask: (taskId: number) =>
    request<{ user: UserProfile }>(`/api/earn/tasks/${taskId}/claim`, {
      method: 'POST',
    }),

  getLeaderboard: () => request<{ leaders: LeaderItem[] }>('/api/leaderboard'),

  submitTopUp: async (amountUzs: number, receiptFile: File | null) => {
    const formData = new FormData();
    formData.append('amount_uzs', String(amountUzs));
    if (receiptFile) {
      formData.append('receipt', receiptFile);
    }
    const initData = window.Telegram?.WebApp?.initData || '';
    const res = await fetch('/api/topup/request', {
      method: 'POST',
      headers: initData ? { 'X-Telegram-Init-Data': initData } : {},
      body: formData,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Xatolik yuz berdi');
    return data;
  },
};

export function haptic(style: 'light' | 'medium' | 'heavy' = 'light') {
  try {
    window.Telegram?.WebApp?.HapticFeedback?.impactOccurred(style);
  } catch {
    // ignore outside Telegram
  }
}
