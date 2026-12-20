import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

/**
 * Lightweight, dependency-free internationalization layer.
 *
 * English is the default and the source of truth for keys. Other locales fall
 * back to English key-by-key, so untranslated strings never render as raw keys.
 * Only strings that have been reviewed are translated here; see
 * docs/community/TRANSLATIONS.md for the status of the remaining UI text.
 */

export type Locale = 'en' | 'zh-CN' | 'zh-TW' | 'es' | 'pt' | 'fr';

export const LOCALES: { code: Locale; label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'zh-CN', label: '简体中文' },
  { code: 'zh-TW', label: '繁體中文' },
  { code: 'es', label: 'Español' },
  { code: 'pt', label: 'Português' },
  { code: 'fr', label: 'Français' },
];

const STORAGE_KEY = 'oc-locale';

const en = {
  'nav.currentLearning': 'Current Learning',
  'nav.myCourses': 'My Courses',
  'nav.activeDownloads': 'Active Downloads',
  'nav.slugDl': 'Course Slug DL',
  'nav.settings': 'Settings',
  'nav.library': 'Library',
  'app.offlinePlatform': 'Offline Platform',
  'account.checking': 'Checking account…',
  'account.connecting': 'Connecting…',
  'account.backendOffline': 'Backend offline',
  'account.user': 'User {id}',
  'account.loginSuccess': 'Login successful',
  'account.waitingLogin': 'Waiting for you to sign in…',
  'account.verifying': 'Verifying your Coursera session…',
  'account.cancel': 'Cancel',
  'account.connected': 'Coursera connected',
  'account.sessionExpired': 'Session expired',
  'account.notConnected': 'Not connected',
  'account.login': 'Login to Coursera',
  'account.reconnect': 'Reconnect to Coursera',
  'account.logout': 'Logout',
  'account.loggingOut': 'Logging out…',
  'theme.toLight': 'Switch to light theme',
  'theme.toDark': 'Switch to dark theme',
  'language.label': 'Language',
} as const;

export type MessageKey = keyof typeof en;

type Translations = Partial<Record<MessageKey, string>>;

const translations: Record<Exclude<Locale, 'en'>, Translations> = {
  'zh-CN': {
    'nav.currentLearning': '当前学习',
    'nav.myCourses': '我的课程',
    'nav.activeDownloads': '正在下载',
    'nav.slugDl': '课程 Slug 下载',
    'nav.settings': '设置',
    'nav.library': '课程库',
    'app.offlinePlatform': '离线平台',
    'account.checking': '正在检查账户…',
    'account.connecting': '正在连接…',
    'account.backendOffline': '后端离线',
    'account.user': '用户 {id}',
    'account.loginSuccess': '登录成功',
    'account.waitingLogin': '等待您登录…',
    'account.verifying': '正在验证 Coursera 会话…',
    'account.cancel': '取消',
    'account.connected': '已连接 Coursera',
    'account.sessionExpired': '会话已过期',
    'account.notConnected': '未连接',
    'account.login': '登录 Coursera',
    'account.reconnect': '重新连接 Coursera',
    'account.logout': '退出登录',
    'account.loggingOut': '正在退出…',
    'theme.toLight': '切换到浅色主题',
    'theme.toDark': '切换到深色主题',
    'language.label': '语言',
  },
  'zh-TW': {
    'nav.currentLearning': '當前學習',
    'nav.myCourses': '我的課程',
    'nav.activeDownloads': '正在下載',
    'nav.slugDl': '課程 Slug 下載',
    'nav.settings': '設定',
    'nav.library': '課程庫',
    'app.offlinePlatform': '離線平台',
    'account.checking': '正在檢查帳戶…',
    'account.connecting': '正在連線…',
    'account.backendOffline': '後端離線',
    'account.user': '使用者 {id}',
    'account.loginSuccess': '登入成功',
    'account.waitingLogin': '等待您登入…',
    'account.verifying': '正在驗證 Coursera 工作階段…',
    'account.cancel': '取消',
    'account.connected': '已連線 Coursera',
    'account.sessionExpired': '工作階段已過期',
    'account.notConnected': '未連線',
    'account.login': '登入 Coursera',
    'account.reconnect': '重新連線 Coursera',
    'account.logout': '登出',
    'account.loggingOut': '正在登出…',
    'theme.toLight': '切換到淺色主題',
    'theme.toDark': '切換到深色主題',
    'language.label': '語言',
  },
  es: {
    'nav.currentLearning': 'Aprendizaje actual',
    'nav.myCourses': 'Mis cursos',
    'nav.activeDownloads': 'Descargas activas',
    'nav.slugDl': 'Descarga por slug',
    'nav.settings': 'Configuración',
    'nav.library': 'Biblioteca',
    'app.offlinePlatform': 'Plataforma sin conexión',
    'account.checking': 'Comprobando la cuenta…',
    'account.connecting': 'Conectando…',
    'account.backendOffline': 'Servidor desconectado',
    'account.user': 'Usuario {id}',
    'account.loginSuccess': 'Inicio de sesión correcto',
    'account.waitingLogin': 'Esperando a que inicies sesión…',
    'account.verifying': 'Verificando tu sesión de Coursera…',
    'account.cancel': 'Cancelar',
    'account.connected': 'Coursera conectado',
    'account.sessionExpired': 'Sesión caducada',
    'account.notConnected': 'No conectado',
    'account.login': 'Iniciar sesión en Coursera',
    'account.reconnect': 'Reconectar con Coursera',
    'account.logout': 'Cerrar sesión',
    'account.loggingOut': 'Cerrando sesión…',
    'theme.toLight': 'Cambiar a tema claro',
    'theme.toDark': 'Cambiar a tema oscuro',
    'language.label': 'Idioma',
  },
  pt: {
    'nav.currentLearning': 'Aprendizagem atual',
    'nav.myCourses': 'Meus cursos',
    'nav.activeDownloads': 'Downloads ativos',
    'nav.slugDl': 'Download por slug',
    'nav.settings': 'Configurações',
    'nav.library': 'Biblioteca',
    'app.offlinePlatform': 'Plataforma offline',
    'account.checking': 'Verificando a conta…',
    'account.connecting': 'Conectando…',
    'account.backendOffline': 'Servidor offline',
    'account.user': 'Usuário {id}',
    'account.loginSuccess': 'Login realizado',
    'account.waitingLogin': 'Aguardando você fazer login…',
    'account.verifying': 'Verificando sua sessão do Coursera…',
    'account.cancel': 'Cancelar',
    'account.connected': 'Coursera conectado',
    'account.sessionExpired': 'Sessão expirada',
    'account.notConnected': 'Não conectado',
    'account.login': 'Fazer login no Coursera',
    'account.reconnect': 'Reconectar ao Coursera',
    'account.logout': 'Sair',
    'account.loggingOut': 'Saindo…',
    'theme.toLight': 'Mudar para tema claro',
    'theme.toDark': 'Mudar para tema escuro',
    'language.label': 'Idioma',
  },
  fr: {
    'nav.currentLearning': 'Apprentissage en cours',
    'nav.myCourses': 'Mes cours',
    'nav.activeDownloads': 'Téléchargements actifs',
    'nav.slugDl': 'Téléchargement par slug',
    'nav.settings': 'Paramètres',
    'nav.library': 'Bibliothèque',
    'app.offlinePlatform': 'Plateforme hors ligne',
    'account.checking': 'Vérification du compte…',
    'account.connecting': 'Connexion…',
    'account.backendOffline': 'Serveur hors ligne',
    'account.user': 'Utilisateur {id}',
    'account.loginSuccess': 'Connexion réussie',
    'account.waitingLogin': 'En attente de votre connexion…',
    'account.verifying': 'Vérification de votre session Coursera…',
    'account.cancel': 'Annuler',
    'account.connected': 'Coursera connecté',
    'account.sessionExpired': 'Session expirée',
    'account.notConnected': 'Non connecté',
    'account.login': 'Se connecter à Coursera',
    'account.reconnect': 'Reconnecter à Coursera',
    'account.logout': 'Se déconnecter',
    'account.loggingOut': 'Déconnexion…',
    'theme.toLight': 'Passer au thème clair',
    'theme.toDark': 'Passer au thème sombre',
    'language.label': 'Langue',
  },
};

export function isLocale(value: unknown): value is Locale {
  return typeof value === 'string' && LOCALES.some((item) => item.code === value);
}

/** Map a browser language tag (e.g. `zh-TW`, `pt-BR`) onto a supported locale. */
export function normalizeLocale(tag: string | null | undefined): Locale {
  const value = (tag || '').trim().toLowerCase();
  if (!value) return 'en';
  if (value === 'zh') return 'zh-CN';
  if (value === 'zh-cn' || value === 'zh-sg' || value === 'zh-hans' || value.startsWith('zh-hans-')) return 'zh-CN';
  if (value === 'zh-tw' || value === 'zh-hk' || value === 'zh-hant' || value.startsWith('zh-hant-')) return 'zh-TW';
  if (value.startsWith('zh')) return 'zh-CN';
  const base = value.split('-')[0];
  if (base === 'es') return 'es';
  if (base === 'pt') return 'pt';
  if (base === 'fr') return 'fr';
  if (base === 'en') return 'en';
  return 'en';
}

export function translate(
  locale: Locale,
  key: MessageKey,
  values?: Record<string, string | number>,
): string {
  const template =
    (locale !== 'en' ? translations[locale][key] : undefined) ?? en[key] ?? key;
  if (!values) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in values ? String(values[name]) : match,
  );
}

function readStoredLocale(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

export function detectLocale(
  saved: string | null = readStoredLocale(),
  browser: string | undefined = typeof navigator === 'undefined' ? undefined : navigator.language,
): Locale {
  return isLocale(saved) ? saved : normalizeLocale(browser);
}

type I18nValue = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: (key: MessageKey) => string;
};

const defaultContext: I18nValue = {
  locale: 'en',
  setLocale: () => {},
  t: (key) => translate('en', key),
};

const I18nContext = createContext<I18nValue>(defaultContext);

export function I18nProvider({
  children,
  initialLocale,
}: {
  children: ReactNode;
  initialLocale?: Locale;
}) {
  const [locale, setLocaleState] = useState<Locale>(() => initialLocale ?? detectLocale());

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const value = useMemo<I18nValue>(
    () => ({
      locale,
      setLocale: (next: Locale) => {
        setLocaleState(next);
        try {
          localStorage.setItem(STORAGE_KEY, next);
        } catch {
          // Storage may be unavailable (private mode); switching still works for this tab.
        }
      },
      t: (key) => translate(locale, key),
    }),
    [locale],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nValue {
  return useContext(I18nContext);
}

export function LocaleSwitcher({ className = '' }: { className?: string }) {
  const { locale, setLocale, t } = useI18n();
  return (
    <select
      aria-label={t('language.label')}
      title={t('language.label')}
      value={locale}
      onChange={(event) => {
        const next = event.target.value;
        if (isLocale(next)) setLocale(next);
      }}
      className={`rounded-md border border-slate-300 bg-white px-1.5 py-1 text-[11px] text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 ${className}`}
    >
      {LOCALES.map((item) => (
        <option key={item.code} value={item.code}>
          {item.label}
        </option>
      ))}
    </select>
  );
}
