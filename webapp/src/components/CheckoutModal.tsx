import React, { useEffect, useState } from 'react';
import { Check, CheckCircle2, Clock, Sparkles, X } from 'lucide-react';
import { api, haptic, OrderRecord, Product, UserProfile } from '../api';
import { formatUzs, Lang, texts } from '../i18n';
import { SlideToPay } from './SlideToPay';

interface CheckoutModalProps {
  product: Product;
  user: UserProfile;
  lang: Lang;
  onClose: () => void;
  onOrderSuccess: (updatedUser: UserProfile) => void;
  onNeedTopUp: () => void;
}

export const CheckoutModal: React.FC<CheckoutModalProps> = ({
  product,
  user,
  lang,
  onClose,
  onOrderSuccess,
  onNeedTopUp,
}) => {
  const t = texts[lang];
  const [isSelf, setIsSelf] = useState(false);
  const [username, setUsername] = useState('');
  const [lookup, setLookup] = useState<{ found: boolean; display_name?: string; bio?: string } | null>(null);
  const [giftMessage, setGiftMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [activeOrder, setActiveOrder] = useState<OrderRecord | null>(null);
  const [elapsedSec, setElapsedSec] = useState(0);

  const title = lang === 'ru' ? product.title_ru : product.title_uz;
  const enoughBalance = user.balance_uzs >= product.price_uzs;
  const remainingBalance = user.balance_uzs - product.price_uzs;

  useEffect(() => {
    if (isSelf) {
      setLookup(null);
      return;
    }
    const clean = username.trim().replace(/^@/, '');
    if (clean.length < 4) {
      setLookup(null);
      return;
    }
    const timer = setTimeout(() => {
      api.lookupUser(clean).then(setLookup).catch(() => setLookup(null));
    }, 280);
    return () => clearTimeout(timer);
  }, [username, isSelf]);

  useEffect(() => {
    if (!activeOrder || activeOrder.status !== 'processing') return;
    const tick = setInterval(() => {
      setElapsedSec((s) => s + 1);
    }, 1000);
    const poll = setInterval(async () => {
      try {
        const res = await api.getOrder(activeOrder.id);
        setActiveOrder(res.order);
        if (res.order.status === 'completed') {
          haptic('heavy');
        }
      } catch {
        // ignore transient poll error
      }
    }, 1000);
    return () => {
      clearInterval(tick);
      clearInterval(poll);
    };
  }, [activeOrder]);

  const handleConfirm = async () => {
    if (!enoughBalance) {
      onNeedTopUp();
      return;
    }
    const target = isSelf ? user.username || `id${user.telegram_id}` : username.trim().replace(/^@/, '');
    if (!isSelf && target.length < 4) {
      setError(t.usernameHint);
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await api.createOrder({
        product_id: product.id,
        is_self: isSelf,
        recipient_username: target,
        gift_message: giftMessage,
      });
      setActiveOrder(res.order);
      onOrderSuccess(res.user);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Xatolik');
    } finally {
      setSubmitting(false);
    }
  };

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-sheet" onClick={(e) => e.stopPropagation()}>
        {!activeOrder ? (
          <>
            <div className="modal-top">
              <div className="modal-title">{t.confirmOrder}</div>
              <button className="icon-btn" onClick={onClose}>
                <X size={18} />
              </button>
            </div>

            <div
              className="glass-card"
              style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14 }}
            >
              <div style={{ fontSize: 38 }}>{product.icon}</div>
              <div>
                <div style={{ fontWeight: 800, fontSize: 16 }}>{title}</div>
                <div style={{ fontSize: 12, color: 'var(--gold-bright)' }}>
                  {lang === 'ru' ? product.subtitle_ru : product.subtitle_uz} · -{product.discount_pct}%
                </div>
              </div>
            </div>

            <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>{t.whoToSend}</div>
            <div className="pill-toggle">
              <button className={isSelf ? 'active' : ''} onClick={() => setIsSelf(true)}>
                {t.toSelf}
              </button>
              <button className={!isSelf ? 'active' : ''} onClick={() => setIsSelf(false)}>
                {t.toOther}
              </button>
            </div>

            {!isSelf && (
              <div style={{ marginBottom: 12 }}>
                <input
                  className="input-box"
                  placeholder="@username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                />
                <div style={{ fontSize: 11, color: 'var(--muted)', marginTop: 5 }}>{t.usernameHint}</div>
                {lookup?.found && (
                  <div className="found-user-card">
                    <div className="avatar-circle" style={{ width: 34, height: 34, fontSize: 14 }}>
                      {(lookup.display_name || 'U')[0]}
                    </div>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 700, fontSize: 13 }}>{lookup.display_name}</div>
                      <div style={{ fontSize: 11, color: 'var(--muted)' }}>
                        @{username.trim().replace(/^@/, '')}
                      </div>
                    </div>
                    <span
                      style={{
                        fontSize: 11,
                        fontWeight: 700,
                        color: 'var(--success)',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 3,
                      }}
                    >
                      <Check size={14} /> {t.found}
                    </span>
                  </div>
                )}
              </div>
            )}

            {product.category === 'gifts' && (
              <div style={{ marginBottom: 10 }}>
                <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 6 }}>{t.writeMessage}</div>
                <input
                  className="input-box"
                  placeholder={t.messagePlaceholder}
                  value={giftMessage}
                  onChange={(e) => setGiftMessage(e.target.value)}
                  maxLength={120}
                />
                <div style={{ fontSize: 11, color: 'var(--muted)', marginTop: 5 }}>{t.anonHint}</div>
              </div>
            )}

            <div className="summary-box">
              <div className="summary-row">
                <span style={{ color: 'var(--muted)' }}>{t.price}</span>
                <strong>
                  {formatUzs(product.price_uzs)} {t.currency}
                </strong>
              </div>
              <div className="summary-row">
                <span style={{ color: 'var(--muted)' }}>{t.yourBalance}</span>
                <strong>
                  {formatUzs(user.balance_uzs)} {t.currency}
                </strong>
              </div>
              <div className="summary-row" style={{ borderTop: '1px solid var(--border)', marginTop: 6, paddingTop: 8 }}>
                <span style={{ color: 'var(--muted)' }}>{t.afterPurchase}</span>
                <strong style={{ color: enoughBalance ? 'var(--gold-bright)' : 'var(--danger)' }}>
                  {enoughBalance ? `${formatUzs(remainingBalance)} ${t.currency}` : '0'}
                </strong>
              </div>
            </div>

            <div
              style={{
                textAlign: 'center',
                fontSize: 11,
                color: 'var(--muted)',
                marginBottom: 10,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 5,
              }}
            >
              <Sparkles size={13} color="#F5B82E" /> {t.deliveryHint}
            </div>

            {error && (
              <div style={{ color: 'var(--danger)', fontSize: 12, textAlign: 'center', marginBottom: 10 }}>
                {error}
              </div>
            )}

            {enoughBalance ? (
              <SlideToPay
                disabled={submitting || (!isSelf && username.trim().replace(/^@/, '').length < 4)}
                label={`${t.slideToPay} · ${formatUzs(product.price_uzs)} ${t.currency}`}
                onConfirm={handleConfirm}
              />
            ) : (
              <button className="gold-btn" onClick={onNeedTopUp}>
                {t.insufficientBalance}
              </button>
            )}
          </>
        ) : activeOrder.status === 'processing' ? (
          <div style={{ textAlign: 'center' }}>
            <div className="modal-top">
              <div className="modal-title">
                {title} {t.onTheWay}
              </div>
              <button className="icon-btn" onClick={onClose}>
                <X size={18} />
              </button>
            </div>

            <div className="delivery-ring spinning">
              <div style={{ fontSize: 34 }}>{product.icon}</div>
              <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--gold-bright)' }}>
                {formatTimer(elapsedSec)}
              </div>
              <div style={{ fontSize: 10, color: 'var(--muted)' }}>{t.elapsed}</div>
            </div>

            <p style={{ fontSize: 12, color: 'var(--muted)', margin: '0 8px 14px' }}>{t.deliveringInfo}</p>

            <div className="step-list">
              <div className="step-item done">
                <CheckCircle2 size={16} color="#F5B82E" /> {t.stepPaid}
              </div>
              <div className="step-item active">
                <Clock size={16} color="#FFD978" /> {t.stepSending}
              </div>
              <div className="step-item">
                <div style={{ width: 16, height: 16, borderRadius: '50%', border: '1.5px solid var(--muted)' }} />
                {t.stepDelivered}
              </div>
            </div>

            <button className="gold-btn" onClick={onClose}>
              {t.close}
            </button>
          </div>
        ) : (
          <div style={{ textAlign: 'center' }}>
            <div className="modal-top">
              <div className="modal-title">{title}</div>
              <button className="icon-btn" onClick={onClose}>
                <X size={18} />
              </button>
            </div>

            <div
              style={{
                width: 82,
                height: 82,
                borderRadius: '50%',
                margin: '16px auto',
                background: 'linear-gradient(180deg, #ffd978, #d49415)',
                color: '#161106',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: '0 0 36px rgba(245, 184, 46, 0.45)',
              }}
            >
              <Check size={42} strokeWidth={3} />
            </div>

            <div style={{ fontSize: 16, fontWeight: 800, marginBottom: 6 }}>
              @{activeOrder.recipient_username} {t.deliveredTo}
            </div>
            <div
              style={{
                display: 'inline-block',
                fontSize: 12,
                fontWeight: 700,
                padding: '4px 10px',
                borderRadius: 999,
                background: 'rgba(48, 196, 141, 0.14)',
                color: 'var(--success)',
                marginBottom: 16,
              }}
            >
              ⚡ {activeOrder.delivery_seconds}s {t.deliveredIn}
            </div>

            <div className="summary-box" style={{ textAlign: 'left' }}>
              <div className="summary-row">
                <span style={{ color: 'var(--muted)' }}>#</span>
                <strong>{activeOrder.id}</strong>
              </div>
              <div className="summary-row">
                <span style={{ color: 'var(--muted)' }}>{t.whoToSend}</span>
                <strong>@{activeOrder.recipient_username}</strong>
              </div>
              <div className="summary-row">
                <span style={{ color: 'var(--muted)' }}>{t.price}</span>
                <strong>
                  {formatUzs(activeOrder.amount_uzs)} {t.currency}
                </strong>
              </div>
            </div>

            <button className="gold-btn" onClick={onClose}>
              {t.close}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
