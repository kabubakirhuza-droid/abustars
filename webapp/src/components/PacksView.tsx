import React, { useEffect, useState } from 'react';
import { Gift, Sparkles, Timer } from 'lucide-react';
import { api, haptic, PackItem, PackReward, UserProfile } from '../api';
import { formatUzs, Lang, texts } from '../i18n';

interface PacksViewProps {
  lang: Lang;
  packs: PackItem[];
  dailyRemaining: number;
  onUserUpdated: (user: UserProfile, resetDaily?: boolean) => void;
  showToast: (msg: string) => void;
}

export const PacksView: React.FC<PacksViewProps> = ({
  lang,
  packs,
  dailyRemaining,
  onUserUpdated,
  showToast,
}) => {
  const t = texts[lang];
  const [countdown, setCountdown] = useState(dailyRemaining);
  const [spinningPack, setSpinningPack] = useState<PackItem | null>(null);
  const [strip, setStrip] = useState<PackReward[]>([]);
  const [offsetPx, setOffsetPx] = useState(0);
  const [winner, setWinner] = useState<PackReward | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setCountdown(dailyRemaining);
  }, [dailyRemaining]);

  useEffect(() => {
    if (countdown <= 0) return;
    const id = setInterval(() => setCountdown((c) => Math.max(0, c - 1)), 1000);
    return () => clearInterval(id);
  }, [countdown]);

  const formatHMS = (sec: number) => {
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    return [h, m, s].map((v) => String(v).padStart(2, '0')).join(':');
  };

  const handleOpen = async (pack: PackItem, payWith: 'uzs' | 'coins') => {
    if (busy) return;
    setBusy(true);
    setWinner(null);
    setSpinningPack(pack);
    setOffsetPx(0);
    haptic('medium');
    try {
      const res = await api.openPack(pack.slug, payWith);
      setStrip(res.strip);
      requestAnimationFrame(() => {
        // Each cell is 82px + 8px gap = 90px. Center winner at index 19 inside ~380px viewport
        setTimeout(() => {
          setOffsetPx(res.winner_index * 90 - 145);
        }, 60);
      });
      setTimeout(() => {
        setWinner(res.winner);
        haptic('heavy');
        onUserUpdated(res.user, pack.tier === 'daily');
        setBusy(false);
      }, 3300);
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Xatolik');
      setSpinningPack(null);
      setBusy(false);
    }
  };

  const dailyPack = packs.find((p) => p.tier === 'daily');
  const paidPacks = packs.filter((p) => p.tier !== 'daily');

  return (
    <div>
      {dailyPack && (
        <div
          className="glass-card"
          style={{
            background: 'linear-gradient(135deg, rgba(245,184,46,0.22), rgba(23,21,18,0.95))',
            borderColor: 'var(--border-strong)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
            <div style={{ fontSize: 42 }}>{dailyPack.icon}</div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 800, fontSize: 16, color: 'var(--gold-bright)' }}>
                {lang === 'ru' ? dailyPack.title_ru : dailyPack.title_uz}
              </div>
              <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2 }}>
                {lang === 'ru' ? dailyPack.desc_ru : dailyPack.desc_uz}
              </div>
            </div>
          </div>

          {countdown > 0 ? (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 8,
                padding: 12,
                borderRadius: 12,
                background: 'var(--surface-2)',
                fontWeight: 700,
                fontSize: 13,
                color: 'var(--gold-bright)',
              }}
            >
              <Timer size={16} /> {t.dailyPackNext} {formatHMS(countdown)}
            </div>
          ) : (
            <button className="gold-btn" disabled={busy} onClick={() => handleOpen(dailyPack, 'uzs')}>
              <Gift size={18} /> {t.dailyPackReady}
            </button>
          )}
        </div>
      )}

      {spinningPack && strip.length > 0 && (
        <div className="glass-card" style={{ borderColor: 'var(--gold)' }}>
          <div style={{ fontWeight: 800, fontSize: 14, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Sparkles size={15} color="#F5B82E" />
            {lang === 'ru' ? spinningPack.title_ru : spinningPack.title_uz}
          </div>
          <div className="roulette-viewport">
            <div className="roulette-pointer" />
            <div
              className="roulette-track"
              style={{
                transform: `translateX(-${offsetPx}px)`,
                transition: offsetPx > 0 ? 'transform 3.1s cubic-bezier(0.12, 0.84, 0.18, 1)' : 'none',
              }}
            >
              {strip.map((item, idx) => (
                <div key={idx} className="roulette-cell">
                  <div style={{ fontSize: 26 }}>{item.icon}</div>
                  <div>{lang === 'ru' ? item.label_ru : item.label_uz}</div>
                </div>
              ))}
            </div>
          </div>
          {winner && (
            <div
              style={{
                textAlign: 'center',
                padding: 10,
                borderRadius: 12,
                background: 'rgba(48, 196, 141, 0.12)',
                border: '1px solid rgba(48, 196, 141, 0.35)',
                fontWeight: 800,
                color: 'var(--success)',
              }}
            >
              🎉 {t.congrats} {winner.icon} {lang === 'ru' ? winner.label_ru : winner.label_uz}
            </div>
          )}
        </div>
      )}

      {paidPacks.map((pack) => (
        <div key={pack.id} className="glass-card" style={{ borderColor: `${pack.accent}55` }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 10 }}>
            <div style={{ fontSize: 38 }}>{pack.icon}</div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 800, fontSize: 16, color: pack.accent }}>
                {lang === 'ru' ? pack.title_ru : pack.title_uz}
              </div>
              <div style={{ fontSize: 12, color: 'var(--muted)' }}>
                {lang === 'ru' ? pack.desc_ru : pack.desc_uz}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
            {pack.rewards.map((r, i) => (
              <span
                key={i}
                style={{
                  fontSize: 11,
                  padding: '4px 8px',
                  borderRadius: 8,
                  background: 'var(--surface-2)',
                  border: '1px solid var(--border)',
                }}
              >
                {r.icon} {lang === 'ru' ? r.label_ru : r.label_uz}
              </span>
            ))}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            <button className="gold-btn" disabled={busy} onClick={() => handleOpen(pack, 'uzs')}>
              {formatUzs(pack.price_uzs)} {t.currency}
            </button>
            <button className="secondary-btn" disabled={busy} onClick={() => handleOpen(pack, 'coins')}>
              🪙 {formatUzs(pack.price_coins)} {t.coins}
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};
