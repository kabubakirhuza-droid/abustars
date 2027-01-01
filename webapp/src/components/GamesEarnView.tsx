import React, { useState } from 'react';
import { ArrowRightLeft, Copy, Dice5, Users } from 'lucide-react';
import { api, haptic, TaskItem, UserProfile } from '../api';
import { formatUzs, Lang, texts } from '../i18n';

interface GamesEarnViewProps {
  lang: Lang;
  user: UserProfile;
  tasks: TaskItem[];
  onUserUpdated: (user: UserProfile) => void;
  onTasksReload: () => void;
  showToast: (msg: string) => void;
}

export const GamesEarnView: React.FC<GamesEarnViewProps> = ({
  lang,
  user,
  tasks,
  onUserUpdated,
  onTasksReload,
  showToast,
}) => {
  const t = texts[lang];
  const [bet, setBet] = useState(50);
  const [gameMode, setGameMode] = useState<'wheel' | 'flip' | 'dice'>('wheel');
  const [choice, setChoice] = useState('gold');
  const [playing, setPlaying] = useState(false);
  const [lastResult, setLastResult] = useState<string>('');

  const handlePlay = async () => {
    if (playing) return;
    setPlaying(true);
    haptic('medium');
    try {
      const res = await api.playGame(gameMode, bet, choice);
      onUserUpdated(res.user);
      const sign = res.delta_coins >= 0 ? '+' : '';
      setLastResult(
        `${res.outcome_icon} ${res.outcome_label} · ${res.multiplier}x (${sign}${res.delta_coins} 🪙)`
      );
      haptic(res.won ? 'heavy' : 'light');
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Xatolik');
    } finally {
      setPlaying(false);
    }
  };

  const handleExchange = async () => {
    const coinsToSwap = Math.floor(user.coins / 100) * 100;
    if (coinsToSwap < 100) {
      showToast(lang === 'ru' ? 'Минимум 100 монет для обмена' : 'Minimal 100 tanga kerak');
      return;
    }
    try {
      const res = await api.exchangeCoins(coinsToSwap);
      onUserUpdated(res.user);
      showToast(`+${formatUzs(res.uzs_gained)} ${t.currency}!`);
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Xatolik');
    }
  };

  const handleClaimTask = async (task: TaskItem) => {
    if (task.url) {
      window.open(task.url, '_blank');
    }
    try {
      const res = await api.claimTask(task.id);
      onUserUpdated(res.user);
      onTasksReload();
      showToast(`+${formatUzs(task.reward_uzs)} ${t.currency} & +${task.reward_coins} 🪙`);
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Xatolik');
    }
  };

  const copyRefLink = () => {
    const refUrl = `https://t.me/abustars_bot?start=ref_${user.telegram_id}`;
    navigator.clipboard?.writeText(refUrl);
    showToast(t.copied);
  };

  return (
    <div>
      {/* Mini-Games Card */}
      <div className="glass-card" style={{ borderColor: 'var(--border-strong)' }}>
        <div style={{ fontWeight: 800, fontSize: 16, display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <Dice5 size={18} color="#F5B82E" /> {t.gamesTitle}
        </div>

        <div className="cat-tabs" style={{ marginBottom: 10 }}>
          <button
            className={`cat-tab ${gameMode === 'wheel' ? 'active' : ''}`}
            onClick={() => setGameMode('wheel')}
          >
            <span>🎡</span>
            <span>Wheel</span>
          </button>
          <button
            className={`cat-tab ${gameMode === 'flip' ? 'active' : ''}`}
            onClick={() => {
              setGameMode('flip');
              setChoice('gold');
            }}
          >
            <span>🪙</span>
            <span>Coin</span>
          </button>
          <button
            className={`cat-tab ${gameMode === 'dice' ? 'active' : ''}`}
            onClick={() => {
              setGameMode('dice');
              setChoice('high');
            }}
          >
            <span>🎲</span>
            <span>Dice</span>
          </button>
        </div>

        {gameMode === 'flip' && (
          <div className="pill-toggle">
            <button className={choice === 'gold' ? 'active' : ''} onClick={() => setChoice('gold')}>
              🪙 Gold (1.95x)
            </button>
            <button className={choice === 'star' ? 'active' : ''} onClick={() => setChoice('star')}>
              ⭐ Star (1.95x)
            </button>
          </div>
        )}

        {gameMode === 'dice' && (
          <div className="pill-toggle" style={{ gridTemplateColumns: '1fr 1fr 1fr' }}>
            <button className={choice === 'low' ? 'active' : ''} onClick={() => setChoice('low')}>
              1–3 (1.9x)
            </button>
            <button className={choice === 'high' ? 'active' : ''} onClick={() => setChoice('high')}>
              4–6 (1.9x)
            </button>
            <button className={choice === 'six' ? 'active' : ''} onClick={() => setChoice('six')}>
              6 (5x)
            </button>
          </div>
        )}

        <div style={{ display: 'flex', gap: 6, marginBottom: 10 }}>
          {[25, 50, 100, 250].map((v) => (
            <button
              key={v}
              className="secondary-btn"
              style={{
                padding: '8px 4px',
                borderColor: bet === v ? 'var(--gold)' : 'var(--border)',
                color: bet === v ? 'var(--gold-bright)' : 'var(--text)',
              }}
              onClick={() => setBet(v)}
            >
              🪙 {v}
            </button>
          ))}
        </div>

        {lastResult && (
          <div
            style={{
              textAlign: 'center',
              padding: 10,
              borderRadius: 12,
              background: 'var(--surface-2)',
              fontWeight: 800,
              marginBottom: 10,
              color: 'var(--gold-bright)',
            }}
          >
            {lastResult}
          </div>
        )}

        <button className="gold-btn" disabled={playing} onClick={handlePlay}>
          {t.playBtn} · 🪙 {bet}
        </button>
      </div>

      {/* Coin -> UZS Exchange */}
      <div className="glass-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
          <div>
            <div style={{ fontWeight: 800, fontSize: 15, display: 'flex', alignItems: 'center', gap: 6 }}>
              <ArrowRightLeft size={16} color="#F5B82E" /> {t.exchangeTitle}
            </div>
            <div style={{ fontSize: 12, color: 'var(--muted)' }}>{t.exchangeRate}</div>
          </div>
          <div style={{ fontWeight: 800, color: 'var(--gold-bright)' }}>🪙 {formatUzs(user.coins)}</div>
        </div>
        <button className="secondary-btn" onClick={handleExchange}>
          {t.exchangeBtn} ({formatUzs(Math.floor(user.coins / 100) * 100)} 🪙 →{' '}
          {formatUzs(Math.floor(user.coins / 100) * 2000)} {t.currency})
        </button>
      </div>

      {/* Referral Card */}
      <div className="glass-card">
        <div style={{ fontWeight: 800, fontSize: 15, display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
          <Users size={16} color="#F5B82E" /> {t.referralTitle}
        </div>
        <div style={{ fontSize: 12, color: 'var(--muted)', marginBottom: 10 }}>{t.referralDesc}</div>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 10 }}>
          <span>👥 {user.referral_count}</span>
          <strong style={{ color: 'var(--gold-bright)' }}>
            +{formatUzs(user.referral_earnings)} {t.currency}
          </strong>
        </div>
        <button className="gold-btn" onClick={copyRefLink}>
          <Copy size={16} /> {t.copyLink}
        </button>
      </div>

      {/* Tasks */}
      <div className="glass-card">
        <div style={{ fontWeight: 800, fontSize: 15, marginBottom: 10 }}>{t.earnTasks}</div>
        {tasks.map((task) => (
          <div
            key={task.id}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              padding: '10px 0',
              borderTop: '1px solid var(--border)',
            }}
          >
            <div style={{ fontSize: 24 }}>{task.icon}</div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 700, fontSize: 13 }}>
                {lang === 'ru' ? task.title_ru : task.title_uz}
              </div>
              <div style={{ fontSize: 11, color: 'var(--gold-bright)' }}>
                +{formatUzs(task.reward_uzs)} {t.currency} · +{task.reward_coins} 🪙
              </div>
            </div>
            <button
              className={task.completed ? 'secondary-btn' : 'gold-btn'}
              style={{ width: 'auto', padding: '8px 12px', fontSize: 12 }}
              disabled={Boolean(task.completed)}
              onClick={() => handleClaimTask(task)}
            >
              {task.completed ? t.claimed : t.claim}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
