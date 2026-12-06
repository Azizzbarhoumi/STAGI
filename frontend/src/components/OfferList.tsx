/**
 * CU05 / CU09: the published offers with their CU38 filters (keyword, city, domain, skill, maximum duration).
 * The same list serves the Visiteur and the Étudiant; the student also gets the favourite toggle (CU10).
 */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Selector} from '@astryxdesign/core/Selector';
import {api, call, type Schemas} from '../api/client';
import {useApi, useDebounced} from '../lib/useApi';
import {formatDate} from '../lib/dates';
import {t} from '../lib/i18n';
import {SkillChip} from './SkillChip';
import {FavoriteButton} from './FavoriteButton';
import {Loaded} from './States';

type Offre = Schemas['OffreOut'];
const DURATIONS = [3, 4, 6];

export function OfferCard({offre, href, canFavorite, onChanged}: {offre: Offre; href: string; canFavorite?: boolean; onChanged?: () => void}) {
  return (
    <Card>
      <VStack gap={3}>
        <HStack gap={3} justify="between" vAlign="start">
          <VStack gap={1}>
            <Heading level={2}>{offre.titre}</Heading>
            <Text color="secondary">{t.offers.meta(offre.organisme.raison_sociale, offre.ville, offre.duree ? t.common.months(offre.duree) : null)}</Text>
          </VStack>
          {canFavorite && <FavoriteButton offreId={offre.id} isFavorite={!!offre.est_favori} isIconOnly onChanged={onChanged} />}
        </HStack>
        <Text maxLines={3}>{offre.description}</Text>
        <HStack gap={2} wrap="wrap">
          {offre.competences.map(s => (
            <SkillChip key={s} label={s} />
          ))}
        </HStack>
        <HStack gap={3} justify="between" vAlign="center" wrap="wrap">
          <Text type="supporting" color="secondary">
            {[offre.domaine, offre.date_limite ? t.common.deadline(formatDate(offre.date_limite)) : null].filter(Boolean).join(' · ')}
          </Text>
          <Button label={t.offers.view} href={href} />
        </HStack>
      </VStack>
    </Card>
  );
}

export function OfferList({detailPath, canFavorite = false}: {detailPath: (id: number) => string; canFavorite?: boolean}) {
  const [q, setQ] = useState('');
  const [ville, setVille] = useState('');
  const [domaine, setDomaine] = useState('');
  const [competence, setCompetence] = useState('');
  const [duree, setDuree] = useState('');
  const query = useDebounced(q);
  const refs = useApi(() => call(api.GET('/referentiels')));
  const offres = useApi(
    () =>
      call(
        api.GET('/offres', {
          params: {
            query: {
              q: query.trim() || undefined,
              ville: ville || undefined,
              domaine: domaine || undefined,
              competence: competence || undefined,
              duree_max: duree ? Number(duree) : undefined,
            },
          },
        }),
      ),
    [query, ville, domaine, competence, duree],
  );
  const options = (list: {libelle: string}[] | undefined, all: string) => [
    {value: '', label: all},
    ...(list ?? []).map(r => ({value: r.libelle, label: r.libelle})),
  ];
  const hasFilter = !!(q || ville || domaine || competence || duree);

  return (
    <VStack gap={4}>
      <Grid columns={{minWidth: 200, max: 5}} gap={3} align="end">
        <TextInput label={t.offers.keyword} value={q} onChange={setQ} placeholder={t.offers.keywordPlaceholder} startIcon="search" hasClear />
        <Selector label={t.offers.city} value={ville} onChange={v => setVille(v ?? '')} options={options(refs.data?.villes, t.offers.anyCity)} />
        <Selector label={t.offers.domain} value={domaine} onChange={v => setDomaine(v ?? '')} options={options(refs.data?.domaines, t.offers.anyDomain)} />
        <Selector
          label={t.offers.skill}
          value={competence}
          onChange={v => setCompetence(v ?? '')}
          options={options(refs.data?.competences, t.offers.anySkill)}
          hasSearch
        />
        <Selector
          label={t.offers.maxDuration}
          value={duree}
          onChange={v => setDuree(v ?? '')}
          options={[{value: '', label: t.offers.anyDuration}, ...DURATIONS.map(d => ({value: String(d), label: t.offers.upTo(d)}))]}
        />
      </Grid>
      <HStack gap={3} justify="between" vAlign="center">
        <Text weight="semibold">{offres.data ? t.offers.count(offres.data.length) : ''}</Text>
        {hasFilter && (
          <Button
            label={t.offers.reset}
            variant="ghost"
            size="sm"
            onClick={() => {
              setQ('');
              setVille('');
              setDomaine('');
              setCompetence('');
              setDuree('');
            }}
          />
        )}
      </HStack>
      <Loaded state={offres} empty={{when: d => d.length === 0, title: t.offers.noneTitle, description: t.offers.noneText}}>
        {list => (
          <Grid columns={{minWidth: 340, max: 2}} gap={4} align="stretch">
            {list.map(o => (
              <OfferCard key={o.id} offre={o} href={detailPath(o.id)} canFavorite={canFavorite} onChanged={() => void offres.reload()} />
            ))}
          </Grid>
        )}
      </Loaded>
    </VStack>
  );
}
