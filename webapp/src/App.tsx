import React, { useEffect, useState } from 'react';
import { Crown, Dice5, Gift, Plus, ShoppingBag, Sparkles, Trophy, User } from 'lucide-react';
import { api, LeaderItem, OrderRecord, PackItem, Product, TaskItem, UserProfile } from './api';
import { CheckoutModal } from './components/CheckoutModal';
import { GamesEarnView } from './components/GamesEarnView';
import { PacksView } from './components/PacksView';
import { TopUpModal } from './components/TopUpModal';
import { formatUzs, Lang, texts } from './i18n';

type NavTab = 'shop' | 'packs' | 'games' | 'rating' | 'account';
type ShopCategory = 'stars' | 'gifts' | 'premium';

export const App: React.FC = () => {
  const [nav, setNav] = useState<NavTab>('shop');
  const [category, setCategory] = useState<ShopCategory>('gifts');
  const [lang, setLang] = useState<Lang>('uz');
  const [user, setUser] = useState<UserProfile | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [packs, setPacks] = useState<PackItem[]>([]);
  const [dailyRemaining, setDailyRemaining] = useState(0);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [leaders, setLeaders] = useState<LeaderItem[]>([]);
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [paymentInfo, setPaymentInfo] = useState({
    card_number: '8600 0000 0000 0000',
    card_holder: 'ABUSTARS SHOP',
    min_topup_uzs: 10000,
  });

  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [showTopUp, setShowTopUp] = useState(false);
  const [toast, setToast] = useState('');

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(''), 2800);
  };

  useEffect(() => {
    const tg = window.Telegram?.WebApp;
    tg?.ready();
    tg?.expand();
    tg?.setHeaderColor?.('#0b0a08');
    tg?.setBackgroundColor?.('#0b0a08');

    Promise.all([
      api.getMe(),
      api.getProducts(),
      api.getPacks(),
      api.getTasks(),
      api.getLeaderboard(),
      api.getOrders(),
    ])
      .then(([meRes, prodRes, packRes, taskRes, leadRes, ordRes]) => {
        setUser(meRes.user);
        setLang(meRes.user.lang || 'uz');
        setDailyRemaining(meRes.daily_pack_remaining_sec);
        setPaymentInfo(meRes.payment);
        setProducts(prodRes.products);
        setPacks(packRes.packs);
        setTasks(taskRes.tasks);
        setLeaders(leadRes.leaders);
        setOrders(ordRes.orders);
      })
      .catch((e) => showToast(e.message));
  }, []);

  const toggleLang = async () => {
    const next: Lang = lang === 'uz' ? 'ru' : 'uz';
    setLang(next);
    try {
      const res = await api.setLang(next);
      setUser(res.user);
    } catch {
      // ignore
    }
  };

  const t = texts[lang];
  const visibleProducts = products.filter((p) => p.category === category);

  return (
    <div className="app-shell">
      {toast && <div className="toast">{toast}</div>}

      {/* Top User Bar */}
      <div className="top-bar">
        <div className="user-pill">
          <div className="avatar-circle">{(user?.first_name || 'A')[0].toUpperCase()}</div>
          <div>
            <div className="user-name">{user?.first_name || 'AbuStars'}</div>
            <div className="user-handle">@{user?.username || 'abustars'}</div>
          </div>
        </div>
        <div className="top-actions">
          <button className="balance-chip" onClick={() => setShowTopUp(true)}>
            <span>{formatUzs(user?.balance_uzs || 0)}</span>
            <Plus size={14} />
          </button>
          <button className="lang-btn" onClick={toggleLang}>
            {lang.toUpperCase()}
          </button>
        </div>
      </div>

      {/* SHOP TAB */}
      {nav === 'shop' && (
        <div>
          <div className="section-header">
            <div className="section-title">
              <span>AbuStars</span>
              <span className="brand-tag">⭐ {category.toUpperCase()}</span>
            </div>
            <span style={{ fontSize: 12, color: 'var(--gold-bright)', fontWeight: 700 }}>
              🪙 {formatUzs(user?.coins || 0)}
            </span>
          </div>

          <div className="cat-tabs">
            <button
              className={`cat-tab ${category === 'stars' ? 'active' : ''}`}
              onClick={() => setCategory('stars')}
            >
              <span className="cat-icon">⭐</span>
              <span>{t.stars}</span>
            </button>
            <button
              className={`cat-tab ${category === 'gifts' ? 'active' : ''}`}
              onClick={() => setCategory('gifts')}
            >
              <span className="cat-icon">🎁</span>
              <span>{t.gifts}</span>
            </button>
            <button
              className={`cat-tab ${category === 'premium' ? 'active' : ''}`}
              onClick={() => setCategory('premium')}
            >
              <span className="cat-icon">💎</span>
              <span>{t.premium}</span>
            </button>
          </div>

          <div className="promo-banner">
            <Sparkles size={20} color="#F5B82E" />
            <div>
              <div className="promo-title">{t.promoTitle}</div>
              <div className="promo-sub">{t.promoSub}</div>
            </div>
          </div>

          <div className={`product-grid ${category === 'premium' ? 'two-col' : ''}`}>
            {visibleProducts.map((p) => (
              <div key={p.id} className="product-card" onClick={() => setSelectedProduct(p)}>
                {p.discount_pct > 0 && <div className="discount-badge">-{p.discount_pct}%</div>}
                {(lang === 'ru' ? p.badge_ru : p.badge_uz) && (
                  <div className="special-badge">{lang === 'ru' ? p.badge_ru : p.badge_uz}</div>
                )}
                <div className="product-emoji">{p.icon}</div>
                <div className="product-title">{lang === 'ru' ? p.title_ru : p.title_uz}</div>
                <div className="product-old-price">
                  {formatUzs(p.old_price_uzs)} {t.currency}
                </div>
                <div className="product-price">
                  {formatUzs(p.price_uzs)} {t.currency}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PACKS TAB */}
      {nav === 'packs' && (
        <PacksView
          lang={lang}
          packs={packs}
          dailyRemaining={dailyRemaining}
          onUserUpdated={(u, resetDaily) => {
            setUser(u);
            if (resetDaily) setDailyRemaining(86400);
          }}
          showToast={showToast}
        />
      )}

      {/* GAMES & EARN TAB */}
      {nav === 'games' && user && (
        <GamesEarnView
          lang={lang}
          user={user}
          tasks={tasks}
          onUserUpdated={setUser}
          onTasksReload={() => api.getTasks().then((r) => setTasks(r.tasks))}
          showToast={showToast}
        />
      )}

      {/* RATING TAB */}
      {nav === 'rating' && (
        <div className="glass-card">
          <div style={{ fontWeight: 800, fontSize: 16, display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <Crown size={18} color="#F5B82E" /> {t.topBuyers}
          </div>
          {leaders.map((l, idx) => (
            <div
              key={l.telegram_id}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                padding: '10px 0',
                borderTop: idx > 0 ? '1px solid var(--border)' : 'none',
              }}
            >
              <div
                style={{
                  width: 28,
                  height: 28,
                  borderRadius: '50%',
                  background: idx < 3 ? 'rgba(245,184,46,0.2)' : 'var(--surface-2)',
                  color: idx < 3 ? 'var(--gold-bright)' : 'var(--muted)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontWeight: 800,
                  fontSize: 12,
                }}
              >
                {idx + 1}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, fontSize: 14 }}>{l.first_name}</div>
                <div style={{ fontSize: 11, color: 'var(--muted)' }}>
                  @{l.username || `id${l.telegram_id}`} · {l.orders_count} xarid
                </div>
              </div>
              <div style={{ fontWeight: 800, fontSize: 13, color: 'var(--gold-bright)' }}>
                {formatUzs(l.total_spent)} {t.currency}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ACCOUNT TAB */}
      {nav === 'account' && user && (
        <div>
          <div className="glass-card" style={{ borderColor: 'var(--border-strong)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
              <div>
                <div style={{ fontSize: 12, color: 'var(--muted)' }}>{t.yourBalance}</div>
                <div style={{ fontSize: 24, fontWeight: 800, color: 'var(--gold-bright)' }}>
                  {formatUzs(user.balance_uzs)} {t.currency}
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: 12, color: 'var(--muted)' }}>{t.coins}</div>
                <div style={{ fontSize: 20, fontWeight: 800 }}>🪙 {formatUzs(user.coins)}</div>
              </div>
            </div>
            <button className="gold-btn" onClick={() => setShowTopUp(true)}>
              <Plus size={18} /> {t.topUp}
            </button>
          </div>

          <div className="glass-card">
            <div style={{ fontWeight: 800, fontSize: 15, marginBottom: 10 }}>{t.ordersHistory}</div>
            {orders.length === 0 ? (
              <div style={{ fontSize: 13, color: 'var(--muted)', textAlign: 'center', padding: 14 }}>
                {t.noOrders}
              </div>
            ) : (
              orders.map((o) => (
                <div
                  key={o.id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 10,
                    padding: '10px 0',
                    borderTop: '1px solid var(--border)',
                  }}
                >
                  <div style={{ fontSize: 24 }}>{o.product_icon}</div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 700, fontSize: 13 }}>
                      {lang === 'ru' ? o.product_title_ru : o.product_title_uz}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--muted)' }}>@{o.recipient_username}</div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontWeight: 700, fontSize: 13 }}>
                      {formatUzs(o.amount_uzs)} {t.currency}
                    </div>
                    <div
                      style={{
                        fontSize: 11,
                        color: o.status === 'completed' ? 'var(--success)' : 'var(--gold-bright)',
                      }}
                    >
                      {o.status === 'completed' ? t.statusDone : t.statusProc}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Checkout Modal */}
      {selectedProduct && user && (
        <CheckoutModal
          product={selectedProduct}
          user={user}
          lang={lang}
          onClose={() => setSelectedProduct(null)}
          onOrderSuccess={(u) => {
            setUser(u);
            api.getOrders().then((r) => setOrders(r.orders));
            api.getLeaderboard().then((r) => setLeaders(r.leaders));
          }}
          onNeedTopUp={() => {
            setSelectedProduct(null);
            setShowTopUp(true);
          }}
        />
      )}

      {/* Top Up Modal */}
      {showTopUp && (
        <TopUpModal
          lang={lang}
          cardNumber={paymentInfo.card_number}
          cardHolder={paymentInfo.card_holder}
          minTopup={paymentInfo.min_topup_uzs}
          onClose={() => setShowTopUp(false)}
          showToast={showToast}
        />
      )}

      {/* Bottom Navigation */}
      <nav className="bottom-nav">
        <button className={`nav-item ${nav === 'shop' ? 'active' : ''}`} onClick={() => setNav('shop')}>
          <ShoppingBag size={20} />
          <span>{t.shop}</span>
        </button>
        <button className={`nav-item ${nav === 'packs' ? 'active' : ''}`} onClick={() => setNav('packs')}>
          <Gift size={20} />
          <span>{t.packs}</span>
        </button>
        <button className={`nav-item ${nav === 'games' ? 'active' : ''}`} onClick={() => setNav('games')}>
          <Dice5 size={20} />
          <span>{t.games}</span>
        </button>
        <button className={`nav-item ${nav === 'rating' ? 'active' : ''}`} onClick={() => setNav('rating')}>
          <Trophy size={20} />
          <span>{t.rating}</span>
        </button>
        <button className={`nav-item ${nav === 'account' ? 'active' : ''}`} onClick={() => setNav('account')}>
          <User size={20} />
          <span>{t.account}</span>
        </button>
      </nav>
    </div>
  );
};
