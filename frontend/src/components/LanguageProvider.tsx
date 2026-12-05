/** Re-renders the app in the chosen language, and gives the Astryx components (dates, "Close"...) the same locale. */
import {Fragment, useEffect, useState, type ReactNode} from 'react';
import {InternationalizationProvider} from '@astryxdesign/core/i18n';
import frFR from '@astryxdesign/core/locales/fr-FR.generated.js';
import {getLang, subscribeLang, type Lang} from '../lib/i18n';

const LOCALE: Record<Lang, string> = {fr: 'fr-FR', en: 'en-US'};

export function LanguageProvider({children}: {children: ReactNode}) {
  const [lang, setLangState] = useState<Lang>(getLang);
  useEffect(() => subscribeLang(setLangState), []);
  return (
    <InternationalizationProvider locale={LOCALE[lang]} messages={{'fr-FR': frFR}}>
      {/* the key re-renders every screen with the new dictionary */}
      <Fragment key={lang}>{children}</Fragment>
    </InternationalizationProvider>
  );
}
