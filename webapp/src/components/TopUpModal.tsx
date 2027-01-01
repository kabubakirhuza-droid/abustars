import React, { useState } from 'react';
import { Copy, Upload, X } from 'lucide-react';
import { api } from '../api';
import { formatUzs, Lang, texts } from '../i18n';

interface TopUpModalProps {
  lang: Lang;
  cardNumber: string;
  cardHolder: string;
  minTopup: number;
  onClose: () => void;
  showToast: (msg: string) => void;
}

export const TopUpModal: React.FC<TopUpModalProps> = ({
  lang,
  cardNumber,
  cardHolder,
  minTopup,
  onClose,
  showToast,
}) => {
  const t = texts[lang];
  const [amount, setAmount] = useState(String(Math.max(25000, minTopup)));
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const copyCard = () => {
    navigator.clipboard?.writeText(cardNumber.replace(/\s+/g, ''));
    showToast(t.copied);
  };

  const handleSubmit = async () => {
    const val = parseInt(amount, 10);
    if (isNaN(val) || val < minTopup) {
      showToast(`Min: ${formatUzs(minTopup)} ${t.currency}`);
      return;
    }
    setSubmitting(true);
    try {
      await api.submitTopUp(val, file);
      showToast(t.topUpSent);
      onClose();
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Xatolik');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-sheet" onClick={(e) => e.stopPropagation()}>
        <div className="modal-top">
          <div className="modal-title">{t.topUp}</div>
          <button className="icon-btn" onClick={onClose}>
            <X size={18} />
          </button>
        </div>

        <p style={{ fontSize: 12, color: 'var(--muted)', marginTop: 0 }}>{t.topUpDesc}</p>

        <div
          className="glass-card"
          style={{
            background: 'linear-gradient(135deg, #2b2210, #17130b)',
            borderColor: 'var(--border-strong)',
          }}
        >
          <div style={{ fontSize: 11, color: 'var(--muted)' }}>{t.cardNumber}</div>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginTop: 6,
            }}
          >
            <div style={{ fontSize: 18, fontWeight: 800, letterSpacing: 1, color: 'var(--gold-bright)' }}>
              {cardNumber}
            </div>
            <button className="icon-btn" onClick={copyCard}>
              <Copy size={16} />
            </button>
          </div>
          <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 6 }}>{cardHolder}</div>
        </div>

        <div style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 6 }}>{t.amountLabel}</div>
          <input
            className="input-box"
            type="number"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
          <div style={{ display: 'flex', gap: 6, marginTop: 8 }}>
            {[15000, 25000, 50000, 100000].map((v) => (
              <button
                key={v}
                className="secondary-btn"
                style={{ padding: '7px 4px', fontSize: 11 }}
                onClick={() => setAmount(String(v))}
              >
                {formatUzs(v)}
              </button>
            ))}
          </div>
        </div>

        <label
          className="secondary-btn"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 8,
            marginBottom: 14,
            borderStyle: 'dashed',
            borderColor: file ? 'var(--success)' : 'var(--border-strong)',
          }}
        >
          <Upload size={16} />
          {file ? `${t.receiptSelected}: ${file.name}` : t.uploadReceipt}
          <input
            type="file"
            accept="image/*,.pdf"
            style={{ display: 'none' }}
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
        </label>

        <button className="gold-btn" disabled={submitting} onClick={handleSubmit}>
          {t.sendRequest}
        </button>
      </div>
    </div>
  );
};
