/**
 * "Pourquoi ?" (CU12 for the student, CU36 for the organisme): shows the explanation of a match, clamped to
 * 3 lines with "Voir plus". `load` fetches it on first open when it is not already in the page.
 */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {Button} from '@astryxdesign/core/Button';
import {Text} from '@astryxdesign/core/Text';
import {Icon} from '@astryxdesign/core/Icon';
import {QuestionMarkCircleIcon} from '@heroicons/react/24/outline';
import {subscribeLang, t} from '../lib/i18n';
import {Advice} from './MatchDetails';
import {AiUnavailableBanner, Loading} from './States';

type Explanation = {texte: string | null; ia?: {disponible: boolean; message?: string | null}};

export function WhyButton({text, load}: {text?: string | null; load?: () => Promise<Explanation>}) {
  const [isOpen, setIsOpen] = useState(false);
  const [loaded, setLoaded] = useState<Explanation | null>(text !== undefined ? {texte: text} : null);
  const [isLoading, setIsLoading] = useState(false);
  // the text given by the page follows its data (FR | EN switch); a fetched one is fetched again in the new language
  useEffect(() => {
    if (text !== undefined) setLoaded({texte: text});
  }, [text]);
  useEffect(() => {
    const stop = subscribeLang(() => {
      if (text === undefined) {
        setLoaded(null);
        setIsOpen(false);
      }
    });
    return () => {
      stop();
    };
  }, [text]);
  const open = async () => {
    setIsOpen(o => !o);
    if (loaded || !load) return;
    setIsLoading(true);
    try {
      setLoaded(await load());
    } catch (e) {
      setLoaded({texte: null, ia: {disponible: false, message: (e as Error).message}});
    } finally {
      setIsLoading(false);
    }
  };
  return (
    <VStack gap={2} hAlign="stretch">
      <VStack hAlign="start">
        <Button
          label={isOpen ? t.reco.hideWhy : t.reco.why}
          variant="secondary"
          size="sm"
          icon={<Icon icon={QuestionMarkCircleIcon} size="sm" />}
          aria-expanded={isOpen}
          onClick={() => void open()}
        />
      </VStack>
      {isOpen &&
        (isLoading ? (
          <Loading />
        ) : loaded?.texte ? (
          <Advice text={loaded.texte} lines={3} />
        ) : loaded?.ia && !loaded.ia.disponible ? (
          <AiUnavailableBanner ia={loaded.ia} />
        ) : (
          <Text color="secondary">{t.reco.noExplanation}</Text>
        ))}
    </VStack>
  );
}
