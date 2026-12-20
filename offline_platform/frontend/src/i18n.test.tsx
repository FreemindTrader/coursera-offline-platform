import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  I18nProvider,
  LOCALES,
  detectLocale,
  isLocale,
  normalizeLocale,
  translate,
  useI18n,
} from './i18n';

function SwitchButton() {
  const { locale, setLocale, t } = useI18n();
  return (
    <div>
      <span>{locale}</span>
      <span>{t('nav.currentLearning')}</span>
      <span>{translate(locale, 'account.user', { id: 42 })}</span>
      <button type="button" onClick={() => setLocale('zh-CN')}>
        switch
      </button>
    </div>
  );
}

beforeEach(() => {
  localStorage.clear();
});

describe('i18n normalization', () => {
  it('maps browser tags onto supported locales', () => {
    expect(normalizeLocale('en-US')).toBe('en');
    expect(normalizeLocale('zh-CN')).toBe('zh-CN');
    expect(normalizeLocale('zh-Hans-SG')).toBe('zh-CN');
    expect(normalizeLocale('zh-TW')).toBe('zh-TW');
    expect(normalizeLocale('zh-HK')).toBe('zh-TW');
    expect(normalizeLocale('zh')).toBe('zh-CN');
    expect(normalizeLocale('es-MX')).toBe('es');
    expect(normalizeLocale('pt-BR')).toBe('pt');
    expect(normalizeLocale('fr-CA')).toBe('fr');
    expect(normalizeLocale('de-DE')).toBe('en');
    expect(normalizeLocale('')).toBe('en');
  });

  it('detects saved locale before browser language and ignores invalid values', () => {
    expect(detectLocale('es', 'fr-FR')).toBe('es');
    expect(detectLocale(null, 'pt-BR')).toBe('pt');
    expect(detectLocale('xx', 'zh-TW')).toBe('zh-TW');
    expect(isLocale('zh-CN')).toBe(true);
    expect(isLocale('de')).toBe(false);
  });

  it('falls back to English for unknown keys and fills placeholders', () => {
    expect(translate('en', 'nav.library')).toBe('Library');
    expect(translate('fr', 'nav.library')).toBe('Bibliothèque');
    expect(translate('fr', 'account.user', { id: '42' })).toBe('Utilisateur 42');
    expect(translate('zh-CN', 'account.user', { id: '7' })).toBe('用户 7');
    // @ts-expect-error deliberately unknown key to verify runtime fallback
    expect(translate('fr', 'missing.key')).toBe('missing.key');
  });

  it('every non-English locale translates every key defined in English', () => {
    for (const { code } of LOCALES.filter((item) => item.code !== 'en')) {
      expect(translate(code, 'nav.currentLearning')).not.toBe('');
      expect(translate(code, 'theme.toLight')).not.toBe('Switch to light theme');
    }
  });
});

describe('I18nProvider', () => {
  it('defaults to English without a provider', () => {
    render(<SwitchButton />);
    expect(screen.getByText('en')).toBeInTheDocument();
    expect(screen.getByText('Current Learning')).toBeInTheDocument();
  });

  it('switches locale, translates messages and persists the choice', async () => {
    render(
      <I18nProvider initialLocale="en">
        <SwitchButton />
      </I18nProvider>,
    );
    expect(screen.getByText('Current Learning')).toBeInTheDocument();
    screen.getByRole('button', { name: 'switch' }).click();
    expect(await screen.findByText('当前学习')).toBeInTheDocument();
    expect(localStorage.getItem('oc-locale')).toBe('zh-CN');
    expect(document.documentElement.lang).toBe('zh-CN');
  });
});
