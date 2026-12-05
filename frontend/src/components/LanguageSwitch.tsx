/** "FR | EN" in the top bar of every page, before and after sign in. */
import {useEffect, useState} from 'react';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {getLang, LANGS, setLang, subscribeLang, t, type Lang} from '../lib/i18n';

export function LanguageSwitch() {
  const [lang, setLangState] = useState<Lang>(getLang);
  useEffect(() => subscribeLang(setLangState), []);
  return (
    <SegmentedControl label={t.lang.label} value={lang} onChange={v => setLang(v as Lang)} size="sm">
      {LANGS.map(l => (
        <SegmentedControlItem key={l} value={l} label={t.lang[l]} />
      ))}
    </SegmentedControl>
  );
}
